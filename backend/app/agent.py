"""
LangGraph agent for the HCP CRM's conversational Log Interaction panel.

Role of the agent:
- Acts as the reasoning layer behind the chat panel in the "Log HCP
  Interaction" screen. It receives the rep's free-text message, decides
  which tool(s) are relevant (log a new interaction, edit an existing one,
  pull HCP history for context, search materials, or suggest follow-ups),
  executes them against the database, and returns a natural-language
  confirmation plus the resulting structured data so the UI (both the
  chat panel and the structured form) can update in sync.
- The graph has a single LLM "router" node that performs tool-calling via
  Groq, a "tool execution" node that dispatches to the actual Python
  functions, and a loop back to the LLM so it can summarize the result
  for the user (or chain a second tool call, e.g. log then suggest
  follow-ups).
"""
import json
from typing import TypedDict, Annotated, Sequence
import operator

from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session
from groq import Groq
import os

from app.tools.log_interaction import log_interaction, TOOL_SCHEMA as LOG_SCHEMA
from app.tools.edit_interaction import edit_interaction, HCPMismatchError, TOOL_SCHEMA as EDIT_SCHEMA
from app.tools.suggest_followups import suggest_followups, TOOL_SCHEMA as SUGGEST_SCHEMA
from app.tools.fetch_hcp_history import fetch_hcp_history, TOOL_SCHEMA as HISTORY_SCHEMA
from app.tools.search_materials import search_materials, TOOL_SCHEMA as MATERIALS_SCHEMA

_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# NOTE ON MODEL CHOICE FOR THE ROUTER NODE:
# gemma2-9b-it (the assignment's mandatory model) does not reliably support
# native tool-calling on Groq. The mandatory gemma2-9b-it usage is satisfied
# inside the tools themselves (log_interaction, edit_interaction,
# suggest_followups all call gemma2-9b-it via app/llm_client.py for their
# JSON extraction work). This router node, which needs the model to natively
# decide *which* tool to call, uses llama-3.3-70b-versatile instead -- the
# assignment explicitly allows this model "for context".
ROUTER_MODEL = os.getenv("GROQ_ROUTER_MODEL", "llama-3.3-70b-versatile")
# NOTE: Groq deprecates/decommissions models over time (llama3-70b-8192 was
# fully removed). openai/gpt-oss-120b is Groq's current recommended
# general-purpose + tool-calling model and is used as the fallback here.
# If GROQ_ROUTER_MODEL itself stops working, update it via .env -- check
# https://console.groq.com/docs/models for the current supported list.
ROUTER_FALLBACK_MODEL = os.getenv("GROQ_ROUTER_FALLBACK_MODEL", "openai/gpt-oss-120b")

ALL_TOOL_SCHEMAS = [LOG_SCHEMA, EDIT_SCHEMA, SUGGEST_SCHEMA, HISTORY_SCHEMA, MATERIALS_SCHEMA]

SYSTEM_PROMPT = """You are the AI assistant inside a pharma CRM's "Log HCP
Interaction" screen. Field representatives describe meetings/calls with
healthcare professionals (HCPs) in plain language, or ask you to edit an
already-logged interaction, look up history, find materials, or get
follow-up suggestions.

Use the available tools to fulfil the request:
- log_interaction: when the user describes a NEW interaction to record.
- edit_interaction: when the user wants to CHANGE an already-logged interaction
  (you will be given the current interaction_id in context if one is active).
  IMPORTANT: if the user's message names a specific HCP, always pass that name
  as hcp_name so the system can verify you're editing the right record — never
  assume the currently active interaction belongs to whichever HCP was just
  named, since it may belong to someone else or not exist at all.
- fetch_hcp_history: when you need past context on an HCP before logging/editing,
  or to check whether an HCP has any logged interactions at all.
- search_materials: when the user mentions a material/sample by name and you
  need to confirm/resolve it.
- suggest_followups: after logging or editing, to propose next steps.

If a tool result contains an "error" field, explain the problem to the user
plainly rather than claiming the action succeeded. Only confirm a field was
changed if it actually appears with the new value in the tool result JSON —
never claim a change succeeded that isn't reflected there.

Call at most one tool per turn. Keep replies to the user short and confirm
what was done in plain language.
"""


class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    db: Session
    interaction_id: int | None
    tool_calls_made: Annotated[list, operator.add]
    last_interaction: dict | None
    suggested_followups: list


def _llm_route(state: AgentState) -> AgentState:
    """LLM node: decides whether to call a tool and which one."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + state["messages"]

    kwargs = dict(
        model=ROUTER_MODEL,
        messages=messages,
        tools=ALL_TOOL_SCHEMAS,
        tool_choice="auto",
        temperature=0.2,
    )
    models_to_try = [ROUTER_MODEL, ROUTER_FALLBACK_MODEL, "llama-3.1-8b-instant"]
    resp = None
    last_error = None
    for m in dict.fromkeys(models_to_try):  # dedupe, preserve order
        try:
            kwargs["model"] = m
            resp = _client.chat.completions.create(**kwargs)
            break
        except Exception as e:
            last_error = e
            continue
    if resp is None:
        raise last_error

    choice = resp.choices[0].message

    # Serialize tool_calls to plain dicts (not SDK objects) so this message
    # is JSON-safe when sent back as history on the next loop iteration.
    serialized_tool_calls = None
    if choice.tool_calls:
        serialized_tool_calls = [
            {
                "id": tc.id,
                "type": "function",
                "function": {"name": tc.function.name, "arguments": tc.function.arguments},
            }
            for tc in choice.tool_calls
        ]

    assistant_message = {"role": "assistant", "content": choice.content or ""}
    if serialized_tool_calls:
        assistant_message["tool_calls"] = serialized_tool_calls

    return {**state, "messages": [assistant_message]}


def _execute_tools(state: AgentState) -> AgentState:
    """Tool node: dispatches any pending tool_calls from the last assistant message."""
    last_msg = state["messages"][-1]
    tool_calls = last_msg.get("tool_calls") if isinstance(last_msg, dict) else None
    db = state["db"]

    if not tool_calls:
        return state

    tool_result_messages = []
    calls_made = []
    last_interaction = state.get("last_interaction")
    followups = state.get("suggested_followups", [])

    for call in tool_calls:
        name = call["function"]["name"]
        args = json.loads(call["function"]["arguments"] or "{}")
        calls_made.append(name)

        try:
            if name == "log_interaction":
                interaction = log_interaction(db, args.get("raw_text", ""))
                last_interaction = _serialize(interaction)
                result = last_interaction

            elif name == "edit_interaction":
                # Prefer the ID we actually know about (tracked in conversation
                # state / the last interaction we logged) over one the LLM may
                # have guessed, since a guessed ID is often wrong or invented.
                iid = (
                    state.get("interaction_id")
                    or (last_interaction["id"] if last_interaction else None)
                    or args.get("interaction_id")
                )
                if not iid:
                    result = {
                        "error": "No active interaction to edit yet. Log one first, "
                        "or specify which interaction you mean."
                    }
                else:
                    try:
                        interaction = edit_interaction(
                            db, iid, args.get("instruction", ""), args.get("hcp_name")
                        )
                        last_interaction = _serialize(interaction)
                        result = last_interaction
                    except HCPMismatchError as e:
                        result = {"error": str(e)}

            elif name == "suggest_followups":
                iid = (
                    state.get("interaction_id")
                    or (last_interaction["id"] if last_interaction else None)
                    or args.get("interaction_id")
                )
                if not iid:
                    result = {"error": "No active interaction to suggest follow-ups for yet."}
                else:
                    followups = suggest_followups(db, iid)
                    result = {"suggestions": followups}

            elif name == "fetch_hcp_history":
                result = {"history": fetch_hcp_history(db, hcp_name=args.get("hcp_name"))}

            elif name == "search_materials":
                result = {
                    "materials": search_materials(
                        db, args.get("query", ""), args.get("type_filter")
                    )
                }
            else:
                result = {"error": f"unknown tool {name}"}

        except Exception as e:
            # Never let a tool failure crash the whole request -- surface it
            # to the LLM as a tool result so it can explain to the user.
            result = {"error": str(e)}

        tool_result_messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)}
        )

    return {
        **state,
        "messages": tool_result_messages,
        "tool_calls_made": calls_made,
        "last_interaction": last_interaction,
        "suggested_followups": followups,
    }


def _should_continue(state: AgentState) -> str:
    last_msg = state["messages"][-1]
    tool_calls = last_msg.get("tool_calls") if isinstance(last_msg, dict) else None
    return "tools" if tool_calls else "end"


def _serialize(interaction) -> dict:
    return {
        "id": interaction.id,
        "hcp_id": interaction.hcp_id,
        "hcp_name": interaction.hcp.name if interaction.hcp else None,
        "interaction_type": interaction.interaction_type,
        "topics_discussed": interaction.topics_discussed,
        "materials_shared": interaction.materials_shared,
        "samples_distributed": interaction.samples_distributed,
        "sentiment": interaction.sentiment,
        "outcomes": interaction.outcomes,
        "follow_up_actions": interaction.follow_up_actions,
        "source": interaction.source,
        "created_at": interaction.created_at.isoformat() if interaction.created_at else None,
        "updated_at": interaction.updated_at.isoformat() if interaction.updated_at else None,
    }


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("llm", _llm_route)
    graph.add_node("tools", _execute_tools)

    graph.set_entry_point("llm")
    graph.add_conditional_edges("llm", _should_continue, {"tools": "tools", "end": END})
    graph.add_edge("tools", "llm")

    return graph.compile()


_compiled_graph = None


def get_agent():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_agent(db: Session, user_message: str, interaction_id: int | None = None) -> dict:
    """Entry point called by the /chat FastAPI route."""
    agent = get_agent()
    initial_state: AgentState = {
        "messages": [{"role": "user", "content": user_message}],
        "db": db,
        "interaction_id": interaction_id,
        "tool_calls_made": [],
        "last_interaction": None,
        "suggested_followups": [],
    }
    final_state = agent.invoke(initial_state)

    final_text = ""
    for m in reversed(final_state["messages"]):
        content = m.get("content") if isinstance(m, dict) else None
        if content:
            final_text = content
            break

    return {
        "reply": final_text or "Done.",
        "tool_calls": final_state.get("tool_calls_made", []),
        "interaction": final_state.get("last_interaction"),
        "suggested_followups": final_state.get("suggested_followups", []),
    }

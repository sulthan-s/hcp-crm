"""
Thin wrapper around the Groq API.

Primary model: gemma2-9b-it (per assignment spec)
Fallback model: llama-3.3-70b-versatile (used if the primary model's
tool-calling/JSON output is unreliable for a given prompt, or errors out)
"""
import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

PRIMARY_MODEL = os.getenv("GROQ_MODEL", "gemma2-9b-it")
FALLBACK_MODEL = os.getenv("GROQ_FALLBACK_MODEL", "llama-3.3-70b-versatile")
# Second-tier fallback in case FALLBACK_MODEL is also unavailable (Groq
# periodically decommissions models -- check https://console.groq.com/docs/models)
SECOND_FALLBACK_MODEL = os.getenv("GROQ_SECOND_FALLBACK_MODEL", "openai/gpt-oss-120b")


def call_llm(system_prompt: str, user_prompt: str, json_mode: bool = False, model: str = None) -> str:
    """Call Groq chat completion. Falls back through FALLBACK_MODEL, then SECOND_FALLBACK_MODEL."""
    chosen_model = model or PRIMARY_MODEL
    kwargs = {
        "model": chosen_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.0,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    models_to_try = [chosen_model]
    if FALLBACK_MODEL not in models_to_try:
        models_to_try.append(FALLBACK_MODEL)
    if SECOND_FALLBACK_MODEL not in models_to_try:
        models_to_try.append(SECOND_FALLBACK_MODEL)

    last_error = None
    for m in models_to_try:
        try:
            kwargs["model"] = m
            resp = _client.chat.completions.create(**kwargs)
            return resp.choices[0].message.content
        except Exception as e:
            last_error = e
            continue
    raise last_error


def call_llm_json(system_prompt: str, user_prompt: str) -> dict:
    """Call the LLM and parse a JSON object from the response."""
    raw = call_llm(system_prompt, user_prompt, json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Strip markdown fences if the model added them anyway
        cleaned = raw.strip().strip("`").replace("json\n", "", 1)
        return json.loads(cleaned)

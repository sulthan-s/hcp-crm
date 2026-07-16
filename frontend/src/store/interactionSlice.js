import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { postChat, saveInteraction as apiSaveInteraction } from '../api/client'

const emptyForm = {
  id: null,
  hcp_name: '',
  interaction_type: 'Meeting',
  date: new Date().toISOString().slice(0, 10),
  time: new Date().toTimeString().slice(0, 5),
  attendees: '',
  topics_discussed: '',
  materials_shared: [],
  samples_distributed: [],
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
}

export const sendChatMessage = createAsyncThunk(
  'interaction/sendChatMessage',
  async ({ message, interactionId }) => {
    const res = await postChat(message, interactionId)
    return res
  }
)

export const saveInteractionForm = createAsyncThunk(
  'interaction/saveInteractionForm',
  async (formData) => {
    const res = await apiSaveInteraction(formData)
    return res
  }
)

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    form: emptyForm,
    chatMessages: [
      {
        role: 'assistant',
        content:
          'Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.',
      },
    ],
    suggestedFollowups: [],
    status: 'idle',
    error: null,
  },
  reducers: {
    updateField(state, action) {
      const { field, value } = action.payload
      state.form[field] = value
    },
    addChatUserMessage(state, action) {
      state.chatMessages.push({ role: 'user', content: action.payload })
    },
    resetForm(state) {
      state.form = { ...emptyForm, date: new Date().toISOString().slice(0, 10) }
      state.suggestedFollowups = []
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.status = 'idle'
        state.chatMessages.push({ role: 'assistant', content: action.payload.reply })
        state.suggestedFollowups = action.payload.suggested_followups || []
        if (action.payload.interaction) {
          const i = action.payload.interaction
          state.form = {
            ...state.form,
            id: i.id,
            hcp_name: i.hcp_name || state.form.hcp_name,
            interaction_type: i.interaction_type || state.form.interaction_type,
            topics_discussed: i.topics_discussed || state.form.topics_discussed,
            materials_shared: i.materials_shared || state.form.materials_shared,
            samples_distributed: i.samples_distributed || state.form.samples_distributed,
            sentiment: i.sentiment || state.form.sentiment,
            outcomes: i.outcomes || state.form.outcomes,
            follow_up_actions: i.follow_up_actions || state.form.follow_up_actions,
          }
        }
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.status = 'idle'
        state.error = action.error.message
        state.chatMessages.push({
          role: 'assistant',
          content: 'Sorry, something went wrong reaching the AI assistant.',
        })
      })
      .addCase(saveInteractionForm.fulfilled, (state, action) => {
        state.form.id = action.payload.id
      })
  },
})

export const { updateField, addChatUserMessage, resetForm } = interactionSlice.actions
export default interactionSlice.reducer

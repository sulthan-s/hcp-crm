import React from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { updateField, resetForm, saveInteractionForm } from '../store/interactionSlice'

const SENTIMENTS = ['Positive', 'Neutral', 'Negative']

export default function InteractionForm() {
  const dispatch = useDispatch()
  const { form, suggestedFollowups, status } = useSelector((s) => s.interaction)

  const handleChange = (field) => (e) => {
    dispatch(updateField({ field, value: e.target.value }))
  }

  const handleSave = () => {
    dispatch(saveInteractionForm(form))
  }

  return (
    <div className="card">
      <h2>Interaction Details</h2>

      <div className="field-row">
        <div className="field">
          <label>HCP Name</label>
          <input
            type="text"
            placeholder="Search or select HCP..."
            value={form.hcp_name}
            onChange={handleChange('hcp_name')}
          />
        </div>
        <div className="field">
          <label>Interaction Type</label>
          <select value={form.interaction_type} onChange={handleChange('interaction_type')}>
            <option>Meeting</option>
            <option>Call</option>
            <option>Email</option>
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field">
          <label>Date</label>
          <input type="date" value={form.date} onChange={handleChange('date')} />
        </div>
        <div className="field">
          <label>Time</label>
          <input type="time" value={form.time} onChange={handleChange('time')} />
        </div>
      </div>

      <div className="field-row">
        <div className="field full">
          <label>Attendees</label>
          <input
            type="text"
            placeholder="Enter names or search..."
            value={form.attendees}
            onChange={handleChange('attendees')}
          />
        </div>
      </div>

      <div className="field-row">
        <div className="field full">
          <label>Topics Discussed</label>
          <textarea
            rows={3}
            placeholder="Enter key discussion points..."
            value={form.topics_discussed}
            onChange={handleChange('topics_discussed')}
          />
        </div>
      </div>

      <div className="field-row">
        <div className="field full">
          <label>Materials Shared</label>
          {form.materials_shared.length > 0 ? (
            <div className="tag-list">
              {form.materials_shared.map((m, idx) => (
                <span className="tag" key={idx}>{m}</span>
              ))}
            </div>
          ) : (
            <div style={{ fontSize: 12.5, color: 'var(--color-text-muted)' }}>No materials added</div>
          )}
        </div>
      </div>

      <div className="field-row">
        <div className="field full">
          <label>Samples Distributed</label>
          {form.samples_distributed.length > 0 ? (
            <div className="tag-list">
              {form.samples_distributed.map((m, idx) => (
                <span className="tag" key={idx}>{m}</span>
              ))}
            </div>
          ) : (
            <div style={{ fontSize: 12.5, color: 'var(--color-text-muted)' }}>No samples added</div>
          )}
        </div>
      </div>

      <div className="field-row">
        <div className="field full">
          <label>Observed / Inferred HCP Sentiment</label>
          <div className="sentiment-group">
            {SENTIMENTS.map((s) => (
              <div
                key={s}
                className="sentiment-option"
                data-active={form.sentiment === s}
                data-tone={s}
                onClick={() => dispatch(updateField({ field: 'sentiment', value: s }))}
              >
                {s}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="field-row">
        <div className="field full">
          <label>Outcomes</label>
          <textarea
            rows={2}
            placeholder="Key outcomes or agreements..."
            value={form.outcomes}
            onChange={handleChange('outcomes')}
          />
        </div>
      </div>

      <div className="field-row">
        <div className="field full">
          <label>Follow-up Actions</label>
          <textarea
            rows={2}
            placeholder="Enter next steps or tasks..."
            value={form.follow_up_actions}
            onChange={handleChange('follow_up_actions')}
          />
        </div>
      </div>

      {suggestedFollowups.length > 0 && (
        <div className="followups">
          <div className="followups-title">AI Suggested Follow-ups</div>
          <ul>
            {suggestedFollowups.map((f, idx) => (
              <li key={idx}>{f}</li>
            ))}
          </ul>
        </div>
      )}

      <div style={{ display: 'flex', gap: 10, marginTop: 18 }}>
        <button className="primary-btn" onClick={handleSave} disabled={status === 'loading'}>
          Save Interaction
        </button>
        <button
          className="primary-btn"
          style={{ background: 'transparent', color: 'var(--color-text-muted)', border: '1px solid var(--color-border)' }}
          onClick={() => dispatch(resetForm())}
        >
          Clear
        </button>
      </div>
    </div>
  )
}

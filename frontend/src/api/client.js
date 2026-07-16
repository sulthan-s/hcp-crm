const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function postChat(message, interactionId) {
  const res = await fetch(`${BASE_URL}/chat/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, interaction_id: interactionId || null }),
  })
  if (!res.ok) throw new Error('Chat request failed')
  return res.json()
}

export async function saveInteraction(formData) {
  const payload = {
    hcp_name: formData.hcp_name,
    interaction_type: formData.interaction_type,
    date: `${formData.date}T${formData.time || '00:00'}:00`,
    attendees: formData.attendees,
    topics_discussed: formData.topics_discussed,
    materials_shared: formData.materials_shared,
    samples_distributed: formData.samples_distributed,
    sentiment: formData.sentiment,
    outcomes: formData.outcomes,
    follow_up_actions: formData.follow_up_actions,
  }

  const method = formData.id ? 'PATCH' : 'POST'
  const url = formData.id ? `${BASE_URL}/interactions/${formData.id}` : `${BASE_URL}/interactions/`

  const res = await fetch(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error('Save failed')
  return res.json()
}

export async function searchHcps(query) {
  const res = await fetch(`${BASE_URL}/hcps?q=${encodeURIComponent(query)}`)
  if (!res.ok) return []
  return res.json()
}

export async function searchMaterials(query, type) {
  const params = new URLSearchParams({ q: query })
  if (type) params.set('type', type)
  const res = await fetch(`${BASE_URL}/materials?${params.toString()}`)
  if (!res.ok) return []
  return res.json()
}

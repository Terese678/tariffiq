// tariff.js
// Sends the shipment to our own backend and returns the result.
// The AI key lives on the server, not in the browser.

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function analyzeTariff(shipment) {
  const response = await fetch(`${API_URL}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(shipment)
  })

  // if the server said no, pass its message on (limit reached, AI down, no rate found)
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const error = new Error(body.detail || `Server error ${response.status}`)
    error.friendly = typeof body.detail === 'string'  // only show messages we wrote ourselves
    throw error
  }

  return response.json()
}
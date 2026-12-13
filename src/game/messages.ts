const NAME_MAX = 40
const MESSAGE_MAX = 80

function endpoint() {
  const url = import.meta.env.VITE_SUPABASE_URL?.replace(/\/$/, '')
  const key = import.meta.env.VITE_SUPABASE_ANON_KEY
  if (!url || !key) return null
  return { url, key }
}

async function postOnce(url: string, key: string, name: string, message: string) {
  const response = await fetch(`${url}/rest/v1/messages`, {
    method: 'POST',
    headers: {
      apikey: key,
      Authorization: `Bearer ${key}`,
      'Content-Type': 'application/json',
      Prefer: 'return=minimal',
    },
    body: JSON.stringify({ name, message }),
  })
  return response.ok
}

/** Sends after the letter is already put away. A missed note never blocks play. */
export function sendGuestbook(name: string, message: string) {
  const cleanName = name.trim().slice(0, NAME_MAX)
  const cleanMessage = message.trim().slice(0, MESSAGE_MAX)
  if (!cleanName && !cleanMessage) return
  const target = endpoint()
  if (!target) return

  void (async () => {
    for (let attempt = 0; attempt < 3; attempt += 1) {
      try {
        if (await postOnce(target.url, target.key, cleanName, cleanMessage)) return
      } catch {
        // try again below
      }
      await new Promise((resolve) => window.setTimeout(resolve, 700 * (attempt + 1)))
    }
    window.dispatchEvent(new Event('guestbook-failed'))
  })()
}

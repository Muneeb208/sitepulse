export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export async function api(path, { method = 'GET', body } = {}) {
  let response
  try {
    response = await fetch('/api/v1' + path, {
      method,
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Could not reach SitePulse. Try again.', 0)
  }
  const envelope = await response.json().catch(() => null)
  if (!response.ok || envelope?.success !== true) {
    throw new ApiError(
      typeof envelope?.error === 'string' ? envelope.error : 'The server could not complete the request.',
      response.status,
    )
  }
  return envelope.data
}

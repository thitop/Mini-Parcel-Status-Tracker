export interface FieldError {
  field: string
  message: string
}

export class ApiError extends Error {
  status: number
  code: string
  details: FieldError[]

  constructor(status: number, code: string, message: string, details: FieldError[] = []) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

// nginx (Docker) or the Vite dev proxy answer these when the backend is down.
const GATEWAY_ERRORS = [502, 503, 504]

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(`/api${path}`, { ...init, headers: { 'Content-Type': 'application/json', ...init?.headers } })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Cannot reach the server')
  }

  const body = await res.json().catch(() => null)
  if (res.ok) return body as T

  const error = body?.error
  if (error?.code) throw new ApiError(res.status, error.code, error.message, error.details ?? [])
  if (GATEWAY_ERRORS.includes(res.status)) throw new ApiError(res.status, 'SERVER_UNAVAILABLE', 'Server is unavailable')
  throw new ApiError(res.status, 'HTTP_ERROR', `Request failed (${res.status})`)
}

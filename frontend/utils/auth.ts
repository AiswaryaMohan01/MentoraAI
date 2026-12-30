import Cookies from 'js-cookie'

const TOKEN_KEY = 'mentora_token'
const USER_KEY = 'mentora_user'

export interface AuthUser {
  id: number
  name: string
  email: string
  role: 'teacher' | 'student'
  created_at: string
}

export function setToken(token: string): void {
  Cookies.set(TOKEN_KEY, token, { expires: 1, sameSite: 'strict' })
}

export function getToken(): string | undefined {
  return Cookies.get(TOKEN_KEY)
}

export function setUser(user: AuthUser): void {
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function getUser(): AuthUser | null {
  if (typeof window === 'undefined') return null
  const raw = localStorage.getItem(USER_KEY)
  return raw ? JSON.parse(raw) : null
}

export function getUserRole(): 'teacher' | 'student' | null {
  const user = getUser()
  return user?.role ?? null
}

export function clearAuth(): void {
  Cookies.remove(TOKEN_KEY)
  if (typeof window !== 'undefined') {
    localStorage.removeItem(USER_KEY)
  }
}

export function isAuthenticated(): boolean {
  return !!getToken()
}

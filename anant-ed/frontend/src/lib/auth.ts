/**
 * Session storage.
 *
 * sessionStorage, not localStorage: a token that outlives the tab outlives the
 * reason it was issued. The access token is also mirrored in memory so the
 * common path never touches storage.
 *
 * Nothing here decodes the JWT for authorization. Role and identity always
 * come from GET /auth/me — a client-side claim is not a permission.
 */

import type { User } from '@/types/api.generated';

const ACCESS_KEY = 'anantEd.access';
const REFRESH_KEY = 'anantEd.refresh';

let accessInMemory: string | null = null;

const canStore = () => typeof window !== 'undefined';

export function setSession(tokens: { accessToken: string; refreshToken: string }) {
  accessInMemory = tokens.accessToken;
  if (!canStore()) return;
  sessionStorage.setItem(ACCESS_KEY, tokens.accessToken);
  sessionStorage.setItem(REFRESH_KEY, tokens.refreshToken);
}

export function getAccessToken(): string | null {
  if (accessInMemory) return accessInMemory;
  if (!canStore()) return null;
  accessInMemory = sessionStorage.getItem(ACCESS_KEY);
  return accessInMemory;
}

export function getRefreshToken(): string | null {
  if (!canStore()) return null;
  return sessionStorage.getItem(REFRESH_KEY);
}

export function clearSession() {
  accessInMemory = null;
  if (!canStore()) return;
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
}

export function hasSession(): boolean {
  return getAccessToken() !== null;
}

/** Where a signed-in user belongs. Students never land on teacher routes. */
export function homeFor(user: User): string {
  return user.role === 'teacher' ? '/dashboard' : '/lectures';
}

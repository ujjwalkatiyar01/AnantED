import { NextResponse, type NextRequest } from 'next/server';

/**
 * Locale cookie only. Authentication is NOT enforced here: the token lives in
 * sessionStorage (not a cookie), so middleware cannot see it, and gating on
 * something the edge cannot verify would be theatre. Every protected route is
 * gated by AppShell against GET /auth/me, and every API call is gated by the
 * backend — which is the only check that counts.
 */

const SUPPORTED = ['en', 'hi', 'bn', 'mr', 'te', 'ta', 'ar', 'zh', 'ja', 'ko', 'es', 'fr'];
const COOKIE = 'anantEd.locale';

export function middleware(request: NextRequest) {
  const response = NextResponse.next();

  if (!request.cookies.has(COOKIE)) {
    const header = request.headers.get('accept-language') ?? '';
    const preferred = header
      .split(',')
      .map((part) => part.split(';')[0].trim().slice(0, 2).toLowerCase())
      .find((code) => SUPPORTED.includes(code));

    response.cookies.set(COOKIE, preferred ?? 'en', {
      path: '/',
      maxAge: 31_536_000,
      sameSite: 'lax',
    });
  }

  return response;
}

export const config = {
  matcher: ['/((?!_next|api|favicon.ico|fonts|icons).*)'],
};

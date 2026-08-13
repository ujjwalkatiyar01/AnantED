'use client';

import { useCallback, useEffect, useState } from 'react';
import type { Language } from '@/types/api.generated';
import { isLanguage, LOCALE_COOKIE } from '@/lib/rtl';

/**
 * The reading language. Persisted in a cookie so the server can render the
 * right UI strings on the first paint, and so the same lecture URL works for
 * two students reading in two languages.
 */

function readCookie(): Language | null {
  if (typeof document === 'undefined') return null;
  const match = document.cookie.match(new RegExp(`${LOCALE_COOKIE}=([^;]+)`));
  const value = match?.[1];
  return value && isLanguage(value) ? value : null;
}

export function useLocale(initial: Language = 'en') {
  const [locale, setLocaleState] = useState<Language>(initial);

  useEffect(() => {
    const stored = readCookie();
    if (stored) setLocaleState(stored);
  }, []);

  const setLocale = useCallback((next: Language) => {
    setLocaleState(next);
    document.cookie = `${LOCALE_COOKIE}=${next}; path=/; max-age=31536000; SameSite=Lax`;
    // next-intl resolves messages on the server, so the strings for the new
    // locale arrive on the next render pass.
    window.location.reload();
  }, []);

  return { locale, setLocale };
}

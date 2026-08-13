'use client';

import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { NextIntlClientProvider, type AbstractIntlMessages } from 'next-intl';
import { api } from '@/lib/api-client';
import { clearSession, hasSession } from '@/lib/auth';
import type { User } from '@/types/api.generated';

/**
 * Session and theme.
 *
 * The user object always comes from GET /auth/me, never from decoding the
 * token — a client-side claim about role is not a permission, and the class
 * sheet must be gated by what the server says, not by what the tab believes.
 */

interface SessionValue {
  user: User | null;
  loading: boolean;
  setUser: (user: User | null) => void;
  signOut: () => void;
}

const SessionContext = createContext<SessionValue>({
  user: null,
  loading: true,
  setUser: () => {},
  signOut: () => {},
});

export const useSession = () => useContext(SessionContext);

type Theme = 'light' | 'dark';
const ThemeContext = createContext<{ theme: Theme; toggle: () => void }>({
  theme: 'light',
  toggle: () => {},
});
export const useTheme = () => useContext(ThemeContext);

export function Providers({
  children,
  messages,
  locale,
}: {
  children: React.ReactNode;
  messages: AbstractIntlMessages;
  locale: string;
}) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [theme, setTheme] = useState<Theme>('light');

  useEffect(() => {
    const stored = localStorage.getItem('anantEd.theme') as Theme | null;
    const preferred =
      stored ?? (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    setTheme(preferred);
    document.documentElement.dataset.theme = preferred;
  }, []);

  const toggle = useCallback(() => {
    setTheme((current) => {
      const next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = next;
      localStorage.setItem('anantEd.theme', next);
      return next;
    });
  }, []);

  useEffect(() => {
    if (!hasSession()) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then(setUser)
      .catch(() => clearSession())
      .finally(() => setLoading(false));
  }, []);

  const signOut = useCallback(() => {
    const refresh = sessionStorage.getItem('anantEd.refresh');
    api.logout(refresh).catch(() => {});
    clearSession();
    setUser(null);
    window.location.href = '/login';
  }, []);

  return (
    <NextIntlClientProvider locale={locale} messages={messages}>
      <ThemeContext.Provider value={{ theme, toggle }}>
        <SessionContext.Provider value={{ user, loading, setUser, signOut }}>
          {children}
        </SessionContext.Provider>
      </ThemeContext.Provider>
    </NextIntlClientProvider>
  );
}

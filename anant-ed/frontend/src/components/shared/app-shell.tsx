'use client';

import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { useTranslations } from 'next-intl';
import { useSession, useTheme } from '@/app/providers';
import { LanguageSwitch } from '@/components/shared/language-switch';
import { useLocale } from '@/hooks/use-locale';
import type { Role } from '@/types/api.generated';

/**
 * The chrome around every signed-in page.
 *
 * Role is checked against the server-provided user, and a mismatch redirects
 * rather than hiding links — a hidden link is not access control.
 */

export function AppShell({
  role,
  children,
}: {
  role: Role;
  children: React.ReactNode;
}) {
  const nav = useTranslations('nav');
  const router = useRouter();
  const pathname = usePathname();
  const { user, loading, signOut } = useSession();
  const { theme, toggle } = useTheme();
  const { locale, setLocale } = useLocale();

  useEffect(() => {
    if (loading) return;
    if (!user) {
      router.replace('/login');
      return;
    }
    if (user.role !== role) {
      router.replace(user.role === 'teacher' ? '/dashboard' : '/lectures');
    }
  }, [user, loading, role, router]);

  if (loading || !user || user.role !== role) {
    return (
      <main className="mx-auto max-w-5xl px-4 py-16">
        <div
          className="animate-shimmer h-3 w-40 rounded-full"
          style={{
            background:
              'linear-gradient(90deg, var(--primary-soft) 25%, var(--primary-hover) 50%, var(--primary-soft) 75%)',
            backgroundSize: '200% 100%',
          }}
        />
      </main>
    );
  }

  const links =
    role === 'teacher'
      ? [
          { href: '/dashboard', label: nav('dashboard') },
          { href: '/upload', label: nav('upload') },
          { href: '/class-sheet', label: nav('classSheet') },
        ]
      : [
          { href: '/lectures', label: nav('lectures') },
          { href: '/profile', label: nav('profile') },
        ];

  return (
    <div className="min-h-dvh">
      <header
        className="sticky top-0 z-20 backdrop-blur-xl"
        style={{ background: 'var(--glass-soft)', borderBottom: '0.5px solid var(--line)' }}
      >
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-3 px-4 py-3">
          <Link href={links[0].href} className="text-[15px] font-medium tracking-tight">
            AnantED
          </Link>

          <nav className="flex gap-1">
            {links.map((link) => {
              const active = pathname === link.href;
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className="rounded-full px-3 py-1.5 text-[13px] transition-colors duration-200"
                  style={{
                    background: active ? 'var(--primary-soft)' : 'transparent',
                    color: active ? 'var(--primary-deep)' : 'var(--ink-2)',
                  }}
                >
                  {link.label}
                </Link>
              );
            })}
          </nav>

          <div className="ms-auto flex items-center gap-2">
            <LanguageSwitch value={locale} onChange={setLocale} compact />
            <button
              type="button"
              onClick={toggle}
              className="vd-btn px-3 py-1.5 text-[12px]"
              aria-label={nav('theme')}
            >
              {theme === 'dark' ? '☀' : '☾'}
            </button>
            <button type="button" onClick={signOut} className="vd-btn px-3 py-1.5 text-[12px]">
              {nav('signOut')}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-6 sm:py-8">{children}</main>
    </div>
  );
}

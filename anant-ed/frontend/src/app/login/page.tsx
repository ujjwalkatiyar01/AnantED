'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useTranslations } from 'next-intl';
import { motion } from 'framer-motion';
import { GraduationCap, Users } from 'lucide-react';

import { ImageSlider } from '@/components/ui/image-slider';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { api } from '@/lib/api-client';
import { homeFor, setSession } from '@/lib/auth';
import { useSession } from '@/app/providers';

/**
 * Sign in.
 *
 * Two deliberate departures from the stock split-screen login pattern:
 *
 *   1. No Google / Apple buttons. This backend has no OAuth provider, and a
 *      dead button on a demo screen is worse than an absent one. The row is
 *      used instead for one-tap demo sign-ins, which actually work.
 *   2. The slide images are served from /public, never hotlinked. The whole
 *      product is built to run with no network (risk R14) — a login screen
 *      that needs Unsplash to look right would break that promise first.
 */

const SLIDES = [
  '/images/classroom-01.jpg',
  '/images/classroom-02.jpg',
  '/images/classroom-05.jpg',
  '/images/classroom-04.jpg',
];

const SLIDE_ALTS = [
  'Students listening to a teacher at the front of a classroom',
  'A lecture hall filled with students',
  'A student studying at a desk',
  'Empty classroom desks facing a whiteboard',
];

const DEMO_ACCOUNTS = {
  teacher: { email: 'teacher@ananted.in', password: 'anant-ed-demo-teacher' },
  student: { email: 'ravi@ananted.in', password: 'anant-ed-demo-student' },
};

const container = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.15, delayChildren: 0.2 } },
};

const item = {
  hidden: { y: 20, opacity: 0 },
  visible: { y: 0, opacity: 1, transition: { type: 'spring', stiffness: 100, damping: 12 } },
} as const;

export default function LoginPage() {
  const t = useTranslations('login');
  const app = useTranslations('app');
  const router = useRouter();
  const { setUser } = useSession();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function signIn(withEmail: string, withPassword: string) {
    if (busy) return;
    setBusy(true);
    setFailed(false);
    try {
      const result = await api.login(withEmail.trim(), withPassword);
      setSession({ accessToken: result.accessToken, refreshToken: result.refreshToken });
      setUser(result.user);
      router.replace(homeFor(result.user));
    } catch {
      // One message for both wrong email and wrong password: the API refuses
      // to distinguish them, and neither should the UI.
      setFailed(true);
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-dvh w-full items-center justify-center p-4">
      <motion.div
        className="grid h-[700px] max-h-[92dvh] w-full max-w-5xl grid-cols-1 overflow-hidden rounded-2xl border border-line shadow-2xl lg:grid-cols-2"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.5, ease: 'easeOut' }}
      >
        {/* Left: the room this product exists for */}
        <div className="relative hidden lg:block">
          <ImageSlider images={SLIDES} alts={SLIDE_ALTS} interval={4000} />
          {/* Scrim so the wordmark stays legible over any slide */}
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-black/30" />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 p-8">
            <p className="text-lg font-medium text-white">{app('name')}</p>
            <p className="mt-1 max-w-xs text-[13px] leading-relaxed text-white/80">
              {app('tagline')}
            </p>
          </div>
        </div>

        {/* Right: the form */}
        <div
          className="flex h-full w-full flex-col items-center justify-center p-8 md:p-12"
          style={{ background: 'var(--surface-card)' }}
        >
          <motion.div
            className="w-full max-w-sm"
            variants={container}
            initial="hidden"
            animate="visible"
          >
            <motion.h1
              variants={item}
              className="mb-2 text-3xl font-medium tracking-tight lg:hidden"
            >
              {app('name')}
            </motion.h1>
            <motion.h1
              variants={item}
              className="mb-2 hidden text-3xl font-medium tracking-tight lg:block"
            >
              {t('title')}
            </motion.h1>
            <motion.p variants={item} className="mb-8 text-[13.5px] text-muted-foreground">
              {t('subtitle')}
            </motion.p>

            {/* Where the OAuth row would be. These sign in for real. */}
            <motion.div variants={item} className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => signIn(DEMO_ACCOUNTS.teacher.email, DEMO_ACCOUNTS.teacher.password)}
              >
                <GraduationCap className="mr-2 h-4 w-4" aria-hidden="true" />
                {t('demoTeacher')}
              </Button>
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => signIn(DEMO_ACCOUNTS.student.email, DEMO_ACCOUNTS.student.password)}
              >
                <Users className="mr-2 h-4 w-4" aria-hidden="true" />
                {t('demoStudent')}
              </Button>
            </motion.div>

            <motion.div variants={item} className="relative mb-6">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-line" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span
                  className="px-2 text-muted-foreground"
                  style={{ background: 'var(--surface-card)' }}
                >
                  {t('orSignIn')}
                </span>
              </div>
            </motion.div>

            <motion.form
              variants={item}
              className="space-y-5"
              onSubmit={(event) => {
                event.preventDefault();
                signIn(email, password);
              }}
            >
              <div className="space-y-2">
                <Label htmlFor="email">{t('email')}</Label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="username"
                  placeholder="name@school.edu"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="password">{t('password')}</Label>
                <Input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
              </div>

              {failed && (
                <p className="text-[13px]" style={{ color: 'var(--danger)' }} role="alert">
                  {t('failed')}
                </p>
              )}

              <Button type="submit" className="w-full" disabled={busy}>
                {busy ? t('working') : t('submit')}
              </Button>
            </motion.form>

            <motion.p variants={item} className="mt-8 text-center text-xs text-muted-foreground">
              {t('noAccount')}
            </motion.p>
          </motion.div>
        </div>
      </motion.div>
    </main>
  );
}

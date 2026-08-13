'use client';

import { useTranslations } from 'next-intl';

/**
 * Three states, three colours, and they never borrow each other's.
 *
 *   verified  → green. Machine-checked. Nothing else in the app uses green.
 *   withheld  → amber. The item failed the byte-diff, so the source is shown.
 *   degraded  → amber. A fallback path produced this, and we say so.
 *   refused   → red. Reserved for grounded refusal, never form validation.
 */

type Tone = 'verified' | 'withheld' | 'degraded' | 'refused';

const TONES: Record<Tone, { bg: string; fg: string; icon: string }> = {
  verified: { bg: 'var(--ok-soft)', fg: 'var(--ok)', icon: '✓' },
  withheld: { bg: 'var(--warn-soft)', fg: 'var(--warn)', icon: '!' },
  degraded: { bg: 'var(--warn-soft)', fg: 'var(--warn)', icon: '!' },
  refused: { bg: 'var(--danger-soft)', fg: 'var(--danger)', icon: '×' },
};

export function StatusPill({
  tone,
  label,
  delayMs = 0,
}: {
  tone: Tone;
  label: string;
  delayMs?: number;
}) {
  const style = TONES[tone];
  return (
    <span
      className="vd-pill"
      style={{ background: style.bg, color: style.fg, animationDelay: `${delayMs}ms` }}
    >
      <span aria-hidden="true">{style.icon}</span>
      {label}
    </span>
  );
}

export function VerifiedBadge({ verified }: { verified: boolean }) {
  const t = useTranslations('formula');
  return (
    <StatusPill
      tone={verified ? 'verified' : 'withheld'}
      label={verified ? t('verified') : t('withheld')}
      delayMs={350}
    />
  );
}

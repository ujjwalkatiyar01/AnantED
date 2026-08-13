'use client';

/**
 * Teacher-facing only. This component must never be rendered on a student
 * route — telling a child they are a "Slow Starter" is the harm the whole
 * privacy argument rests on, and the backend already strips the field from
 * every student response, so importing this into a student page would render
 * nothing anyway.
 */

const LABELS: Record<string, string> = {
  hidden_gem: 'Hidden Gem',
  quiet_analyst: 'Quiet Analyst',
  silent_topper: 'Silent Topper',
  slow_starter: 'Slow Starter',
  steady_middle: 'Steady Middle',
  consistent_performer: 'Consistent Performer',
  needs_support: 'Needs Support',
  effort_gap: 'Effort Gap',
  ratta_master: 'Ratta Master',
  neutral: 'Not assessed',
};

export function PersonaBadge({ persona }: { persona: string | null }) {
  if (!persona) return <span style={{ color: 'var(--ink-3)' }}>—</span>;

  return (
    <span
      className="inline-flex rounded-sm px-2 py-0.5 text-[11.5px] font-medium"
      style={{ background: 'var(--primary-soft)', color: 'var(--primary-deep)' }}
    >
      {LABELS[persona] ?? persona}
    </span>
  );
}

export function BandChip({ band }: { band: string | null }) {
  if (!band) return <span style={{ color: 'var(--ink-3)' }}>—</span>;
  const tone =
    band === 'high' ? 'var(--ok)' : band === 'low' ? 'var(--warn)' : 'var(--ink-2)';
  return (
    <span className="text-[12.5px] capitalize" style={{ color: tone }}>
      {band}
    </span>
  );
}

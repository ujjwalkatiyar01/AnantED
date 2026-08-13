'use client';

import { useTranslations } from 'next-intl';
import { timeRange } from '@/lib/format';
import type { Citation } from '@/types/api.generated';

/**
 * Every claim points somewhere. This is that "somewhere", made visible.
 *
 * The backend's citation validator has already rejected any moment id outside
 * the retrieved set, so anything rendered here is authorised by construction —
 * this component displays proof, it does not check it.
 */

export function EvidenceCard({
  citation,
  onSeek,
}: {
  citation: Citation;
  onSeek?: (ms: number) => void;
}) {
  const t = useTranslations('ask');
  const seekable = onSeek && citation.startMs !== undefined;

  return (
    <div
      className="rounded-none border-l-2 px-3 py-2.5 transition-colors duration-200"
      style={{ borderColor: 'var(--primary)', background: 'var(--primary-soft)' }}
    >
      <div className="flex items-center justify-between gap-3">
        <span className="text-[11px] font-medium uppercase tracking-wide" style={{ color: 'var(--primary-deep)' }}>
          {t('evidence')}
        </span>
        {citation.startMs !== undefined && citation.endMs !== undefined && (
          seekable ? (
            <button
              type="button"
              onClick={() => onSeek!(citation.startMs!)}
              className="text-[11px] tabular-nums underline-offset-2 hover:underline"
              style={{ color: 'var(--primary-deep)' }}
            >
              {timeRange(citation.startMs, citation.endMs)}
            </button>
          ) : (
            <span className="text-[11px] tabular-nums" style={{ color: 'var(--ink-3)' }}>
              {timeRange(citation.startMs, citation.endMs)}
            </span>
          )
        )}
      </div>

      {citation.transcriptSnippet && (
        <p className="mt-1.5 text-[12.5px] leading-relaxed" style={{ color: 'var(--ink-2)' }}>
          {citation.transcriptSnippet}
        </p>
      )}

      {citation.formulaLatex && (
        <p
          className="vd-formula mt-2 font-mono text-[12.5px]"
          dir="ltr"
          style={{ color: citation.formulaVerified === false ? 'var(--warn)' : 'var(--ink-2)' }}
        >
          {citation.formulaLatex}
        </p>
      )}
    </div>
  );
}

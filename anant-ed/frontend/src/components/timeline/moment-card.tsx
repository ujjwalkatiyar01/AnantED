'use client';

import { useTranslations } from 'next-intl';
import { FormulaBlock } from '@/components/formula/formula-block';
import { timeRange } from '@/lib/format';
import { dirFor } from '@/lib/rtl';
import type { Language, Moment } from '@/types/api.generated';

/**
 * One Moment: the unit everything cites.
 *
 * When a translation hasn't landed the card falls back to the source text
 * rather than rendering empty — a student reading Bangla mid-pipeline sees
 * English content, not a blank card.
 */

export function MomentCard({
  moment,
  language,
  translationAvailable,
  index = 0,
}: {
  moment: Moment;
  language: Language;
  translationAvailable: boolean;
  index?: number;
}) {
  const showTranslation = translationAvailable && moment.translatedTranscript !== null;
  const body = showTranslation ? moment.translatedTranscript! : moment.originalTranscript;
  const bodyLang: Language = showTranslation ? language : 'en';

  return (
    <article
      className="vd-card animate-rise"
      style={{ animationDelay: `${Math.min(index, 6) * 60}ms` }}
    >
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          {moment.topicLabel && (
            <h3 className="truncate text-[14px] font-medium">{moment.topicLabel}</h3>
          )}
          <p className="mt-0.5 text-[12px] tabular-nums" style={{ color: 'var(--ink-3)' }}>
            {timeRange(moment.startMs, moment.endMs)}
          </p>
        </div>
      </header>

      <p
        className="mt-3 text-[13.5px] leading-[1.75]"
        lang={bodyLang}
        dir={dirFor(bodyLang)}
      >
        {body}
      </p>

      {moment.formulaLatex && (
        <FormulaBlock
          latex={moment.formulaLatex}
          verified={moment.formulaVerified}
          className="mt-3.5"
        />
      )}

      {moment.ocrText && (
        <pre
          className="mt-3 overflow-x-auto whitespace-pre-wrap rounded-sm px-3 py-2 font-mono text-[11.5px] leading-relaxed"
          style={{ background: 'var(--glass-soft)', color: 'var(--ink-2)' }}
        >
          {moment.ocrText}
        </pre>
      )}
    </article>
  );
}

'use client';

import { useTranslations } from 'next-intl';
import { EvidenceCard } from '@/components/qa/evidence-card';
import { StatusPill } from '@/components/formula/verified-badge';
import { dirFor } from '@/lib/rtl';
import type { AskResponse, Language } from '@/types/api.generated';

/**
 * A refusal is a correct outcome, not a failure — it arrives as a 200 and is
 * rendered as an answer with a red pill, never as an error toast. The
 * `lectureCovers` list turns a dead end into a redirect.
 */

export function Answer({
  response,
  language,
  onAskTopic,
  onSeek,
}: {
  response: AskResponse;
  language: Language;
  onAskTopic?: (topic: string) => void;
  onSeek?: (ms: number) => void;
}) {
  const t = useTranslations('ask');

  if (!response.grounded) {
    return (
      <div className="vd-card animate-rise" lang={language} dir={dirFor(language)}>
        <StatusPill tone="refused" label={t('notCovered')} />
        <p className="mt-3 text-[14px] leading-relaxed">{response.answer}</p>

        {response.lectureCovers && response.lectureCovers.length > 0 && (
          <div className="mt-4">
            <p className="text-[12px]" style={{ color: 'var(--ink-3)' }}>
              {t('covers')}
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {response.lectureCovers.map((topic) => (
                <button
                  key={topic}
                  type="button"
                  onClick={() => onAskTopic?.(topic)}
                  className="rounded-sm px-2.5 py-1 text-[12px] transition-transform duration-200 hover:-translate-y-0.5"
                  style={{ background: 'var(--primary-soft)', color: 'var(--primary-deep)' }}
                >
                  {topic}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="vd-card animate-rise" lang={language} dir={dirFor(language)}>
      <p className="text-[14px] leading-[1.75]">{response.answer}</p>
      {response.citations.length > 0 && (
        <div className="mt-4 space-y-2">
          {response.citations.map((citation) => (
            <EvidenceCard key={citation.momentId} citation={citation} onSeek={onSeek} />
          ))}
        </div>
      )}
    </div>
  );
}

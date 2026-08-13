'use client';

import { useState } from 'react';
import { useTranslations } from 'next-intl';
import { useResource } from '@/hooks/use-lecture';
import { api } from '@/lib/api-client';
import { EmptyState, Skeleton } from '@/components/shared/empty-state';
import { dirFor } from '@/lib/rtl';
import type { Detail, Language } from '@/types/api.generated';

/**
 * Notes, already conditioned to this student's persona by the server.
 *
 * There is no persona control here and no persona in the payload: the label is
 * resolved from the session and never reaches the browser. Two students on the
 * same lecture get different wording and neither is told why.
 *
 * Simple/Detailed stacks on top of that server-side baseline.
 */

export function NotesPanel({
  lectureId,
  language,
}: {
  lectureId: string;
  language: Language;
}) {
  const t = useTranslations('notes');
  const [detail, setDetail] = useState<Detail>('simple');
  const { data, loading, error, notReady } = useResource(
    () => api.getNotes(lectureId, language, detail),
    [lectureId, language, detail],
  );

  if (loading) return <Skeleton lines={5} />;
  if (notReady) return <EmptyState title={t('notReady')} />;
  if (error || !data) return <EmptyState title={t('notReady')} />;

  const { sections } = data;
  const dir = dirFor(language);

  return (
    <div className="space-y-4" lang={language} dir={dir}>
      <div className="flex justify-end gap-1" dir="ltr">
        {(['simple', 'detailed'] as Detail[]).map((option) => (
          <button
            key={option}
            type="button"
            onClick={() => setDetail(option)}
            aria-pressed={detail === option}
            className="rounded-full px-3 py-1 text-[12.5px] transition-all duration-200"
            style={{
              background: detail === option ? 'var(--primary)' : 'var(--glass-soft)',
              color: detail === option ? 'var(--on-primary)' : 'var(--ink-2)',
            }}
          >
            {t(option)}
          </button>
        ))}
      </div>

      {sections.overview && (
        <section className="vd-card animate-rise">
          <h3 className="text-[13px] font-medium" style={{ color: 'var(--ink-3)' }}>
            {t('overview')}
          </h3>
          <p className="mt-2 text-[14px] leading-[1.75]">{sections.overview}</p>
        </section>
      )}

      {sections.topicWiseKeyPoints.length > 0 && (
        <section className="vd-card animate-rise" style={{ animationDelay: '70ms' }}>
          <h3 className="text-[13px] font-medium" style={{ color: 'var(--ink-3)' }}>
            {t('keyPoints')}
          </h3>
          <div className="mt-3 space-y-4">
            {sections.topicWiseKeyPoints.map((topic, i) => (
              <div key={`${topic.topic}-${i}`}>
                <p className="text-[13.5px] font-medium">{topic.topic}</p>
                <ul className="mt-1.5 space-y-1.5">
                  {topic.points.map((point, j) => (
                    <li
                      key={j}
                      className="text-[13.5px] leading-[1.7]"
                      style={{
                        color: 'var(--ink-2)',
                        borderInlineStart: '2px solid var(--primary-soft)',
                        paddingInlineStart: '10px',
                      }}
                    >
                      {point}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {sections.glossary.length > 0 && (
        <section className="vd-card animate-rise" style={{ animationDelay: '140ms' }}>
          <h3 className="text-[13px] font-medium" style={{ color: 'var(--ink-3)' }}>
            {t('glossary')}
          </h3>
          <dl className="mt-3 space-y-3">
            {sections.glossary.map((entry) => (
              <div key={entry.term}>
                <dt className="flex items-baseline gap-2 text-[13.5px] font-medium">
                  <span dir="ltr">{entry.term}</span>
                  {entry.keptInEnglish && (
                    <span
                      className="rounded-sm px-1.5 py-px text-[10.5px] font-normal"
                      style={{ background: 'var(--primary-soft)', color: 'var(--primary-deep)' }}
                    >
                      EN
                    </span>
                  )}
                </dt>
                <dd className="mt-0.5 text-[13px]" style={{ color: 'var(--ink-2)' }}>
                  {entry.meaning}
                </dd>
                {entry.evidence && (
                  <dd className="mt-0.5 text-[11.5px]" style={{ color: 'var(--ink-3)' }}>
                    {entry.evidence}
                  </dd>
                )}
              </div>
            ))}
          </dl>
        </section>
      )}

      {sections.recap && (
        <section className="vd-card animate-rise" style={{ animationDelay: '210ms' }}>
          <h3 className="text-[13px] font-medium" style={{ color: 'var(--ink-3)' }}>
            {t('recap')}
          </h3>
          <p className="mt-2 text-[14px] leading-[1.75]">{sections.recap}</p>
        </section>
      )}
    </div>
  );
}

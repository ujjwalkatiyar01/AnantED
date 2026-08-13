'use client';

import { useTranslations } from 'next-intl';
import { useResource } from '@/hooks/use-lecture';
import { api } from '@/lib/api-client';
import { BoardImage } from '@/components/board/board-image';
import { StatusPill } from '@/components/formula/verified-badge';
import { EmptyState, Skeleton } from '@/components/shared/empty-state';
import { dirFor } from '@/lib/rtl';
import type { Detail, Language } from '@/types/api.generated';

/**
 * Requirement 4: explaining a diagram, not dumping the text on it.
 *
 * `qualityStatus: 'degraded'` means the vision provider was unavailable and
 * this is an OCR-derived summary. We label it. Passing a fallback off as an
 * explanation is exactly the failure mode this product exists to avoid.
 */

export function VisualExplanation({
  lectureId,
  assetId,
  language,
  detail = 'simple',
}: {
  lectureId: string;
  assetId: string;
  language: Language;
  detail?: Detail;
}) {
  const t = useTranslations('board');
  const { data, loading, error } = useResource(
    () => api.explainVisual(lectureId, assetId, language, detail),
    [lectureId, assetId, language, detail],
  );

  if (loading) return <Skeleton lines={3} />;
  if (error || !data) return <EmptyState title={t('noBoard')} />;

  return (
    <article className="vd-card animate-rise space-y-3">
      <header className="flex items-center justify-between gap-3">
        <span className="text-[12px] capitalize" style={{ color: 'var(--ink-3)' }}>
          {data.visualType}
        </span>
        {data.qualityStatus === 'degraded' && (
          <StatusPill tone="degraded" label={t('degraded')} />
        )}
      </header>

      <BoardImage lectureId={lectureId} assetId={assetId} alt={data.description || data.visualType} />

      {data.explanation && (
        <p
          className="text-[13.5px] leading-[1.75]"
          lang={language}
          dir={dirFor(language)}
        >
          {data.explanation}
        </p>
      )}

      {data.qualityStatus === 'degraded' && (
        <p className="text-[12px]" style={{ color: 'var(--warn)' }}>
          {t('degradedBody')}
        </p>
      )}
    </article>
  );
}

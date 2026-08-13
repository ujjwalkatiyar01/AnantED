'use client';

import { useTranslations } from 'next-intl';
import { MomentCard } from '@/components/timeline/moment-card';
import { EmptyState, Skeleton } from '@/components/shared/empty-state';
import { useResource } from '@/hooks/use-lecture';
import { api } from '@/lib/api-client';
import type { Language } from '@/types/api.generated';

export function MomentTimeline({
  lectureId,
  language,
}: {
  lectureId: string;
  language: Language;
}) {
  const t = useTranslations('common');
  const { data, loading, error } = useResource(
    () => api.getMoments(lectureId, language),
    [lectureId, language],
  );

  if (loading) return <Skeleton lines={4} />;
  if (error || !data) return <EmptyState title={t('error')} />;
  if (data.items.length === 0) return <EmptyState title={t('loading')} />;

  return (
    <div className="space-y-3">
      {data.items.map((moment, i) => (
        <MomentCard
          key={moment.id}
          moment={moment}
          language={data.language}
          translationAvailable={data.translationAvailable}
          index={i}
        />
      ))}
    </div>
  );
}

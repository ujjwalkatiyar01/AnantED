'use client';

import Link from 'next/link';
import { useTranslations } from 'next-intl';
import { useResource } from '@/hooks/use-lecture';
import { api } from '@/lib/api-client';
import { EmptyState, Skeleton } from '@/components/shared/empty-state';
import { duration } from '@/lib/format';

/**
 * A student sees a lecture the moment `reconcile` publishes it as PARTIAL —
 * roughly two minutes after upload, while translation is still running. The
 * server's `detail` line says what is ready and what is still coming.
 */
export default function StudentLecturesPage() {
  const t = useTranslations('lectures');
  const { data, loading } = useResource(() => api.listLectures(), []);

  if (loading) return <Skeleton lines={3} />;

  const items = data?.items ?? [];
  if (items.length === 0) {
    return <EmptyState title={t('empty')} body={t('emptyBody')} />;
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-medium tracking-tight">{t('title')}</h1>

      <div className="grid gap-3 sm:grid-cols-2">
        {items.map((lecture, i) => (
          <Link
            key={lecture.id}
            href={`/lectures/${lecture.id}`}
            className="vd-card animate-rise block"
            style={{ animationDelay: `${Math.min(i, 6) * 60}ms` }}
          >
            <h2 className="text-[15px] font-medium">{lecture.title}</h2>

            <p className="mt-1 text-[12.5px]" style={{ color: 'var(--ink-2)' }}>
              {lecture.detail}
            </p>

            <div className="mt-3 flex flex-wrap items-center gap-3 text-[12px]" style={{ color: 'var(--ink-3)' }}>
              <span>{duration(lecture.durationMs)}</span>
              <span>{t('moments', { count: lecture.momentsCount })}</span>
              {lecture.targetLanguages.map((lang) => (
                <span
                  key={lang}
                  className="rounded-sm px-1.5 py-px uppercase"
                  style={{ background: 'var(--primary-soft)', color: 'var(--primary-deep)' }}
                >
                  {lang}
                </span>
              ))}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}

'use client';

import Link from 'next/link';
import { useTranslations } from 'next-intl';
import { useResource } from '@/hooks/use-lecture';
import { api } from '@/lib/api-client';
import { EmptyState, Skeleton } from '@/components/shared/empty-state';
import { duration } from '@/lib/format';

/**
 * The teacher's list.
 *
 * Note what the row action says: OPEN, never REVIEW. Nothing on this screen
 * gates a lecture — by the time a row appears here, students may already be
 * reading it. The "Already live" receipt states that as a fact.
 */
export default function TeacherDashboard() {
  const t = useTranslations('lectures');
  const status = useTranslations('status');
  const nav = useTranslations('nav');
  const { data, loading } = useResource(() => api.listLectures(), []);

  if (loading) return <Skeleton lines={3} />;

  const items = data?.items ?? [];

  return (
    <div className="space-y-4">
      <header className="flex items-center justify-between">
        <h1 className="text-xl font-medium tracking-tight">{t('title')}</h1>
        <Link href="/upload" className="vd-btn vd-btn-primary">
          {nav('upload')}
        </Link>
      </header>

      {items.length === 0 ? (
        <EmptyState
          title={t('emptyTeacher')}
          body={t('emptyBodyTeacher')}
          action={
            <Link href="/upload" className="vd-btn vd-btn-primary">
              {nav('upload')}
            </Link>
          }
        />
      ) : (
        <div className="space-y-2.5">
          {items.map((lecture, i) => (
            <article
              key={lecture.id}
              className="vd-card animate-rise flex flex-wrap items-center gap-4"
              style={{ animationDelay: `${Math.min(i, 6) * 60}ms` }}
            >
              <div className="min-w-0 flex-1">
                <h2 className="truncate text-[15px] font-medium">{lecture.title}</h2>
                <p className="mt-0.5 text-[12.5px]" style={{ color: 'var(--ink-2)' }}>
                  {lecture.detail}
                </p>
                <p className="mt-1.5 text-[12px]" style={{ color: 'var(--ink-3)' }}>
                  {duration(lecture.durationMs)} · {t('moments', { count: lecture.momentsCount })}
                </p>
              </div>

              {lecture.publishedAt && (
                <span className="vd-pill" style={{ background: 'var(--ok-soft)', color: 'var(--ok)' }}>
                  <span aria-hidden="true">✓</span>
                  {status('liveAlready')}
                </span>
              )}

              <div className="flex gap-2">
                <Link href={`/lectures/${lecture.id}/status`} className="vd-btn px-3 py-1.5 text-[12.5px]">
                  {status(lecture.processingStatus)}
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

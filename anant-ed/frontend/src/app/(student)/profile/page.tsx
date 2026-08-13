'use client';

import { useState } from 'react';
import { useTranslations } from 'next-intl';
import { useResource } from '@/hooks/use-lecture';
import { api } from '@/lib/api-client';
import { ThinkingTest } from '@/components/persona/thinking-test';
import { Skeleton } from '@/components/shared/empty-state';

/**
 * The student sees their own axes. They never see the persona those axes
 * resolve to — the field is absent from this response by construction.
 */
export default function StudentProfilePage() {
  const t = useTranslations('profile');
  const [retake, setRetake] = useState(false);
  const { data, loading, reload } = useResource(() => api.myProfile(), []);

  if (loading) return <Skeleton lines={3} />;
  if (!data) return null;

  const assessed = data.thinkingBand !== null;

  return (
    <div className="space-y-5">
      <h1 className="text-xl font-medium tracking-tight">{t('title')}</h1>

      <section className="vd-card animate-rise">
        <p className="text-[15px] font-medium">{data.displayName}</p>
        <dl className="mt-4 grid gap-4 sm:grid-cols-3">
          <Stat label={t('marks')} value={data.marks !== null ? `${data.marks}%` : '—'} />
          <Stat label={t('thinking')} value={data.thinkingBand ?? t('notAssessed')} />
          <Stat label={t('communication')} value={data.commBand ?? t('notAssessed')} />
        </dl>
      </section>

      {!assessed || retake ? (
        <ThinkingTest
          onDone={() => {
            setRetake(false);
            reload();
          }}
        />
      ) : (
        <button type="button" onClick={() => setRetake(true)} className="vd-btn">
          {t('takeTest')}
        </button>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[12px]" style={{ color: 'var(--ink-3)' }}>
        {label}
      </dt>
      <dd className="mt-1 text-[18px] font-medium capitalize">{value}</dd>
    </div>
  );
}

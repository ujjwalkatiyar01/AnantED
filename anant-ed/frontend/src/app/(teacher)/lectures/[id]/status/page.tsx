'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useTranslations } from 'next-intl';
import { useStatusPoll } from '@/hooks/use-status-poll';
import { StageProgress } from '@/components/upload/stage-progress';
import { Skeleton } from '@/components/shared/empty-state';
import { api } from '@/lib/api-client';

/**
 * What the teacher watches after uploading — and the only thing they do here
 * is watch. The one button is Retry, which resumes a failed stage from its
 * checkpoint. It cannot change what publishes.
 */
export default function LectureStatusPage() {
  const params = useParams<{ id: string }>();
  const lectureId = params.id;
  const t = useTranslations('common');
  const { status } = useStatusPoll(lectureId);
  const [retrying, setRetrying] = useState(false);

  async function retry() {
    setRetrying(true);
    try {
      await api.retry(lectureId);
    } finally {
      setRetrying(false);
    }
  }

  if (!status) return <Skeleton lines={5} />;

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <Link href="/dashboard" className="text-[13px]" style={{ color: 'var(--ink-2)' }}>
          ← {t('back')}
        </Link>
      </div>

      <StageProgress status={status} onRetry={retry} retrying={retrying} />
    </div>
  );
}

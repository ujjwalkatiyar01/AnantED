'use client';

import { useTranslations } from 'next-intl';
import { UploadForm } from '@/components/upload/upload-form';

export default function UploadPage() {
  const t = useTranslations('upload');

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <header className="animate-rise">
        <h1 className="text-xl font-medium tracking-tight">{t('title')}</h1>
        <p className="mt-1.5 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
          {t('subtitle')}
        </p>
      </header>

      <div className="animate-rise" style={{ animationDelay: '80ms' }}>
        <UploadForm />
      </div>
    </div>
  );
}

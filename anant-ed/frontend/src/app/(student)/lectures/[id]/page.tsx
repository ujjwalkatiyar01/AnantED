'use client';

import { useState } from 'react';
import { useParams } from 'next/navigation';
import { useTranslations } from 'next-intl';
import { useResource } from '@/hooks/use-lecture';
import { api } from '@/lib/api-client';
import { NotesPanel } from '@/components/notes/notes-panel';
import { MomentTimeline } from '@/components/timeline/moment-timeline';
import { AskBox } from '@/components/qa/ask-box';
import { SenseCard } from '@/components/glossary/sense-card';
import { VisualExplanation } from '@/components/board/visual-explanation';
import { LanguageSwitch } from '@/components/shared/language-switch';
import { EmptyState, Skeleton } from '@/components/shared/empty-state';
import { useLocale } from '@/hooks/use-locale';
import type { Language } from '@/types/api.generated';

type Tab = 'notes' | 'timeline' | 'board' | 'glossary' | 'ask';

/**
 * The student's lecture.
 *
 * Tabs are driven by capability flags: a lecture with no board does not show a
 * Board tab at all, rather than showing an empty one. What a lecture cannot
 * offer, it does not advertise.
 */
export default function StudentLecturePage() {
  const params = useParams<{ id: string }>();
  const lectureId = params.id;
  const tabs = useTranslations('tabs');
  const common = useTranslations('common');

  const { locale } = useLocale();
  const [language, setLanguage] = useState<Language>(locale);
  const [tab, setTab] = useState<Tab>('notes');

  const { data: lecture, loading, error } = useResource(
    () => api.getLecture(lectureId),
    [lectureId],
  );
  const { data: glossary } = useResource(
    () => api.getGlossary(lectureId, language),
    [lectureId, language],
  );

  if (loading) return <Skeleton lines={4} />;
  if (error || !lecture) return <EmptyState title={common('error')} />;

  const available: Tab[] = [
    'notes',
    'timeline',
    ...(lecture.capabilities.hasBoard ? (['board'] as Tab[]) : []),
    ...((glossary?.items.length ?? 0) > 0 ? (['glossary'] as Tab[]) : []),
    'ask',
  ];

  const languages = lecture.availableLanguages.map((l) => l.code);

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-medium tracking-tight">{lecture.title}</h1>
          <p className="mt-1 text-[12.5px]" style={{ color: 'var(--ink-3)' }}>
            {lecture.momentsCount} moments · {lecture.quality.sensesLocked} words resolved ·{' '}
            {lecture.quality.formulasVerified} formulas verified
          </p>
        </div>
        <LanguageSwitch value={language} onChange={setLanguage} available={languages} />
      </header>

      <nav
        className="flex gap-1 overflow-x-auto rounded-full p-1"
        style={{ background: 'var(--glass-soft)', border: '0.5px solid var(--line)' }}
      >
        {available.map((option) => (
          <button
            key={option}
            type="button"
            onClick={() => setTab(option)}
            aria-pressed={tab === option}
            className="whitespace-nowrap rounded-full px-4 py-1.5 text-[13px] transition-all duration-200"
            style={{
              background: tab === option ? 'var(--primary)' : 'transparent',
              color: tab === option ? 'var(--on-primary)' : 'var(--ink-2)',
              fontWeight: tab === option ? 500 : 400,
            }}
          >
            {tabs(option)}
          </button>
        ))}
      </nav>

      {tab === 'notes' && <NotesPanel lectureId={lectureId} language={language} />}
      {tab === 'timeline' && <MomentTimeline lectureId={lectureId} language={language} />}
      {tab === 'board' && <BoardTab lectureId={lectureId} language={language} />}
      {tab === 'glossary' && (
        <div className="grid gap-3 sm:grid-cols-2">
          {glossary?.items.map((item) => <SenseCard key={item.term} item={item} />)}
        </div>
      )}
      {tab === 'ask' && <AskBox lectureId={lectureId} language={language} />}
    </div>
  );
}

function BoardTab({ lectureId, language }: { lectureId: string; language: Language }) {
  const t = useTranslations('board');
  const { data } = useResource(() => api.getMoments(lectureId, language), [lectureId, language]);

  const assetIds = Array.from(new Set((data?.items ?? []).flatMap((m) => m.assetIds)));
  if (assetIds.length === 0) return <EmptyState title={t('noBoard')} />;

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {assetIds.map((assetId) => (
        <VisualExplanation
          key={assetId}
          lectureId={lectureId}
          assetId={assetId}
          language={language}
        />
      ))}
    </div>
  );
}

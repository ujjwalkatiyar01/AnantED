'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useTranslations } from 'next-intl';
import { api, ApiError } from '@/lib/api-client';
import { SourcePicker } from '@/components/upload/source-picker';
import { LANGUAGES } from '@/lib/rtl';
import { DEFAULT_CLASS_CODE } from '@/lib/constants';
import type { InputDoor, Language } from '@/types/api.generated';

/**
 * The one thing a teacher does.
 *
 * Submit sends the file and navigates straight to the status screen — the
 * backend returns a lecture id in under three seconds and processes in the
 * background. There is no review step after this, by design, so the form has
 * no "save as draft" and no publish control.
 */

export function UploadForm({ classCode = DEFAULT_CLASS_CODE }: { classCode?: string }) {
  const t = useTranslations('upload');
  const router = useRouter();

  const [door, setDoor] = useState<InputDoor>('video');
  const [title, setTitle] = useState('');
  const [sourceLanguage, setSourceLanguage] = useState<Language>('en');
  const [targets, setTargets] = useState<Language[]>(['en', 'hi']);
  const [media, setMedia] = useState<File | null>(null);
  const [transcript, setTranscript] = useState<File | null>(null);
  const [boards, setBoards] = useState<FileList | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const needsVideo = door === 'video';
  const needsTranscript = door !== 'video';
  const needsBoards = door === 'transcriptWithBoards';

  const ready =
    title.trim().length > 0 &&
    targets.length > 0 &&
    (needsVideo ? media !== null : transcript !== null) &&
    (!needsBoards || (boards?.length ?? 0) > 0);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!ready || busy) return;

    setBusy(true);
    setError(null);

    const form = new FormData();
    form.set('title', title.trim());
    form.set('classCode', classCode);
    form.set('inputDoor', door);
    form.set('sourceLanguage', sourceLanguage);
    form.set('targetLanguages', JSON.stringify(targets));
    if (needsVideo && media) form.set('media', media);
    if (needsTranscript && transcript) form.set('transcript', transcript);
    if (needsBoards && boards) Array.from(boards).forEach((file) => form.append('boards', file));

    try {
      const created = await api.createLecture(form);
      router.push(`/lectures/${created.id}/status`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Upload failed.');
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-5">
      <SourcePicker value={door} onChange={setDoor} />

      <div>
        <label htmlFor="title" className="mb-1.5 block text-[13px]" style={{ color: 'var(--ink-3)' }}>
          {t('lectureTitle')}
        </label>
        <input
          id="title"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          maxLength={200}
          className="vd-input"
          placeholder="Binary search trees"
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="src" className="mb-1.5 block text-[13px]" style={{ color: 'var(--ink-3)' }}>
            {t('sourceLanguage')}
          </label>
          <select
            id="src"
            value={sourceLanguage}
            onChange={(event) => setSourceLanguage(event.target.value as Language)}
            className="vd-input"
          >
            {LANGUAGES.map((lang) => (
              <option key={lang.code} value={lang.code}>
                {lang.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <span className="mb-1.5 block text-[13px]" style={{ color: 'var(--ink-3)' }}>
            {t('targetLanguages')}{' '}
            <span style={{ color: 'var(--ink-3)' }}>({targets.length})</span>
          </span>
          {/* Multi-select stays a toggle grid rather than a <select multiple>:
              the teacher needs to see at a glance which of the twelve are on. */}
          <div className="grid grid-cols-3 gap-1.5 sm:grid-cols-4">
            {LANGUAGES.map((lang) => {
              const on = targets.includes(lang.code);
              return (
                <button
                  key={lang.code}
                  type="button"
                  aria-pressed={on}
                  title={lang.label}
                  onClick={() =>
                    setTargets((prev) =>
                      on ? prev.filter((code) => code !== lang.code) : [...prev, lang.code],
                    )
                  }
                  lang={lang.code}
                  className="truncate rounded-full px-2.5 py-1.5 text-[12px] transition-all duration-200"
                  style={{
                    background: on ? 'var(--primary)' : 'var(--glass-soft)',
                    color: on ? 'var(--on-primary)' : 'var(--ink-2)',
                    border: '0.5px solid var(--line)',
                  }}
                >
                  {lang.native}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {needsVideo && (
        <FileField
          id="media"
          label={t('chooseFile')}
          accept="video/mp4,video/webm,video/quicktime"
          onChange={(files) => setMedia(files?.[0] ?? null)}
          selected={media?.name}
        />
      )}

      {needsTranscript && (
        <FileField
          id="transcript"
          label={t('chooseFile')}
          accept=".srt,.vtt,.txt,text/plain"
          onChange={(files) => setTranscript(files?.[0] ?? null)}
          selected={transcript?.name}
        />
      )}

      {needsBoards && (
        <FileField
          id="boards"
          label={t('chooseFile')}
          accept="image/jpeg,image/png"
          multiple
          onChange={setBoards}
          selected={boards ? `${boards.length} image(s)` : undefined}
        />
      )}

      {error && (
        <p className="text-[13px]" style={{ color: 'var(--danger)' }}>
          {error}
        </p>
      )}

      <button type="submit" className="vd-btn vd-btn-primary w-full sm:w-auto" disabled={!ready || busy}>
        {busy ? t('working') : t('submit')}
      </button>
    </form>
  );
}

function FileField({
  id,
  label,
  accept,
  multiple,
  onChange,
  selected,
}: {
  id: string;
  label: string;
  accept: string;
  multiple?: boolean;
  onChange: (files: FileList | null) => void;
  selected?: string;
}) {
  return (
    <div>
      <label
        htmlFor={id}
        className="flex cursor-pointer items-center justify-between rounded-card px-4 py-3.5 transition-all duration-[280ms] ease-soft hover:-translate-y-0.5"
        style={{ background: 'var(--glass-soft)', border: '0.5px dashed var(--line-strong)' }}
      >
        <span className="text-[13.5px]">{selected ?? label}</span>
        <span className="text-[12px]" style={{ color: 'var(--primary-deep)' }}>
          {selected ? '✓' : '+'}
        </span>
      </label>
      <input
        id={id}
        type="file"
        accept={accept}
        multiple={multiple}
        onChange={(event) => onChange(event.target.files)}
        className="sr-only"
      />
    </div>
  );
}

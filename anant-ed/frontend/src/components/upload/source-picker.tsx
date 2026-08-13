'use client';

import { useTranslations } from 'next-intl';
import type { InputDoor } from '@/types/api.generated';

/**
 * The three input doors. Picking one changes which files the form accepts and
 * which stages the backend runs — the capability flags then hide the tabs a
 * lecture cannot fill, rather than showing empty ones.
 */

const DOORS: { value: InputDoor; titleKey: string; hintKey: string }[] = [
  { value: 'video', titleKey: 'doorVideo', hintKey: 'doorVideoHint' },
  { value: 'transcript', titleKey: 'doorTranscript', hintKey: 'doorTranscriptHint' },
  { value: 'transcriptWithBoards', titleKey: 'doorBoth', hintKey: 'doorBothHint' },
];

export function SourcePicker({
  value,
  onChange,
}: {
  value: InputDoor;
  onChange: (door: InputDoor) => void;
}) {
  const t = useTranslations('upload');

  return (
    <fieldset className="grid gap-2.5 sm:grid-cols-3">
      <legend className="mb-2 text-[13px]" style={{ color: 'var(--ink-3)' }}>
        {t('door')}
      </legend>

      {DOORS.map((door) => {
        const active = value === door.value;
        return (
          <label
            key={door.value}
            className="cursor-pointer rounded-card p-3.5 transition-all duration-[280ms] ease-soft hover:-translate-y-0.5"
            style={{
              background: active ? 'var(--primary-soft)' : 'var(--glass-soft)',
              border: `${active ? '1.5px' : '0.5px'} solid ${active ? 'var(--primary)' : 'var(--line)'}`,
            }}
          >
            <input
              type="radio"
              name="inputDoor"
              value={door.value}
              checked={active}
              onChange={() => onChange(door.value)}
              className="sr-only"
            />
            <span className="block text-[13.5px] font-medium">{t(door.titleKey as never)}</span>
            <span className="mt-1 block text-[11.5px]" style={{ color: 'var(--ink-3)' }}>
              {t(door.hintKey as never)}
            </span>
          </label>
        );
      })}
    </fieldset>
  );
}

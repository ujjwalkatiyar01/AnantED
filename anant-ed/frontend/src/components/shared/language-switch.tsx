'use client';

import { useId } from 'react';
import { Globe } from 'lucide-react';
import { LANGUAGES } from '@/lib/rtl';
import type { Language } from '@/types/api.generated';

/**
 * Twelve languages do not fit in a pill row, so this is a native <select>.
 *
 * That is a deliberate choice over a custom dropdown: it is keyboard and
 * screen-reader correct for free, it opens as a native wheel on phones, and
 * it can express "this language exists but is not ready yet" with a disabled
 * <option> rather than hiding the language and leaving the student wondering.
 *
 * Names render in their own script — someone looking for Tamil scans for
 * தமிழ், not for the word "Tamil".
 */

export function LanguageSwitch({
  value,
  onChange,
  available,
  compact = false,
}: {
  value: Language;
  onChange: (lang: Language) => void;
  /** When given, languages outside this list are shown but not selectable. */
  available?: Language[];
  compact?: boolean;
}) {
  const id = useId();
  const ready = available ? LANGUAGES.filter((l) => available.includes(l.code)) : LANGUAGES;
  const pending = available ? LANGUAGES.filter((l) => !available.includes(l.code)) : [];

  return (
    <div
      className="inline-flex items-center gap-1.5 rounded-full ps-2.5 pe-1"
      style={{ background: 'var(--glass-soft)', border: '0.5px solid var(--line)' }}
    >
      <Globe className="h-3.5 w-3.5 shrink-0" style={{ color: 'var(--ink-3)' }} aria-hidden="true" />
      <label htmlFor={id} className="sr-only">
        Language
      </label>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value as Language)}
        className="cursor-pointer appearance-none bg-transparent py-1.5 pe-1 text-[13px] outline-none"
        style={{ color: 'var(--ink)' }}
      >
        {pending.length > 0 ? (
          <>
            <optgroup label="Ready">
              {ready.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {compact ? lang.native : `${lang.native} · ${lang.label}`}
                </option>
              ))}
            </optgroup>
            <optgroup label="Still translating">
              {pending.map((lang) => (
                <option key={lang.code} value={lang.code} disabled>
                  {compact ? lang.native : `${lang.native} · ${lang.label}`}
                </option>
              ))}
            </optgroup>
          </>
        ) : (
          ready.map((lang) => (
            <option key={lang.code} value={lang.code}>
              {compact ? lang.native : `${lang.native} · ${lang.label}`}
            </option>
          ))
        )}
      </select>
    </div>
  );
}

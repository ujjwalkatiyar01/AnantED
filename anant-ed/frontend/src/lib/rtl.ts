/**
 * Direction handling for the supported languages.
 *
 * Arabic flips the layout, but a formula has no language — KaTeX blocks are
 * forced back to LTR by the `[dir='rtl'] .katex` rule in globals.css. This
 * module only decides container direction.
 */

import type { Language } from '@/types/api.generated';

/**
 * Shared with i18n.ts (server) and use-locale.ts (client). It lives here
 * rather than in i18n.ts because that module imports next/headers, which
 * cannot be pulled into a client bundle.
 */
export const LOCALE_COOKIE = 'anantEd.locale';
export const DEFAULT_LOCALE: Language = 'en';

const RTL_LANGUAGES = new Set<Language>(['ar']);

export function isRtl(lang: Language): boolean {
  return RTL_LANGUAGES.has(lang);
}

export function dirFor(lang: Language): 'rtl' | 'ltr' {
  return isRtl(lang) ? 'rtl' : 'ltr';
}

/**
 * Mirrors backend/app/core/languages.py, in the same order. `label` is the
 * English name (for a11y and search); `native` is what the reader actually
 * scans for — someone looking for Tamil looks for தமிழ், not "Tamil".
 */
export const LANGUAGES: { code: Language; label: string; native: string }[] = [
  { code: 'en', label: 'English', native: 'English' },
  { code: 'hi', label: 'Hindi', native: 'हिन्दी' },
  { code: 'bn', label: 'Bangla', native: 'বাংলা' },
  { code: 'mr', label: 'Marathi', native: 'मराठी' },
  { code: 'gu', label: 'Gujarati', native: 'ગુજરાતી' },
  { code: 'te', label: 'Telugu', native: 'తెలుగు' },
  { code: 'ta', label: 'Tamil', native: 'தமிழ்' },
  { code: 'pa', label: 'Punjabi', native: 'ਪੰਜਾਬੀ' },
  { code: 'ar', label: 'Arabic', native: 'العربية' },
  { code: 'zh', label: 'Chinese', native: '中文' },
  { code: 'ja', label: 'Japanese', native: '日本語' },
  { code: 'ko', label: 'Korean', native: '한국어' },
  { code: 'es', label: 'Spanish', native: 'Español' },
  { code: 'fr', label: 'French', native: 'Français' },
];

export function isLanguage(value: string): value is Language {
  return LANGUAGES.some((l) => l.code === value);
}

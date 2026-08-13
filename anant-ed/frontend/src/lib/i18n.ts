import { getRequestConfig } from 'next-intl/server';
import { cookies } from 'next/headers';
import { DEFAULT_LOCALE, LOCALE_COOKIE } from '@/lib/rtl';

/**
 * The UI itself is translated, not only the lecture content — a student who
 * needs Hindi notes should not have to read English navigation.
 *
 * Locale comes from a cookie rather than a URL segment: language is a property
 * of the reader, not of the lecture, and the same lecture URL must be
 * shareable between two students reading it in two languages.
 */

const SUPPORTED = ['en', 'hi', 'bn', 'mr', 'gu', 'te', 'ta', 'pa', 'ar', 'zh', 'ja', 'ko', 'es', 'fr'];

export default getRequestConfig(async () => {
  const cookie = cookies().get(LOCALE_COOKIE)?.value;
  const locale = cookie && SUPPORTED.includes(cookie) ? cookie : DEFAULT_LOCALE;

  return {
    locale,
    // Pinned, not inferred. Server and browser must format a timestamp
    // identically or React reports a hydration mismatch — and the classroom
    // this is built for is in one place.
    timeZone: 'Asia/Kolkata',
    messages: (await import(`../../messages/${locale}.json`)).default,
  };
});

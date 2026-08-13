'use client';

import { useEffect, useRef } from 'react';
import { useTranslations } from 'next-intl';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import { VerifiedBadge } from '@/components/formula/verified-badge';

/**
 * A formula has no language.
 *
 * KaTeX renders offline (no CDN, no network on demo day) and the `vd-formula`
 * class forces LTR inside an RTL container — an Arabic reader still sees
 * O(log n) left to right.
 *
 * When `verified` is false the item was withheld by the backend's byte-diff.
 * We render the source and say why, rather than showing a translated formula
 * we cannot vouch for. Degrading to less, never to wrong.
 */

export function FormulaBlock({
  latex,
  verified,
  className = '',
}: {
  latex: string;
  verified: boolean;
  className?: string;
}) {
  const t = useTranslations('formula');
  const host = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!host.current) return;
    try {
      katex.render(latex, host.current, { throwOnError: false, displayMode: false });
    } catch {
      // A malformed span must never blank the card — show the raw source.
      host.current.textContent = latex;
    }
  }, [latex]);

  return (
    <div className={className}>
      <div className="flex flex-wrap items-center gap-3">
        <span ref={host} dir="ltr" className="vd-formula text-[15px]" />
        <VerifiedBadge verified={verified} />
      </div>
      {!verified && (
        <p className="mt-2 text-[12px]" style={{ color: 'var(--ink-2)' }}>
          {t('withheldBody')}
        </p>
      )}
    </div>
  );
}

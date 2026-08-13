'use client';

import { useId, useState } from 'react';
import { useTranslations } from 'next-intl';
import type { GlossaryItem } from '@/types/api.generated';

/**
 * The sharpest thing this product does, as an interaction.
 *
 * The term is clickable because the *reason* is the point: the board decided
 * this meaning, and the student can see the evidence and what was rejected.
 * A static badge would assert; this shows the working.
 *
 * The reveal is a max-height transition rather than a mount/unmount so the
 * evidence text stays in the DOM for screen readers and Cmd-F.
 */

export function SenseTerm({ item }: { item: GlossaryItem }) {
  const t = useTranslations('glossary');
  const [open, setOpen] = useState(false);
  const panelId = useId();

  return (
    <span className="inline">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-controls={panelId}
        className="inline-block rounded-sm px-2 py-px font-medium transition-[transform,background] duration-200 ease-soft hover:-translate-y-0.5 hover:scale-[1.04]"
        style={{
          color: open ? 'var(--on-primary)' : 'var(--primary-deep)',
          background: open ? 'var(--primary)' : 'var(--primary-soft)',
          borderBottom: open ? '1.5px dashed transparent' : '1.5px dashed var(--primary)',
        }}
      >
        {item.term}
      </button>

      <span
        id={panelId}
        className="block overflow-hidden transition-[max-height,opacity,margin] duration-[400ms] ease-soft"
        style={{
          maxHeight: open ? 220 : 0,
          opacity: open ? 1 : 0,
          marginTop: open ? 10 : 0,
        }}
      >
        <SenseEvidence item={item} />
      </span>
    </span>
  );
}

export function SenseEvidence({ item }: { item: GlossaryItem }) {
  const t = useTranslations('glossary');

  return (
    <span
      className="block rounded-none border-l-2 px-3 py-2.5 text-[12.5px] leading-relaxed"
      style={{ borderColor: 'var(--primary)', background: 'var(--primary-soft)' }}
    >
      <strong className="font-medium" style={{ color: 'var(--ink)' }}>
        {t('whyTitle')}
      </strong>
      <span className="mt-1 block" style={{ color: 'var(--ink-2)' }}>
        {item.chosenSense}
      </span>
      <span className="mt-1.5 block" style={{ color: 'var(--ink-2)' }}>
        {item.evidence}
      </span>

      {item.rejected.length > 0 && (
        <span className="mt-2 block text-[11.5px]" style={{ color: 'var(--ink-3)' }}>
          {t('rejected')}:{' '}
          {item.rejected.map((rejected, i) => (
            <span key={rejected}>
              {i > 0 && ' · '}
              <s className="opacity-75">{rejected}</s>
            </span>
          ))}
        </span>
      )}

      {!item.resolved && (
        <span className="mt-2 block text-[11.5px]" style={{ color: 'var(--warn)' }}>
          {t('unresolved')}
        </span>
      )}
    </span>
  );
}

/** Full card form, used on the Words tab. */
export function SenseCard({ item }: { item: GlossaryItem }) {
  const t = useTranslations('glossary');

  return (
    <article className="vd-card animate-rise">
      <header className="flex items-baseline justify-between gap-3">
        <h3 className="text-[15px] font-medium">{item.term}</h3>
        {item.keptInEnglish && (
          <span
            className="vd-pill"
            style={{ background: 'var(--primary-soft)', color: 'var(--primary-deep)' }}
          >
            {t('keptInEnglish')}
          </span>
        )}
      </header>
      <div className="mt-3">
        <SenseEvidence item={item} />
      </div>
    </article>
  );
}

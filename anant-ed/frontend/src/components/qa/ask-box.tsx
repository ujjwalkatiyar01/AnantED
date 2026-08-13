'use client';

import { useCallback, useRef, useState } from 'react';
import { useTranslations } from 'next-intl';
import { api, ApiError } from '@/lib/api-client';
import { Answer } from '@/components/qa/answer';
import { dirFor } from '@/lib/rtl';
import type { AskResponse, Detail, Language } from '@/types/api.generated';

/**
 * The chat surface — the only place a student "asks for" anything.
 *
 * The thread rendered here is display only. Every request sends just the
 * current question: the backend tutor is stateless by design, so we must not
 * imply otherwise by shipping history it will ignore.
 *
 * Quick-intent chips pass `intent` as a literal, which skips LLM
 * classification server-side. A tap should never be routed through a model.
 */

interface Turn {
  id: string;
  question: string;
  response?: AskResponse;
  error?: string;
}

/**
 * Quick intents. The label is what the student taps; `intent` is the literal
 * the router uses verbatim, so these never go through classification.
 */
const INTENT_CHIPS = ['notes', 'formula', 'visual', 'glossary'] as const;

export function AskBox({
  lectureId,
  language,
  detail = 'simple',
  onSeek,
}: {
  lectureId: string;
  language: Language;
  detail?: Detail;
  onSeek?: (ms: number) => void;
}) {
  const t = useTranslations('ask');
  const [question, setQuestion] = useState('');
  const [turns, setTurns] = useState<Turn[]>([]);
  const [pending, setPending] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const send = useCallback(
    async (text: string, intent?: string) => {
      const trimmed = text.trim();
      if (!trimmed || pending) return;

      const id = `${Date.now()}`;
      setTurns((prev) => [...prev, { id, question: trimmed }]);
      setQuestion('');
      setPending(true);

      try {
        const response = await api.ask(lectureId, {
          question: trimmed,
          language,
          detail,
          ...(intent ? { intent } : {}),
        });
        setTurns((prev) => prev.map((turn) => (turn.id === id ? { ...turn, response } : turn)));
      } catch (err) {
        const message =
          err instanceof ApiError && err.status === 429 ? t('rateLimited') : t('thinking');
        setTurns((prev) => prev.map((turn) => (turn.id === id ? { ...turn, error: message } : turn)));
      } finally {
        setPending(false);
        inputRef.current?.focus();
      }
    },
    [lectureId, language, detail, pending, t],
  );

  return (
    <section className="space-y-4">
      {turns.map((turn) => (
        <div key={turn.id} className="space-y-3">
          <div className="flex justify-end">
            <p
              className="max-w-[85%] rounded-card px-3.5 py-2 text-[13.5px]"
              style={{ background: 'var(--primary)', color: 'var(--on-primary)' }}
              lang={language}
              dir={dirFor(language)}
            >
              {turn.question}
            </p>
          </div>

          {turn.response && (
            <Answer
              response={turn.response}
              language={language}
              onSeek={onSeek}
              onAskTopic={(topic) => send(topic)}
            />
          )}

          {turn.error && (
            <p className="text-[13px]" style={{ color: 'var(--warn)' }}>
              {turn.error}
            </p>
          )}

          {!turn.response && !turn.error && (
            <div className="vd-glass flex items-center gap-2.5 px-4 py-3">
              <span
                className="animate-shimmer h-1.5 w-24 rounded-full"
                style={{
                  background:
                    'linear-gradient(90deg, var(--primary-soft) 25%, var(--primary) 50%, var(--primary-soft) 75%)',
                  backgroundSize: '200% 100%',
                }}
              />
              <span className="text-[12.5px]" style={{ color: 'var(--ink-3)' }}>
                {t('thinking')}
              </span>
            </div>
          )}
        </div>
      ))}

      <div className="flex flex-wrap gap-2">
        {INTENT_CHIPS.map((intent) => (
          <button
            key={intent}
            type="button"
            disabled={pending}
            onClick={() => send(t(`chips.${intent}` as never), intent)}
            className="rounded-full px-3 py-1.5 text-[12.5px] transition-transform duration-200 hover:-translate-y-0.5 disabled:opacity-50"
            style={{ background: 'var(--primary-soft)', color: 'var(--primary-deep)' }}
          >
            {t(`chips.${intent}` as never)}
          </button>
        ))}
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault();
          send(question);
        }}
        className="flex gap-2"
      >
        <input
          ref={inputRef}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder={t('placeholder')}
          className="vd-input flex-1"
          lang={language}
          dir={dirFor(language)}
          maxLength={2000}
          aria-label={t('placeholder')}
        />
        <button type="submit" className="vd-btn vd-btn-primary" disabled={pending || !question.trim()}>
          {t('send')}
        </button>
      </form>
    </section>
  );
}

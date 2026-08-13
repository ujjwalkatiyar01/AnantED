'use client';

import { useState } from 'react';
import { useTranslations } from 'next-intl';
import { api } from '@/lib/api-client';

/**
 * Eight questions in, two bands out.
 *
 * The response deliberately contains no persona — the student sees their own
 * axes (how they think, how they communicate) and never the label those axes
 * resolve to. That asymmetry is the product's position on profiling children,
 * and it is enforced by the server, not by this component choosing not to render.
 */

const QUESTIONS: { prompt: string; options: string[] }[] = [
  {
    prompt: 'A new topic starts. What helps you most first?',
    options: ['A worked example', 'The rule stated plainly', 'Where it is used', 'Why it works'],
  },
  {
    prompt: 'You hit a problem you have not seen before.',
    options: ['Look for a similar solved one', 'Try something and adjust', 'Break it into parts', 'Reason from the idea behind it'],
  },
  {
    prompt: 'A formula is on the board.',
    options: ['Copy it exactly', 'Copy it and note when to use it', 'Ask where it comes from', 'Try to derive it yourself'],
  },
  {
    prompt: 'You got an answer wrong.',
    options: ['Learn the right answer', 'Redo the steps', 'Find which step broke', 'Find why that step was wrong'],
  },
  {
    prompt: 'You do not understand something in class.',
    options: ['Stay quiet and look it up later', 'Ask a friend after class', 'Ask the teacher after class', 'Ask right away'],
  },
  {
    prompt: 'A classmate asks you to explain something you know.',
    options: ['Point them to notes', 'Explain briefly', 'Explain with an example', 'Walk them through it fully'],
  },
  {
    prompt: 'Group work.',
    options: ['Prefer to work alone', 'Contribute if asked', 'Share ideas readily', 'Usually lead the discussion'],
  },
  {
    prompt: 'You disagree with something said in class.',
    options: ['Keep it to yourself', 'Mention it to a friend', 'Raise it politely later', 'Say so at the time'],
  },
];

export function ThinkingTest({ onDone }: { onDone?: () => void }) {
  const t = useTranslations('profile');
  const [answers, setAnswers] = useState<(number | null)[]>(Array(8).fill(null));
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const complete = answers.every((a) => a !== null);

  async function submit() {
    if (!complete || saving) return;
    setSaving(true);
    try {
      await api.submitAssessment(answers as number[]);
      setSaved(true);
      onDone?.();
    } finally {
      setSaving(false);
    }
  }

  if (saved) {
    return (
      <div className="vd-card animate-rise">
        <p className="text-[14px]">{t('testDone')}</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {QUESTIONS.map((question, qi) => (
        <fieldset
          key={qi}
          className="vd-card animate-rise"
          style={{ animationDelay: `${Math.min(qi, 6) * 50}ms` }}
        >
          <legend className="text-[13.5px] font-medium">{question.prompt}</legend>
          <div className="mt-3 grid gap-1.5">
            {question.options.map((option, oi) => {
              const active = answers[qi] === oi;
              return (
                <label
                  key={oi}
                  className="cursor-pointer rounded-sm px-3 py-2 text-[13px] transition-all duration-200"
                  style={{
                    background: active ? 'var(--primary-soft)' : 'transparent',
                    color: active ? 'var(--primary-deep)' : 'var(--ink-2)',
                    border: `0.5px solid ${active ? 'var(--primary)' : 'var(--line)'}`,
                  }}
                >
                  <input
                    type="radio"
                    name={`q${qi}`}
                    checked={active}
                    onChange={() =>
                      setAnswers((prev) => prev.map((value, i) => (i === qi ? oi : value)))
                    }
                    className="sr-only"
                  />
                  {option}
                </label>
              );
            })}
          </div>
        </fieldset>
      ))}

      <button type="button" onClick={submit} disabled={!complete || saving} className="vd-btn vd-btn-primary">
        {saving ? '…' : t('takeTest')}
      </button>
    </div>
  );
}

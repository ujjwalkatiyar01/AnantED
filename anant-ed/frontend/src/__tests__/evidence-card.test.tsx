import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { NextIntlClientProvider } from 'next-intl';
import { Answer } from '@/components/qa/answer';
import { SenseTerm } from '@/components/glossary/sense-card';
import messages from '../../messages/en.json';
import type { AskResponse, GlossaryItem } from '@/types/api.generated';

function wrap(ui: React.ReactNode) {
  return render(
    <NextIntlClientProvider locale="en" messages={messages}>
      {ui}
    </NextIntlClientProvider>,
  );
}

const GROUNDED: AskResponse = {
  questionId: 'q1',
  grounded: true,
  intent: 'ask',
  answer: 'Every comparison halves the search space.',
  citations: [
    {
      momentId: 'm1',
      startMs: 425_000,
      endMs: 478_000,
      transcriptSnippet: 'every step removes about half of the remaining search space',
    },
  ],
  modelPath: 'mock',
};

const REFUSAL: AskResponse = {
  questionId: 'q2',
  grounded: false,
  intent: 'ask',
  answer: 'This lecture does not answer that.',
  citations: [],
  modelPath: 'mock',
  refusalReason: 'NO_SUFFICIENT_EVIDENCE',
  lectureCovers: ['binary search', 'tree traversal'],
};

describe('Answer', () => {
  it('shows the evidence behind a grounded answer', () => {
    wrap(<Answer response={GROUNDED} language="en" />);
    expect(screen.getByText(GROUNDED.answer)).toBeInTheDocument();
    expect(screen.getByText(/removes about half/)).toBeInTheDocument();
    expect(screen.getByText('07:05 – 07:58')).toBeInTheDocument();
  });

  it('renders a refusal as an answer, not an error, and offers a way forward', () => {
    wrap(<Answer response={REFUSAL} language="en" />);
    expect(screen.getByText(messages.ask.notCovered)).toBeInTheDocument();
    expect(screen.getByText('binary search')).toBeInTheDocument();
    // a refusal must never carry citations
    expect(screen.queryByText(messages.ask.evidence)).not.toBeInTheDocument();
  });

  it('lets a student pivot to a topic the lecture does cover', async () => {
    const onAskTopic = vi.fn();
    wrap(<Answer response={REFUSAL} language="en" onAskTopic={onAskTopic} />);
    await userEvent.click(screen.getByText('tree traversal'));
    expect(onAskTopic).toHaveBeenCalledWith('tree traversal');
  });
});

const ROOT: GlossaryItem = {
  term: 'root',
  chosenSense: 'the topmost node of a tree',
  keptInEnglish: true,
  rejected: ['जड़ (plant root)', 'वर्गमूल (square root)'],
  evidence: 'board showed a tree diagram at 07:05',
  evidenceMomentId: 'm1',
  evidenceAssetId: 'a1',
  confidence: 0.95,
  resolved: true,
};

describe('SenseTerm', () => {
  it('reveals the board evidence and the rejected meanings on click', async () => {
    wrap(<SenseTerm item={ROOT} />);
    const term = screen.getByRole('button', { name: 'root' });
    expect(term).toHaveAttribute('aria-expanded', 'false');

    await userEvent.click(term);
    expect(term).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText(ROOT.evidence)).toBeInTheDocument();
    expect(screen.getByText('जड़ (plant root)')).toBeInTheDocument();
  });
});

import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { FormulaBlock } from '@/components/formula/formula-block';
import messages from '../../messages/en.json';

/**
 * Guards the claim the verified badge makes.
 *
 * A withheld formula must say so on screen — silently rendering an unverified
 * formula the same way as a verified one would make the badge meaningless.
 */

function wrap(ui: React.ReactNode) {
  return render(
    <NextIntlClientProvider locale="en" messages={messages}>
      {ui}
    </NextIntlClientProvider>,
  );
}

describe('FormulaBlock', () => {
  it('marks a verified formula and shows no warning', () => {
    wrap(<FormulaBlock latex="O(\\log n)" verified />);
    expect(screen.getByText(messages.formula.verified)).toBeInTheDocument();
    expect(screen.queryByText(messages.formula.withheldBody)).not.toBeInTheDocument();
  });

  it('says a withheld formula was withheld, and why', () => {
    wrap(<FormulaBlock latex="O(\\log n)" verified={false} />);
    expect(screen.getByText(messages.formula.withheld)).toBeInTheDocument();
    expect(screen.getByText(messages.formula.withheldBody)).toBeInTheDocument();
  });

  it('renders LTR so a formula survives an RTL page', () => {
    const { container } = wrap(<FormulaBlock latex="O(\\log n)" verified />);
    expect(container.querySelector('.vd-formula')).toHaveAttribute('dir', 'ltr');
  });
});

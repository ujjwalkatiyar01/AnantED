import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

/**
 * The shadcn class merger. `twMerge` resolves Tailwind conflicts so a caller's
 * `className` genuinely overrides a component's default rather than depending
 * on stylesheet order.
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

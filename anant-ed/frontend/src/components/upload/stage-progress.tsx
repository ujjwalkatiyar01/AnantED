'use client';

import { useTranslations } from 'next-intl';
import { counts, elapsed } from '@/lib/format';
import type { StatusResponse } from '@/types/api.generated';

/**
 * The processing screen.
 *
 * Two rules from the contract are visible here:
 *   1. The stage list comes from the server. Nothing is hardcoded — the client
 *      renders whatever arrives, so a pipeline change needs no frontend edit.
 *   2. Progress is counts ("14 of 19 boards"), never a percentage.
 *
 * And the thing that is NOT here: any publish or approve control. When
 * `publishedAt` is set while still PROCESSING, that is the early publish —
 * we report it as a fact ("students already have this"), not as an action.
 */

const DOT: Record<string, string> = {
  done: 'var(--ok)',
  running: 'var(--primary)',
  failed: 'var(--danger)',
  waiting: 'var(--ink-3)',
};

export function StageProgress({
  status,
  onRetry,
  retrying,
}: {
  status: StatusResponse;
  onRetry?: () => void;
  retrying?: boolean;
}) {
  const t = useTranslations('status');
  const parallel = new Set(status.parallelGroup);

  return (
    <div className="space-y-4">
      <header className="vd-card">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[15px] font-medium">{t(status.processingStatus as never)}</p>
            <p className="mt-0.5 text-[12px]" style={{ color: 'var(--ink-3)' }}>
              {elapsed(status.elapsedMs)}
            </p>
          </div>

          {status.publishedAt && (
            <span className="vd-pill" style={{ background: 'var(--ok-soft)', color: 'var(--ok)' }}>
              <span aria-hidden="true">✓</span>
              {t('liveAlready')}
            </span>
          )}
        </div>

        {status.warnings.length > 0 && (
          <ul className="mt-3 space-y-1">
            {status.warnings.map((warning) => (
              <li key={`${warning.code}-${warning.message}`} className="text-[12px]" style={{ color: 'var(--warn)' }}>
                {warning.message}
              </li>
            ))}
          </ul>
        )}

        {status.retryable && onRetry && (
          <button type="button" onClick={onRetry} disabled={retrying} className="vd-btn mt-4">
            {retrying ? t('retrying') : t('retry')}
          </button>
        )}
      </header>

      <ol className="space-y-1.5">
        {status.stages.map((stage, i) => {
          const count = counts(stage.done, stage.total);
          return (
            <li
              key={stage.key}
              className="vd-glass flex items-center gap-3 px-4 py-3 animate-rise"
              style={{ animationDelay: `${Math.min(i, 8) * 40}ms` }}
            >
              <span
                aria-hidden="true"
                className="h-2 w-2 shrink-0 rounded-full"
                style={{
                  background: DOT[stage.state] ?? DOT.waiting,
                  boxShadow: stage.state === 'running' ? '0 0 0 4px var(--primary-soft)' : 'none',
                  transition: 'background .3s ease, box-shadow .3s ease',
                }}
              />

              <span className="min-w-0 flex-1">
                <span className="block truncate text-[13.5px]">{stage.label}</span>
                {parallel.has(stage.key) && (
                  <span className="text-[11px]" style={{ color: 'var(--ink-3)' }}>
                    parallel
                  </span>
                )}
              </span>

              <span className="shrink-0 text-[12px] tabular-nums" style={{ color: 'var(--ink-3)' }}>
                {count ?? (stage.elapsedMs !== undefined ? elapsed(stage.elapsedMs) : '')}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

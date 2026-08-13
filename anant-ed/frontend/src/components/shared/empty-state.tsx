'use client';

/**
 * An empty state is an invitation, not an apology. It names the space and
 * explains when it fills — never "Nothing here yet."
 */

export function EmptyState({
  title,
  body,
  action,
}: {
  title: string;
  body?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="vd-glass animate-rise px-6 py-12 text-center">
      <p className="text-[15px] font-medium">{title}</p>
      {body && (
        <p className="mx-auto mt-2 max-w-sm text-[13px]" style={{ color: 'var(--ink-2)' }}>
          {body}
        </p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

/** Shimmer placeholder. Matches the shape of what is coming, not a spinner. */
export function Skeleton({ lines = 3 }: { lines?: number }) {
  return (
    <div className="vd-glass animate-rise space-y-3 p-5">
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className="animate-shimmer h-3 rounded-full"
          style={{
            width: `${100 - i * 12}%`,
            background:
              'linear-gradient(90deg, var(--primary-soft) 25%, var(--primary-hover) 50%, var(--primary-soft) 75%)',
            backgroundSize: '200% 100%',
          }}
        />
      ))}
    </div>
  );
}

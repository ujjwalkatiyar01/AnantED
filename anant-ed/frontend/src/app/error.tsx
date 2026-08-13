'use client';

export default function ErrorBoundary({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center px-5 text-center">
      <p className="text-[15px] font-medium">Something went wrong.</p>
      <p className="mt-1.5 text-[13px]" style={{ color: 'var(--ink-2)' }}>
        Your work is safe — the lecture keeps processing on the server.
      </p>
      <button type="button" onClick={reset} className="vd-btn vd-btn-primary mx-auto mt-5">
        Try again
      </button>
    </main>
  );
}

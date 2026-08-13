import Link from 'next/link';

/**
 * A 404 here may mean "does not exist" or "you are not enrolled" — the API
 * refuses to distinguish them, and neither does this page.
 */
export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center px-5 text-center">
      <p className="text-[15px] font-medium">Not found</p>
      <p className="mt-1.5 text-[13px]" style={{ color: 'var(--ink-2)' }}>
        This page doesn&apos;t exist, or it isn&apos;t yours to open.
      </p>
      <Link href="/" className="vd-btn mx-auto mt-5">
        Go back
      </Link>
    </main>
  );
}

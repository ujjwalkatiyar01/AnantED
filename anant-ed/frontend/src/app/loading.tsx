export default function Loading() {
  return (
    <main className="mx-auto max-w-5xl px-4 py-16">
      <div
        className="animate-shimmer h-3 w-40 rounded-full"
        style={{
          background:
            'linear-gradient(90deg, var(--primary-soft) 25%, var(--primary-hover) 50%, var(--primary-soft) 75%)',
          backgroundSize: '200% 100%',
        }}
      />
    </main>
  );
}

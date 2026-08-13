/** Display helpers. Progress is always counts, never a synthetic percentage. */

export function timecode(ms: number): string {
  const total = Math.floor(ms / 1000);
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

export function timeRange(startMs: number, endMs: number): string {
  return `${timecode(startMs)} – ${timecode(endMs)}`;
}

export function duration(ms: number | null): string {
  if (!ms) return '—';
  const minutes = Math.round(ms / 60000);
  return `${minutes} min`;
}

export function elapsed(ms: number): string {
  const s = Math.round(ms / 1000);
  if (s < 60) return `${s}s`;
  return `${Math.floor(s / 60)}m ${s % 60}s`;
}

/** "14 of 19 boards" — checkable. "74%" would be a fiction. */
export function counts(done?: number, total?: number | null): string | null {
  if (done === undefined) return null;
  if (total === undefined || total === null) return `${done}`;
  return `${done} of ${total}`;
}

'use client';

import { useEffect, useRef, useState } from 'react';
import { api } from '@/lib/api-client';
import type { StatusResponse } from '@/types/api.generated';

/**
 * Polls the processing status every 3.5s while non-terminal, then stops.
 *
 * Deliberately does not derive a percentage. The server sends counts
 * ("14 of 19 boards") because a count is checkable and a percentage is a
 * fiction — the UI renders exactly what it is given.
 */

const INTERVAL_MS = 3500;
const TERMINAL = new Set(['READY', 'FAILED']);

export function useStatusPoll(lectureId: string | null) {
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!lectureId) return;
    let cancelled = false;
    const controller = new AbortController();

    async function tick() {
      try {
        const next = await api.getStatus(lectureId!, controller.signal);
        if (cancelled) return;
        setStatus(next);
        setError(null);
        // PARTIAL keeps polling: later stages are still adding to a lecture
        // students are already reading.
        const done = TERMINAL.has(next.processingStatus) || next.currentStage === null;
        if (!done) timer.current = setTimeout(tick, INTERVAL_MS);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'unknown');
        timer.current = setTimeout(tick, INTERVAL_MS * 2);
      }
    }

    tick();
    return () => {
      cancelled = true;
      controller.abort();
      if (timer.current) clearTimeout(timer.current);
    };
  }, [lectureId]);

  return { status, error };
}

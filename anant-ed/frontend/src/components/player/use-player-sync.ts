'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import type { Moment } from '@/types/api.generated';

/**
 * Keeps the video and the Moment list pointing at the same second, so a
 * citation's timestamp is something the student can actually jump to.
 */

export function usePlayerSync(moments: Moment[]) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [currentMs, setCurrentMs] = useState(0);

  const seek = useCallback((ms: number) => {
    const video = videoRef.current;
    if (!video) return;
    video.currentTime = ms / 1000;
    video.play().catch(() => {
      /* autoplay policy — the seek still lands */
    });
  }, []);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    const onTime = () => setCurrentMs(Math.floor(video.currentTime * 1000));
    video.addEventListener('timeupdate', onTime);
    return () => video.removeEventListener('timeupdate', onTime);
  }, []);

  const activeMomentId =
    moments.find((m) => currentMs >= m.startMs && currentMs < m.endMs)?.id ?? null;

  return { videoRef, currentMs, seek, activeMomentId };
}

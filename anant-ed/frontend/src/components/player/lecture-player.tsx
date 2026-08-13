'use client';

import { forwardRef } from 'react';

/**
 * The source video, played through a signed URL. Only rendered when the
 * lecture actually has one — transcript doors have no video and the tab is
 * hidden rather than shown empty.
 */

export const LecturePlayer = forwardRef<HTMLVideoElement, { src: string | null }>(
  function LecturePlayer({ src }, ref) {
    if (!src) return null;
    return (
      <div
        className="overflow-hidden rounded-card"
        style={{ background: 'var(--glass-soft)', border: '0.5px solid var(--line)' }}
      >
        <video ref={ref} src={src} controls playsInline className="block w-full" />
      </div>
    );
  },
);

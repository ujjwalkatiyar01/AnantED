'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api-client';

/**
 * Board images load through a short-lived signed URL, minted per request after
 * the server has authorised access. There is no permanent object URL to leak,
 * and an expired one simply fails to paint rather than exposing anything.
 */

export function BoardImage({
  lectureId,
  assetId,
  alt,
}: {
  lectureId: string;
  assetId: string;
  alt: string;
}) {
  const [url, setUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api
      .assetUrl(lectureId, assetId)
      .then((asset) => {
        if (!cancelled) setUrl(asset.url);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [lectureId, assetId]);

  if (failed) return null;

  return (
    <div
      className="overflow-hidden rounded-card"
      style={{ background: 'var(--glass-soft)', border: '0.5px solid var(--line)' }}
    >
      {url ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={url}
          alt={alt}
          onError={() => setFailed(true)}
          className="block w-full transition-transform duration-500 ease-soft hover:scale-[1.02]"
        />
      ) : (
        <div className="animate-shimmer h-40 w-full" style={{
          background:
            'linear-gradient(90deg, var(--primary-soft) 25%, var(--primary-hover) 50%, var(--primary-soft) 75%)',
          backgroundSize: '200% 100%',
        }} />
      )}
    </div>
  );
}

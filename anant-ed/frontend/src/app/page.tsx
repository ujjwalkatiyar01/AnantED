'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useSession } from '@/app/providers';
import { homeFor } from '@/lib/auth';

/** Route by role, decided from the server's user object. */
export default function IndexPage() {
  const router = useRouter();
  const { user, loading } = useSession();

  useEffect(() => {
    if (loading) return;
    router.replace(user ? homeFor(user) : '/login');
  }, [user, loading, router]);

  return null;
}

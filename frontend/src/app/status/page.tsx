'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import SystemStatus from '@/components/SystemStatus';

const API_BASE = '/api';

export default function StatusPage() {
  const router = useRouter();
  const [config, setConfig] = useState<any>(null);

  useEffect(() => {
    fetch(`${API_BASE}/config/status`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setConfig(d);
      })
      .catch(() => {});
  }, []);

  return <SystemStatus config={config} onBack={() => router.push('/')} />;
}

import { useState } from 'react';
import { fetchApiRef, useApi } from '@backstage/frontend-plugin-api';
import useAsyncRetry from 'react-use/esm/useAsyncRetry';
import useInterval from 'react-use/esm/useInterval';
import { platformIdentityApiRef } from '../identity';
import type { Overview } from '../types';

export type Decide = (
  id: string,
  decision: 'approve' | 'reject',
) => Promise<void>;

/**
 * What the platform API shows the signed-in person (their teams' approvals,
 * environments, services, activity and metrics), refreshed every few
 * seconds. The portal sends the person's Keycloak access token along, so the
 * platform API decides what they see and may approve.
 */
export function useOverview(refreshMs = 5000) {
  const { fetch } = useApi(fetchApiRef);
  const identity = useApi(platformIdentityApiRef);
  const [decideError, setDecideError] = useState<string>();

  const platformToken = async () => ({
    'X-Platform-Token': await identity.getAccessToken(),
  });

  const overview = useAsyncRetry(async (): Promise<Overview> => {
    const res = await fetch('plugin://platform/overview', {
      headers: await platformToken(),
    });
    if (!res.ok) {
      const body = await res.json().catch(() => undefined);
      throw new Error(
        body?.error?.message ??
          `The platform answered ${res.status} ${res.statusText}`,
      );
    }
    return res.json();
  }, [fetch, identity]);
  useInterval(overview.retry, refreshMs);

  const decide: Decide = async (id, decision) => {
    setDecideError(undefined);
    const res = await fetch(
      `plugin://platform/approvals/${encodeURIComponent(id)}`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(await platformToken()),
        },
        body: JSON.stringify({ decision }),
      },
    );
    if (!res.ok) {
      const body = await res.json().catch(() => undefined);
      setDecideError(body?.error?.message ?? res.statusText);
    }
    overview.retry();
  };

  return { overview, decide, decideError };
}

export const ago = (iso: string) => {
  const s = Math.max(
    0,
    Math.round((Date.now() - new Date(iso).getTime()) / 1000),
  );
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.round(s / 60)}m ago`;
  if (s < 86400) return `${Math.round(s / 3600)}h ago`;
  return `${Math.round(s / 86400)}d ago`;
};

export const until = (iso: string) => {
  const h = Math.round((new Date(iso).getTime() - Date.now()) / 3600000);
  return h <= 0 ? 'expiring' : `in ${h}h`;
};

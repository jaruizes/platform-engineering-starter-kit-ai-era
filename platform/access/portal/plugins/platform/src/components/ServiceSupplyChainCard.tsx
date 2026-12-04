import { InfoCard, Link, Progress, ResponseErrorPanel } from '@backstage/core-components';
import { fetchApiRef, useApi } from '@backstage/frontend-plugin-api';
import { useEntity } from '@backstage/plugin-catalog-react';
import { Box, Chip, Typography } from '@material-ui/core';
import useAsync from 'react-use/esm/useAsync';
import { platformIdentityApiRef } from '../identity';

type Finding = {
  id: string;
  package: string;
  installed: string;
  fixed?: string;
  severity: string;
  url?: string;
  blocking?: boolean;
};

type SupplyChain = {
  status: string;
  reason?: string;
  sourceCommit?: string;
  sbom?: { components?: number; url?: string; specVersion?: string };
  counts?: Record<string, number>;
  fixable?: number;
  findings?: Finding[];
};

const SEVERITIES = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'];

/**
 * What the service is made of and which known vulnerabilities it carries:
 * the SBOM (CycloneDX) and the scan of its main branch, as the pipeline's
 * supply chain gate published them. The platform API answers only to the
 * service's team.
 */
export const ServiceSupplyChainCard = () => {
  const { entity } = useEntity();
  const { fetch } = useApi(fetchApiRef);
  const identity = useApi(platformIdentityApiRef);
  const name = entity.metadata.name;
  const result = useAsync(async () => {
    const response = await fetch(
      `plugin://platform/supply-chain/${encodeURIComponent(name)}`,
      { headers: { 'X-Platform-Token': await identity.getAccessToken() } },
    );
    if (!response.ok) {
      const body = await response.json().catch(() => undefined);
      throw new Error(body?.error?.message ?? `The platform answered ${response.status}`);
    }
    return (await response.json()) as SupplyChain;
  }, [fetch, identity, name]);

  if (result.loading) return <Progress />;
  if (result.error) return <ResponseErrorPanel error={result.error} />;
  const chain = result.value;
  if (!chain || chain.status === 'unknown') {
    return (
      <InfoCard title="Supply chain">
        <Typography color="textSecondary">
          {chain?.reason ?? 'No SBOM yet: the pipeline publishes it on every push to main.'}
        </Typography>
      </InfoCard>
    );
  }
  const passed = chain.status === 'passed';
  const serious = (chain.findings ?? []).filter(f => ['CRITICAL', 'HIGH'].includes(f.severity));
  return (
    <InfoCard title="Supply chain">
      <Box mb={1}>
        <Chip size="small" color={passed ? 'primary' : 'secondary'} label={passed ? 'Passing' : 'Blocked'} />{' '}
        {SEVERITIES.map(s => (
          <Chip key={s} size="small" variant="outlined" label={`${chain.counts?.[s] ?? 0} ${s.toLowerCase()}`} />
        ))}
      </Box>
      <Typography variant="body2" color="textSecondary">
        SBOM CycloneDX {chain.sbom?.specVersion ?? ''} · {chain.sbom?.components ?? '?'} components ·{' '}
        {chain.fixable ?? 0} with a fix · commit {chain.sourceCommit?.slice(0, 12) ?? '-'}
        {chain.sbom?.url ? (
          <>
            {' · '}
            <Link to={chain.sbom.url}>Download SBOM</Link>
          </>
        ) : null}
      </Typography>
      {serious.slice(0, 10).map(f => (
        <Typography
          key={`${f.id}-${f.package}`}
          variant="body2"
          color={f.blocking ? 'error' : 'textPrimary'}
        >
          {f.severity} {f.url ? <Link to={f.url}>{f.id}</Link> : f.id} · {f.package} {f.installed} →{' '}
          {f.fixed || 'no fix yet'}
        </Typography>
      ))}
      {serious.length > 10 ? (
        <Typography variant="body2" color="textSecondary">
          And {serious.length - 10} more critical or high.
        </Typography>
      ) : null}
    </InfoCard>
  );
};

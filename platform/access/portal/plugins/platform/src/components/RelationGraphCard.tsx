import { InfoCard, Link, Progress, ResponseErrorPanel } from '@backstage/core-components';
import { fetchApiRef, useApi } from '@backstage/frontend-plugin-api';
import { useEntity } from '@backstage/plugin-catalog-react';
import { Box, Chip, Typography } from '@material-ui/core';
import useAsync from 'react-use/esm/useAsync';
import { platformIdentityApiRef } from '../identity';

type Piece = {
  name: string;
  title?: string;
  kind?: string;
  owner?: string;
  severity?: 'down' | 'degraded' | 'buffered';
  ifItFails?: 'down' | 'degraded' | 'buffered';
  path: string[];
  why?: string;
};

type Impact = {
  features: Piece[];
  unaffectedFeatures: string[];
  components: Piece[];
  teams: { team: string; affected: string[] }[];
};

type Needs = { needs: Piece[] };

const LABEL: Record<string, string> = {
  down: 'Down',
  degraded: 'Degraded',
  buffered: 'Keeps working',
};

const color = (level?: string) => (level === 'down' ? 'secondary' : 'default');

const SeverityChip = ({ level }: { level?: string }) => (
  <Chip
    size="small"
    color={color(level)}
    variant={level === 'down' ? 'default' : 'outlined'}
    label={LABEL[level ?? ''] ?? level}
  />
);

const label = (piece: Piece) => piece.title || piece.name;

/**
 * The platform's relation graph on the entity page. For a service, a website
 * or a resource: what breaks if it fails (business features first, then
 * every affected piece with the chain that explains it, and who owns it).
 * For a business feature: what it needs. The same answer as `platformctl
 * impact` and the MCP tool what_breaks_if, from the platform API.
 */
export const RelationGraphCard = () => {
  const { entity } = useEntity();
  const { fetch } = useApi(fetchApiRef);
  const identity = useApi(platformIdentityApiRef);
  const name = entity.metadata.name;
  const isFeature = entity.kind === 'Component' && entity.spec?.type === 'feature';
  const question = isFeature ? 'needs' : 'impact';
  const result = useAsync(async () => {
    const response = await fetch(
      `plugin://platform/relation-graph/${question}/${encodeURIComponent(name)}`,
      { headers: { 'X-Platform-Token': await identity.getAccessToken() } },
    );
    if (!response.ok) {
      const body = await response.json().catch(() => undefined);
      throw new Error(body?.error?.message ?? `The platform answered ${response.status}`);
    }
    return response.json();
  }, [fetch, identity, name, question]);

  if (result.loading) return <Progress />;
  if (result.error) return <ResponseErrorPanel error={result.error} />;

  if (isFeature) {
    const needs = (result.value as Needs).needs;
    return (
      <InfoCard title="What this feature needs" subheader="From the platform's relation graph">
        {needs.map(piece => (
          <Box key={piece.name} display="flex" alignItems="center" mb={0.5}>
            <SeverityChip level={piece.ifItFails} />
            <Box ml={1}>
              <Typography variant="body2">
                <Link to={`/catalog/default/${piece.kind === 'Resource' ? 'resource' : 'component'}/${piece.name}`}>
                  {piece.name}
                </Link>{' '}
                · {piece.owner}
              </Typography>
            </Box>
          </Box>
        ))}
        <Typography variant="caption" color="textSecondary">
          The chip says what happens to the feature if that piece fails.
        </Typography>
      </InfoCard>
    );
  }

  const impact = result.value as Impact;
  return (
    <InfoCard title="What breaks if this fails" subheader="From the platform's relation graph">
      <Typography variant="subtitle2">Business features</Typography>
      {impact.features.length === 0 ? (
        <Typography variant="body2" color="textSecondary">
          No business feature goes down.
        </Typography>
      ) : (
        impact.features.map(feature => (
          <Box key={feature.name} display="flex" alignItems="center" mb={0.5}>
            <SeverityChip level={feature.severity} />
            <Box ml={1}>
              <Typography variant="body2">
                <strong>{label(feature)}</strong> · {feature.why}
              </Typography>
            </Box>
          </Box>
        ))
      )}
      {impact.unaffectedFeatures.length > 0 ? (
        <Typography variant="body2" color="textSecondary">
          Keep working: {impact.unaffectedFeatures.join(', ')}
        </Typography>
      ) : null}
      <Box mt={2}>
        <Typography variant="subtitle2">Affected pieces</Typography>
        {impact.components.length === 0 ? (
          <Typography variant="body2" color="textSecondary">
            Nothing depends on it.
          </Typography>
        ) : (
          impact.components.slice(0, 12).map(piece => (
            <Box key={piece.name} display="flex" alignItems="center" mb={0.5}>
              <SeverityChip level={piece.severity} />
              <Box ml={1}>
                <Typography variant="body2">
                  {piece.name} · {piece.owner}{' '}
                  <Typography component="span" variant="caption" color="textSecondary">
                    {piece.path.join(' → ')}
                  </Typography>
                </Typography>
              </Box>
            </Box>
          ))
        )}
      </Box>
      {impact.teams.length > 0 ? (
        <Box mt={2}>
          <Typography variant="subtitle2">Who to call</Typography>
          <Typography variant="body2">
            {impact.teams.map(t => `${t.team} (${t.affected.join(', ')})`).join(' · ')}
          </Typography>
        </Box>
      ) : null}
    </InfoCard>
  );
};

import {
  createFrontendPlugin,
  PageBlueprint,
} from '@backstage/frontend-plugin-api';
import { EntityCardBlueprint } from '@backstage/plugin-catalog-react/alpha';
import SmartToyIcon from '@material-ui/icons/Memory';
import { platformIdentityApi, platformIdentityDecorator } from './identity';
import { rootRouteRef } from './routes';

/** AI-era platform view: agent approvals, metrics and activity. */
export const aiPlatformPage = PageBlueprint.make({
  params: {
    path: '/ai-platform',
    title: 'AI Platform',
    icon: <SmartToyIcon />,
    routeRef: rootRouteRef,
    loader: () => import('./components/AiPlatformPage').then(m => <m.AiPlatformPage />),
  },
});

/** Shows who requested an environment or service, and who approved it. */
export const platformRequestCard = EntityCardBlueprint.make({
  name: 'request',
  params: {
    filter: { 'metadata.annotations.platform.starterkit.dev/requester-type': { $exists: true } },
    loader: () =>
      import('./components/PlatformRequestCard').then(m => <m.PlatformRequestCard />),
  },
});

export const serviceQualityCard = EntityCardBlueprint.make({
  name: 'service-quality',
  params: {
    filter: { kind: 'Component', 'spec.type': 'service' },
    loader: () => import('./components/ServiceQualityCard').then(m => <m.ServiceQualityCard />),
  },
});

/** SBOM and known vulnerabilities of the service, from its pipeline's supply chain gate. */
export const serviceSupplyChainCard = EntityCardBlueprint.make({
  name: 'service-supply-chain',
  params: {
    filter: { kind: 'Component', 'spec.type': 'service' },
    loader: () =>
      import('./components/ServiceSupplyChainCard').then(m => <m.ServiceSupplyChainCard />),
  },
});

/**
 * What breaks if this fails (services, websites and resources) or what a business
 * feature needs: the platform's relation graph, the same answer as `platformctl
 * impact`, the platform assistant and the MCP tool what_breaks_if.
 */
export const relationGraphCard = EntityCardBlueprint.make({
  name: 'relation-graph',
  params: {
    filter: {
      $any: [
        { kind: 'Component', 'spec.type': { $in: ['service', 'website', 'feature'] } },
        { kind: 'Resource', 'spec.type': { $in: ['database', 'message-broker'] } },
      ],
    },
    loader: () => import('./components/RelationGraphCard').then(m => <m.RelationGraphCard />),
  },
});

export const platformPlugin = createFrontendPlugin({
  pluginId: 'platform',
  extensions: [
    platformIdentityApi,
    platformIdentityDecorator,
    aiPlatformPage,
    platformRequestCard,
    serviceQualityCard,
    serviceSupplyChainCard,
    relationGraphCard,
  ],
  routes: {
    root: rootRouteRef,
  },
});

import { isCrossCutting, splitDocs } from './DocsHome';

const entity = (kind: string, name: string, type?: string, tags?: string[], docs = true): any => ({
  apiVersion: 'backstage.io/v1alpha1',
  kind,
  metadata: {
    name,
    tags,
    annotations: docs ? { 'backstage.io/techdocs-ref': 'dir:.' } : {},
  },
  spec: type ? { type } : {},
});

describe('Docs home', () => {
  const standards = entity('Component', 'engineering-standards', 'documentation');
  const capability = entity('Resource', 'postgres-database', 'platform-capability');
  const guide = entity('Component', 'onboarding', 'website', ['cross-cutting']);
  const notifications = entity('Component', 'notifications-service', 'service');
  const undocumented = entity('Component', 'legacy-orders-service', 'service', [], false);

  it('puts standards, capabilities and tagged guides under platform, services apart', () => {
    const { platform, services } = splitDocs([notifications, standards, undocumented, capability, guide]);
    expect(platform.map(e => e.metadata.name)).toEqual(['engineering-standards', 'onboarding', 'postgres-database']);
    expect(services.map(e => e.metadata.name)).toEqual(['notifications-service']);
  });

  it('follows the rule of the branding', () => {
    expect(isCrossCutting(capability, { kinds: [], types: ['documentation'] })).toBe(false);
    expect(isCrossCutting(notifications, { tags: [], types: ['SERVICE'] })).toBe(true);
  });
});

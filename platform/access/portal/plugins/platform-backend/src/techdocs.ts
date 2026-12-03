import { createBackendModule } from '@backstage/backend-plugin-api';
import type { Entity } from '@backstage/catalog-model';
import { techdocsBuildsExtensionPoint } from '@backstage/plugin-techdocs-node';

const MANAGED_BY = 'backstage.io/managed-by-location';

/**
 * Which documentation the portal builds itself: that of repositories in the
 * Git server (catalog entities read from a URL). The engineering standards
 * and the capabilities come from files of the image, where their sites are
 * already built (see the Dockerfile), so they are only served.
 */
export function buildsDocsOf(entity: Entity): boolean {
  if (!entity.metadata.annotations?.['backstage.io/techdocs-ref']) {
    return false;
  }
  return (entity.metadata.annotations?.[MANAGED_BY] ?? '').startsWith('url:');
}

export const techdocsModulePlatform = createBackendModule({
  pluginId: 'techdocs',
  moduleId: 'platform-repositories',
  register(env) {
    env.registerInit({
      deps: { builds: techdocsBuildsExtensionPoint },
      async init({ builds }) {
        builds.setBuildStrategy({
          shouldBuild: async ({ entity }) => buildsDocsOf(entity),
        });
      },
    });
  },
});

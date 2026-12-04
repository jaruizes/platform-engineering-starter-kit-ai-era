import { configApiRef, createFrontendModule, useApi } from '@backstage/frontend-plugin-api';
import { HomePageLayoutBlueprint } from '@backstage/plugin-home-react/alpha';
import { usePortalTitle } from '../../branding';

// Every text of the home page and its quick actions come from
// app.branding.home (see branding/branding.yaml); what is not there takes
// the defaults of PlatformHome.

/**
 * The home page is the platform's own: who you are, what the platform is
 * doing for your teams (people and agents), what waits for your decision and
 * where to start. It replaces the customizable widget grid, so every person
 * sees the same page in a demo.
 */
const platformHomeLayout = HomePageLayoutBlueprint.make({
  params: {
    loader: async () => {
      const { PlatformHome } = await import(
        '@internal/backstage-plugin-platform'
      );
      return function PlatformHomeLayout() {
        const config = useApi(configApiRef);
        const portal = usePortalTitle();
        const texts = (config.getOptionalConfig('app.branding.home')?.get() ?? {}) as Record<string, any>;
        return <PlatformHome texts={{ title: portal, ...texts }} />;
      };
    },
  },
});

export const homeModule = createFrontendModule({
  pluginId: 'home',
  extensions: [platformHomeLayout],
});

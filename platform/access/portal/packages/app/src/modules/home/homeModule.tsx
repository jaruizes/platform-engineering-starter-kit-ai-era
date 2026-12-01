import { createFrontendModule } from '@backstage/frontend-plugin-api';
import { HomePageLayoutBlueprint } from '@backstage/plugin-home-react/alpha';
import { useBrandingText, usePortalTitle } from '../../branding';

// The title and subtitle of the home page come from app.branding.home (see
// branding/branding.yaml); these are used when it has none.
const defaultSubtitle =
  'The same Golden Paths for developers and AI agents, inside the same guardrails.';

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
        const title = useBrandingText('home.title', usePortalTitle());
        const subtitle = useBrandingText('home.subtitle', defaultSubtitle);
        return <PlatformHome title={title} subtitle={subtitle} />;
      };
    },
  },
});

export const homeModule = createFrontendModule({
  pluginId: 'home',
  extensions: [platformHomeLayout],
});

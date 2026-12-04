import { configApiRef, PageBlueprint, useApi } from '@backstage/frontend-plugin-api';
import techdocsPlugin from '@backstage/plugin-techdocs/alpha';
import DocsIcon from '@material-ui/icons/LibraryBooks';

// The Docs page in two parts: platform and standards (what applies to every
// team) and the documentation of each service. What counts as cross-cutting
// and the texts: app.branding.docs (branding/branding.yaml). The menu title
// is the page's config title in app-config.yaml (page:techdocs).
const docsHomePage = PageBlueprint.make({
  params: {
    path: '/docs',
    routeRef: techdocsPlugin.routes.root,
    title: 'Docs',
    icon: <DocsIcon />,
    loader: async () => {
      const [{ DocsHome }, { DocsTable }] = await Promise.all([
        import('@internal/backstage-plugin-platform'),
        import('@backstage/plugin-techdocs'),
      ]);
      const PlatformDocsHome = () => {
        const config = useApi(configApiRef);
        const texts = (config.getOptionalConfig('app.branding.docs')?.get() ?? {}) as Record<string, any>;
        return <DocsHome texts={texts} Table={DocsTable} />;
      };
      return <PlatformDocsHome />;
    },
  },
});

export const docsPlugin = techdocsPlugin.withOverrides({
  extensions: [docsHomePage],
});

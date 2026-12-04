import { coreExtensionData, FrontendPlugin } from '@backstage/frontend-plugin-api';
import scaffolderPlugin from '@backstage/plugin-scaffolder/alpha';
import { SelfServiceHeader } from '@internal/backstage-plugin-platform';
import { useLocation } from 'react-router-dom';
import { ReactNode } from 'react';
import { makeStyles } from '@material-ui/core';
import { useBrandingText } from '../../branding';

// The scaffolder is the portal's Self Service: everything a person can
// request from the platform. Its menu title is set in app-config.yaml
// (page:scaffolder); here its list of templates gets a header with what the
// person can request with their teams and roles. Texts: app.branding.selfService.

// Cards tagged coming-soon (the platform does not offer them yet) stand out:
// a dashed border in the brand color and the tag as a filled badge. The tag
// chip is the only mark the card has (data-testid of the scaffolder).
const COMING_SOON = '[data-testid="template-card-tag-chip-coming-soon"]';
const useStyles = makeStyles(theme => ({
  list: {
    [`& .MuiCard-root:has(${COMING_SOON})`]: {
      border: `2px dashed ${theme.palette.primary.main}`,
      background:
        theme.palette.type === 'dark' ? 'rgba(255,255,255,0.04)' : `${theme.palette.primary.main}0D`,
    },
    [`& ${COMING_SOON}`]: {
      backgroundColor: theme.palette.primary.main,
      color: theme.palette.primary.contrastText,
      fontWeight: 600,
      textTransform: 'uppercase',
      letterSpacing: 0.5,
    },
  },
}));

const WithHeader = ({ children }: { children: ReactNode }) => {
  const { pathname } = useLocation();
  const classes = useStyles();
  const title = useBrandingText('selfService.title', 'Self Service');
  const subtitle = useBrandingText(
    'selfService.subtitle',
    'Everything you can request from the platform with your teams and role. Requests above your guardrails go to an approver.',
  );
  // Only on the list: the form of a template keeps its own header.
  if (!/\/templates\/?$/.test(pathname)) {
    return <>{children}</>;
  }
  return (
    <SelfServiceHeader title={title} subtitle={subtitle}>
      <div className={classes.list}>{children}</div>
    </SelfServiceHeader>
  );
};

export const selfServicePlugin: FrontendPlugin = scaffolderPlugin.withOverrides({
  extensions: [
    scaffolderPlugin.getExtension('sub-page:scaffolder/templates').override({
      *factory(originalFactory) {
        const output = originalFactory();
        yield coreExtensionData.routePath(output.get(coreExtensionData.routePath));
        yield coreExtensionData.title(output.get(coreExtensionData.title));
        yield coreExtensionData.reactElement(<WithHeader>{output.get(coreExtensionData.reactElement)}</WithHeader>);
        const routeRef = output.get(coreExtensionData.routeRef);
        if (routeRef) {
          yield coreExtensionData.routeRef(routeRef);
        }
        const icon = output.get(coreExtensionData.icon);
        if (icon) {
          yield coreExtensionData.icon(icon);
        }
      },
    }),
  ],
});

import { useEffect, useState } from 'react';
import { Progress, UserIdentity } from '@backstage/core-components';
import { SignInPageProps } from '@backstage/core-plugin-api';
import { createFrontendModule, useApi } from '@backstage/frontend-plugin-api';
import { SignInPageBlueprint } from '@backstage/plugin-app-react';
import { platformIdentityApiRef } from '@internal/backstage-plugin-platform';
import { Button, Typography, makeStyles } from '@material-ui/core';
import {
  useBrandingImage,
  useBrandingText,
  usePortalTitle,
} from '../../branding';

// People sign in with the platform identity provider (Keycloak, realm
// "platform"), which can broker your corporate one (Entra ID, Okta...). The
// same session gives the portal the person's token for the platform API.
//
// The page is the organization's: an illustration on the left and, on the
// right, the logo, a greeting and one button. Its texts and images come from
// app.branding.signIn (see branding/branding.yaml).

const useStyles = makeStyles(theme => ({
  // A light background cut by a big white circle, as in the corporate
  // sign-in pages; the illustration and the form sit together in the
  // middle, on both sides of the circle's edge, whatever the screen width.
  page: {
    position: 'relative',
    overflow: 'hidden',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: '100vh',
    backgroundColor: '#F4F4F5',
    color:
      theme.palette.type === 'dark'
        ? theme.palette.background.default
        : theme.palette.text.primary,
    '&::before': {
      content: '""',
      position: 'absolute',
      top: '-30%',
      bottom: '-30%',
      left: 'calc(50% - 60px)',
      width: '160%',
      borderRadius: '50%',
      backgroundColor: '#FFFFFF',
    },
    [theme.breakpoints.down('sm')]: {
      backgroundColor: '#FFFFFF',
      '&::before': { display: 'none' },
    },
  },
  content: {
    position: 'relative',
    zIndex: 1,
    display: 'flex',
    alignItems: 'center',
    gap: theme.spacing(10),
    width: '100%',
    maxWidth: 1200,
    padding: theme.spacing(6, 4),
  },
  art: {
    flex: '1 1 0',
    display: 'flex',
    justifyContent: 'center',
    [theme.breakpoints.down('sm')]: { display: 'none' },
  },
  illustration: {
    width: '100%',
    maxWidth: 560,
    height: 'auto',
  },
  form: {
    flex: '0 0 460px',
    display: 'flex',
    flexDirection: 'column',
    [theme.breakpoints.down('sm')]: { flex: '1 1 auto' },
  },
  logo: {
    height: 40,
    width: 'auto',
    maxWidth: 240,
    alignSelf: 'flex-start',
    marginBottom: theme.spacing(10),
  },
  name: {
    fontWeight: 500,
    marginBottom: theme.spacing(10),
  },
  title: {
    fontSize: 44,
    fontWeight: 500,
    lineHeight: 1.15,
    marginBottom: theme.spacing(2),
  },
  message: {
    fontSize: 16,
    color: '#5D6270',
    maxWidth: 420,
    marginBottom: theme.spacing(5),
  },
  button: {
    alignSelf: 'flex-start',
    padding: theme.spacing(1.25, 4),
    fontSize: 16,
  },
  error: {
    marginTop: theme.spacing(2),
    color: theme.palette.error.main,
  },
  footnote: {
    marginTop: theme.spacing(6),
    fontSize: 13,
    color: '#8A8F9A',
  },
}));

export const BrandedSignInPage = ({ onSignInSuccess }: SignInPageProps) => {
  const classes = useStyles();
  const authApi = useApi(platformIdentityApiRef);
  const portal = usePortalTitle();
  const logo = useBrandingImage('logo');
  const illustration = useBrandingImage('signIn.illustration');
  const title = useBrandingText('signIn.title', 'Welcome back!');
  const message = useBrandingText(
    'signIn.message',
    `Sign in to ${portal} with your platform account.`,
  );
  const button = useBrandingText('signIn.button', 'Sign in');
  const footnote = useBrandingText('signIn.footnote', '');
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState<string>();

  const complete = async (instantPopup: boolean, optional: boolean) => {
    const identity = await authApi.getBackstageIdentity({
      instantPopup,
      optional,
    });
    if (!identity) {
      return false;
    }
    const profile = await authApi.getProfile();
    onSignInSuccess(
      UserIdentity.create({ identity: identity.identity, authApi, profile }),
    );
    return true;
  };

  // Someone who already has a session goes straight in.
  useEffect(() => {
    complete(false, true)
      .catch(() => false)
      .finally(() => setChecking(false));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const signIn = () => {
    setError(undefined);
    complete(true, false).catch(e => setError(e?.message ?? String(e)));
  };

  if (checking) {
    return <Progress />;
  }

  return (
    <main className={classes.page}>
      <div className={classes.content}>
        <div className={classes.art}>
          {illustration && (
            <img className={classes.illustration} src={illustration} alt="" />
          )}
        </div>
        <div className={classes.form}>
          {logo ? (
            <img className={classes.logo} src={logo} alt={portal} />
          ) : (
            <Typography variant="h5" className={classes.name}>
              {portal}
            </Typography>
          )}
          <Typography component="h1" className={classes.title}>
            {title}
          </Typography>
          <Typography className={classes.message}>{message}</Typography>
          <Button
            variant="contained"
            color="primary"
            disableElevation
            className={classes.button}
            onClick={signIn}
          >
            {button}
          </Button>
          {error && <Typography className={classes.error}>{error}</Typography>}
          {footnote && (
            <Typography className={classes.footnote}>{footnote}</Typography>
          )}
        </div>
      </div>
    </main>
  );
};

export const signInModule = createFrontendModule({
  pluginId: 'app',
  extensions: [
    SignInPageBlueprint.make({
      params: {
        loader: async () => BrandedSignInPage,
      },
    }),
  ],
});

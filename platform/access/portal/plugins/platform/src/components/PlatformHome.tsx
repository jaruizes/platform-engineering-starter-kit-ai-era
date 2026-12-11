import { ReactElement, ReactNode, useState } from 'react';
import { CopyTextButton, Link, Progress } from '@backstage/core-components';
import { configApiRef, useApi } from '@backstage/frontend-plugin-api';
import {
  Avatar,
  Box,
  Chip,
  Grid,
  LinearProgress,
  Paper,
  Tab,
  Tabs,
  Typography,
  makeStyles,
  type Theme,
} from '@material-ui/core';
import AgentIcon from '@material-ui/icons/Memory';
import CheckCircleIcon from '@material-ui/icons/CheckCircle';
import CloudIcon from '@material-ui/icons/Cloud';
import CodeIcon from '@material-ui/icons/Code';
import EuroIcon from '@material-ui/icons/Euro';
import ExtensionIcon from '@material-ui/icons/Extension';
import GavelIcon from '@material-ui/icons/Gavel';
import PersonIcon from '@material-ui/icons/Person';
import AddCircleOutlineIcon from '@material-ui/icons/AddCircleOutline';
import PolicyIcon from '@material-ui/icons/Policy';
import StorageIcon from '@material-ui/icons/Storage';
import WebIcon from '@material-ui/icons/Web';
import useAsync from 'react-use/esm/useAsync';
import { platformIdentityApiRef } from '../identity';
import type { Activity, Environment, Overview } from '../types';
import { PendingApproval } from './AiPlatformPage';
import { ago, until, useOverview } from './useOverview';

const heroBase = (theme: Theme) =>
  theme.palette.type === 'dark'
    ? theme.palette.background.paper
    : theme.palette.text.primary;

const useStyles = makeStyles(theme => ({
  hero: {
    padding: theme.spacing(4, 4, 3),
    borderRadius: 12,
    color: '#fff',
    // The dark color of the brand (the text color of a light theme), going
    // to the primary one.
    background: `linear-gradient(120deg, ${heroBase(theme)} 0%, ${heroBase(theme)} 45%, ${theme.palette.primary.dark} 130%)`,
    position: 'relative',
    overflow: 'hidden',
  },
  heroGlow: {
    position: 'absolute',
    right: -80,
    top: -80,
    width: 320,
    height: 320,
    borderRadius: '50%',
    background: `radial-gradient(circle, ${theme.palette.primary.main}66 0%, transparent 70%)`,
  },
  heroChip: {
    color: '#fff',
    borderColor: 'rgba(255,255,255,0.5)',
    marginRight: theme.spacing(1),
    marginTop: theme.spacing(1),
  },
  status: {
    display: 'flex',
    alignItems: 'center',
    gap: theme.spacing(1),
    color: 'rgba(255,255,255,0.85)',
  },
  tile: {
    padding: theme.spacing(2),
    borderRadius: 12,
    height: '100%',
    display: 'flex',
    alignItems: 'center',
    gap: theme.spacing(2),
  },
  tileIcon: {
    width: 44,
    height: 44,
    color: theme.palette.primary.main,
    backgroundColor: theme.palette.action.hover,
  },
  action: {
    padding: theme.spacing(2),
    borderRadius: 12,
    height: '100%',
    transition: 'transform 120ms ease, box-shadow 120ms ease',
    '&:hover': {
      transform: 'translateY(-2px)',
      boxShadow: theme.shadows[6],
    },
  },
  actionIcon: {
    color: theme.palette.primary.main,
    fontSize: 32,
    marginBottom: theme.spacing(1),
  },
  card: {
    padding: theme.spacing(2.5),
    borderRadius: 12,
    height: '100%',
  },
  feedItem: {
    display: 'flex',
    gap: theme.spacing(1.5),
    padding: theme.spacing(1, 0),
    borderBottom: `1px solid ${theme.palette.divider}`,
    '&:last-child': { borderBottom: 'none' },
  },
  agentAvatar: {
    width: 32,
    height: 32,
    backgroundColor: theme.palette.secondary.main,
  },
  humanAvatar: {
    width: 32,
    height: 32,
    backgroundColor: theme.palette.grey[500],
  },
  code: {
    fontFamily: 'monospace',
    fontSize: 12,
    whiteSpace: 'pre-wrap',
    overflowWrap: 'anywhere',
    backgroundColor: theme.palette.background.default,
    border: `1px solid ${theme.palette.divider}`,
    borderRadius: 8,
    padding: theme.spacing(1.5),
    margin: 0,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: '50%',
    display: 'inline-block',
    marginRight: theme.spacing(1),
  },
}));

const Section = ({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: ReactNode;
  children: ReactNode;
}) => {
  const classes = useStyles();
  return (
    <Paper className={classes.card} variant="outlined">
      <Typography variant="h6">{title}</Typography>
      {subtitle && (
        <Typography variant="body2" color="textSecondary" gutterBottom>
          {subtitle}
        </Typography>
      )}
      <Box mt={1}>{children}</Box>
    </Paper>
  );
};

const greeting = () => {
  const h = new Date().getHours();
  if (h < 12) return 'Good morning';
  if (h < 20) return 'Good afternoon';
  return 'Good evening';
};

/** What the person has right now: their teams' environments and decisions. */
const summary = (overview: Overview) => {
  const mine = overview.environments.filter(e =>
    overview.identity.teams.includes(e.team),
  );
  const cost = mine.reduce((sum, e) => sum + e.estimated_daily_cost_eur, 0);
  const waiting = overview.approvals.filter(
    a => a.status === 'pending' && a.can_decide,
  ).length;
  const envs =
    mine.length === 0
      ? 'Your teams have no environments running'
      : `Your teams have ${mine.length} active environment${mine.length === 1 ? '' : 's'} (€${cost.toFixed(2)} per day)`;
  return waiting === 0
    ? `${envs}.`
    : `${envs} and ${waiting} request${waiting === 1 ? '' : 's'} waiting for your decision.`;
};

const Hero = ({
  texts,
  overview,
  failed,
}: {
  texts: HomeTexts;
  overview?: Overview;
  failed: boolean;
}) => {
  const classes = useStyles();
  const identity = useApi(platformIdentityApiRef);
  const profile = useAsync(
    () => identity.getProfile({ optional: true }),
    [identity],
  );
  const me = overview?.identity;
  const name = profile.value?.displayName ?? me?.person;
  return (
    <Box className={classes.hero}>
      <Box className={classes.heroGlow} />
      <Box position="relative">
        <Typography variant="overline" style={{ opacity: 0.8 }}>
          {texts.title}
        </Typography>
        <Typography variant="h3" style={{ fontWeight: 700 }}>
          {name ? `${greeting()}, ${name.split(' ')[0]}` : greeting()}
        </Typography>
        <Typography
          variant="subtitle1"
          style={{ opacity: 0.85, maxWidth: 720 }}
        >
          {texts.subtitle ?? (overview ? summary(overview) : '\u00a0')}
        </Typography>
        <Box mt={1}>
          {me?.teams.map(t => (
            <Chip
              key={t}
              label={`team ${t}`}
              variant="outlined"
              size="small"
              className={classes.heroChip}
            />
          ))}
          {me?.roles.includes('approver') && (
            <Chip
              label="approver"
              variant="outlined"
              size="small"
              className={classes.heroChip}
            />
          )}
        </Box>
        <Box mt={2} display="flex" flexWrap="wrap" style={{ gap: 24 }}>
          <span className={classes.status}>
            <CheckCircleIcon
              fontSize="small"
              style={{
                color: overview ? '#4caf50' : failed ? '#ffb020' : '#9e9e9e',
              }}
            />
            {overview
              ? texts.status
              : failed
              ? 'The platform is not answering'
              : 'Connecting…'}
          </span>
        </Box>
      </Box>
    </Box>
  );
};

const Kpi = ({
  icon,
  value,
  label,
}: {
  icon: ReactElement;
  value: ReactNode;
  label: string;
}) => {
  const classes = useStyles();
  return (
    <Paper className={classes.tile} variant="outlined">
      <Avatar className={classes.tileIcon}>{icon}</Avatar>
      <Box>
        <Typography variant="h4" style={{ fontWeight: 700, lineHeight: 1.1 }}>
          {value}
        </Typography>
        <Typography variant="body2" color="textSecondary">
          {label}
        </Typography>
      </Box>
    </Paper>
  );
};

/** A shortcut of the home page to a Self Service template. */
export type HomeAction = {
  /** One of the icons of actionIcons, for example cloud or database. */
  icon?: string;
  title: string;
  text: string;
  /** Name of the template, in the default namespace. */
  template: string;
};

const actionIcons: Record<string, ReactElement> = {
  cloud: <CloudIcon />,
  code: <CodeIcon />,
  web: <WebIcon />,
  extension: <ExtensionIcon />,
  database: <StorageIcon />,
  gavel: <GavelIcon />,
  policy: <PolicyIcon />,
};

type SectionTexts = { title: string; subtitle: string };

/**
 * Every text of the home page. The portal passes the ones of
 * app.branding.home (branding/branding.yaml); the rest are these defaults.
 */
export type HomeTexts = {
  /** Small text above the greeting: the name of the portal. */
  title: string;
  /** Line under the greeting. Without it, a summary of the person's teams. */
  subtitle?: string;
  /** Status line when the platform answers. */
  status: string;
  sections: {
    quickActions: SectionTexts;
    decisions: SectionTexts & { empty: string };
    activity: SectionTexts & { empty: string };
    connectAgent: SectionTexts;
    environments: SectionTexts & { empty: string };
    costs: SectionTexts;
  };
  quickActions: HomeAction[];
};

export const defaultHomeTexts: HomeTexts = {
  title: 'Developer Platform',
  status: 'All systems operational',
  sections: {
    quickActions: { title: 'Quick actions', subtitle: 'What your teams request most.' },
    decisions: {
      title: 'Waiting for your decision',
      subtitle: 'Requests of your teams that need an approver.',
      empty: 'Nothing waiting for your decision.',
    },
    activity: {
      title: 'Live activity',
      subtitle: 'Latest requests to the platform, by people and agents.',
      empty: 'No activity yet.',
    },
    connectAgent: {
      title: 'Connect your agent',
      subtitle: 'Use the platform from Claude Code, Gemini CLI or Codex with your own account.',
    },
    environments: {
      title: 'Your environments',
      subtitle: 'With their budget and expiry date.',
      empty: 'No environments running.',
    },
    costs: { title: 'Cost per team', subtitle: 'Estimated, EUR per day.' },
  },
  quickActions: [
    { icon: 'cloud', title: 'Ephemeral environment', text: 'Sized, with a budget and an expiry date, ready in seconds.', template: 'ephemeral-environment' },
    { icon: 'code', title: 'Spring service', text: 'A backend that follows the engineering standards from the first commit.', template: 'spring-service' },
    { icon: 'web', title: 'Angular app', text: 'A frontend that calls a Spring backend, deployed to an environment.', template: 'angular-app' },
    { icon: 'extension', title: 'API as MCP', text: 'Make a business API usable from any AI assistant.', template: 'api-mcp-adapter' },
    { icon: 'database', title: 'PostgreSQL database', text: 'A database in one of your environments, with its cost per day.', template: 'request-postgres-database' },
    { icon: 'gavel', title: 'New capability', text: 'Platform team: describe it, an agent builds it, a person validates it.', template: 'new-platform-capability' },
  ],
};

/** The texts of the branding over the defaults, section by section. */
export const mergeHomeTexts = (texts: DeepPartial<HomeTexts> = {}): HomeTexts => {
  const sections = { ...defaultHomeTexts.sections } as any;
  for (const [key, value] of Object.entries(texts.sections ?? {})) {
    sections[key] = { ...sections[key], ...value };
  }
  return {
    ...defaultHomeTexts,
    ...(texts as Partial<HomeTexts>),
    sections,
    quickActions: (texts.quickActions as HomeAction[] | undefined)?.length
      ? (texts.quickActions as HomeAction[])
      : defaultHomeTexts.quickActions,
  };
};

type DeepPartial<T> = { [K in keyof T]?: T[K] extends object ? DeepPartial<T[K]> : T[K] };

const QuickActions = ({ actions }: { actions: HomeAction[] }) => {
  const classes = useStyles();
  return (
    <Grid container spacing={2}>
      {actions.map(a => (
        <Grid item xs={12} sm={6} md={4} lg={2} key={a.template}>
          <Link
            to={`/create/templates/default/${a.template}`}
            underline="none"
            style={{ display: 'block', height: '100%' }}
          >
            <Paper variant="outlined" className={classes.action}>
              <Box className={classes.actionIcon}>
                {actionIcons[a.icon ?? ''] ?? <AddCircleOutlineIcon />}
              </Box>
              <Typography
                variant="subtitle1"
                color="textPrimary"
                style={{ fontWeight: 600 }}
              >
                {a.title}
              </Typography>
              <Typography variant="body2" color="textSecondary">
                {a.text}
              </Typography>
            </Paper>
          </Link>
        </Grid>
      ))}
    </Grid>
  );
};

const who = (a: Activity) => {
  const agent = a.requester_type === 'agent' || a.actor.startsWith('agent:');
  const name =
    a.actor.replace(/^agent:/, '') || a.component.replace('platform-', '');
  return { agent, name };
};

const ActivityFeed = ({ activity, empty }: { activity: Activity[]; empty: string }) => {
  const classes = useStyles();
  if (activity.length === 0) {
    return <Typography color="textSecondary">{empty}</Typography>;
  }
  return (
    <>
      {activity.slice(0, 8).map((a, i) => {
        const { agent, name } = who(a);
        return (
          <Box key={i} className={classes.feedItem}>
            <Avatar
              className={agent ? classes.agentAvatar : classes.humanAvatar}
            >
              {agent ? (
                <AgentIcon fontSize="small" />
              ) : (
                <PersonIcon fontSize="small" />
              )}
            </Avatar>
            <Box flex={1}>
              <Typography variant="body2" component="div">
                <b>{name}</b>
                {agent && a.on_behalf_of && (
                  <>
                    {' '}
                    for <b>{a.on_behalf_of}</b>
                  </>
                )}{' '}
                <Chip
                  size="small"
                  label={agent ? 'agent' : 'human'}
                  color={agent ? 'secondary' : 'default'}
                  style={{ height: 18, fontSize: 11 }}
                />
              </Typography>
              <Typography
                variant="body2"
                color={a.warning ? 'error' : 'textPrimary'}
              >
                {a.message}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                {ago(a.time)} · {a.component.replace('platform-', '')}
              </Typography>
            </Box>
          </Box>
        );
      })}
    </>
  );
};

/** The platform's public URLs: same host as the portal, the ports of bootstrap/install.sh. */
const usePublicUrls = () => {
  const config = useApi(configApiRef);
  const base = new URL(config.getString('app.baseUrl'));
  const at = (port: number) => `${base.protocol}//${base.hostname}:${port}`;
  return {
    mcp: `${at(8081)}/mcp`,
    api: at(8083),
    issuer: `${at(8180)}/realms/platform`,
  };
};

const ConnectAgent = ({ texts }: { texts: SectionTexts }) => {
  const classes = useStyles();
  const [tab, setTab] = useState(0);
  const urls = usePublicUrls();
  const snippets = [
    {
      label: 'Claude Code',
      text: `claude mcp add --transport http --client-id claude-code --callback-port 33418 platform ${urls.mcp}`,
      note: 'The first call opens the Keycloak sign-in: the agent then acts for you, with your teams.',
    },
    {
      label: 'Gemini CLI',
      text: JSON.stringify(
        {
          mcpServers: {
            platform: {
              httpUrl: urls.mcp,
              oauth: {
                enabled: true,
                clientId: 'gemini-cli',
                authorizationUrl: `${urls.issuer}/protocol/openid-connect/auth`,
                tokenUrl: `${urls.issuer}/protocol/openid-connect/token`,
                scopes: ['openid', 'profile'],
              },
            },
          },
        },
        null,
        2,
      ),
      note: 'In .gemini/settings.json. Gemini CLI signs in with Keycloak like Claude Code.',
    },
    {
      label: 'Codex',
      text: [
        `export PLATFORM_API_URL=${urls.api} PLATFORM_ISSUER=${urls.issuer}`,
        'platform/access/cli/platformctl.py login --client codex',
        'export PLATFORM_TOKEN="$(platform/access/cli/platformctl.py token --client codex)"',
      ].join('\n'),
      note: 'Codex sends PLATFORM_TOKEN to the platform server (.codex/config.toml in the repository).',
    },
  ];
  const s = snippets[tab];
  return (
    <Section
      title={texts.title}
      subtitle={texts.subtitle}
    >
      <Tabs
        value={tab}
        onChange={(_, v) => setTab(v)}
        indicatorColor="primary"
        textColor="primary"
        variant="fullWidth"
      >
        {snippets.map(x => (
          <Tab key={x.label} label={x.label} style={{ minWidth: 0 }} />
        ))}
      </Tabs>
      <Box mt={1.5} display="flex" alignItems="flex-start" style={{ gap: 8 }}>
        <pre className={classes.code} style={{ flex: 1 }}>
          {s.text}
        </pre>
        <CopyTextButton text={s.text} />
      </Box>
      <Typography variant="caption" color="textSecondary">
        {s.note}
      </Typography>
    </Section>
  );
};

const Environments = ({
  environments,
  empty,
}: {
  environments: Environment[];
  empty: string;
}) => {
  const classes = useStyles();
  if (environments.length === 0) {
    return (
      <Typography color="textSecondary">
        {empty}{' '}
        <Link to="/create/templates/default/ephemeral-environment">
          Create one
        </Link>
        .
      </Typography>
    );
  }
  return (
    <>
      {environments.slice(0, 6).map(e => (
        <Box key={e.name} className={classes.feedItem} alignItems="center">
          <Box flex={1}>
            <Typography variant="body2">
              <span
                className={classes.dot}
                style={{ backgroundColor: e.ready ? '#4caf50' : '#ff9800' }}
              />
              <Link to={`/catalog/default/resource/${e.name}`}>
                <b>{e.name}</b>
              </Link>{' '}
              <Typography
                component="span"
                variant="caption"
                color="textSecondary"
              >
                {e.team} · {e.size}
              </Typography>
            </Typography>
            <Typography variant="caption" color="textSecondary">
              {e.requester_type === 'agent'
                ? `agent ${e.requested_by}`
                : e.requested_by ?? '-'}
              {e.on_behalf_of ? ` for ${e.on_behalf_of}` : ''} · expires{' '}
              {until(e.expires_at)}
            </Typography>
          </Box>
          <Typography variant="body2">
            <b>€{e.estimated_daily_cost_eur.toFixed(2)}</b>
            <Typography
              component="span"
              variant="caption"
              color="textSecondary"
            >
              /day
            </Typography>
          </Typography>
        </Box>
      ))}
    </>
  );
};

const CostPerTeam = ({ costs }: { costs: Record<string, number> }) => {
  const rows = Object.entries(costs).sort((a, b) => b[1] - a[1]);
  const max = Math.max(...rows.map(([, c]) => c), 0.01);
  if (rows.length === 0)
    return <Typography color="textSecondary">Nothing running.</Typography>;
  return (
    <>
      {rows.map(([team, cost]) => (
        <Box key={team} mb={1.5}>
          <Box display="flex" justifyContent="space-between">
            <Typography variant="body2">{team}</Typography>
            <Typography variant="body2">
              <b>€{cost.toFixed(2)}</b>
            </Typography>
          </Box>
          <LinearProgress variant="determinate" value={(cost / max) * 100} />
        </Box>
      ))}
    </>
  );
};

/**
 * The home page of the portal: who you are, what the platform is doing for
 * your teams right now (people and agents), and where to start.
 */
export const PlatformHome = ({
  texts: brandingTexts,
}: {
  texts?: DeepPartial<HomeTexts>;
}) => {
  const texts = mergeHomeTexts(brandingTexts);
  const t = texts.sections;
  const { overview, decide, decideError } = useOverview();
  const data = overview.value;
  const m = data?.metrics;
  const pending = data?.approvals.filter(a => a.status === 'pending') ?? [];

  return (
    <Box p={3}>
      <Hero texts={texts} overview={data} failed={!!overview.error} />

      {!data && overview.loading && <Progress />}
      {!data && overview.error && (
        <Box mt={2}>
          <Typography color="error">
            The platform API is not answering: {overview.error.message}
          </Typography>
        </Box>
      )}

      {m && (
        <Box mt={3}>
          <Grid container spacing={2}>
            <Grid item xs={6} md>
              <Kpi
                icon={<CloudIcon />}
                value={m.active_environments}
                label="Active environments"
              />
            </Grid>
            <Grid item xs={6} md>
              <Kpi
                icon={<AgentIcon />}
                value={`${m.agent_share}%`}
                label="Requested by agents"
              />
            </Grid>
            <Grid item xs={6} md>
              <Kpi
                icon={<GavelIcon />}
                value={m.pending_approvals}
                label="Waiting for a human"
              />
            </Grid>
            <Grid item xs={6} md>
              <Kpi
                icon={<PolicyIcon />}
                value={m.denied_by_policy}
                label="Caught by guardrails"
              />
            </Grid>
            <Grid item xs={12} md>
              <Kpi
                icon={<EuroIcon />}
                value={`€${m.daily_cost_eur.toFixed(2)}`}
                label={`per day · €${m.agent_daily_cost_eur.toFixed(
                  2,
                )} from agents`}
              />
            </Grid>
          </Grid>
        </Box>
      )}

      <Box mt={4} mb={1}>
        <Typography variant="h6">{t.quickActions.title}</Typography>
        <Typography variant="body2" color="textSecondary">
          {t.quickActions.subtitle}
        </Typography>
      </Box>
      <QuickActions actions={texts.quickActions} />

      <Box mt={3}>
        <Grid container spacing={3}>
          <Grid item xs={12} lg={8}>
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <Section
                  title={t.decisions.title}
                  subtitle={t.decisions.subtitle}
                >
                  {decideError && (
                    <Typography color="error" gutterBottom>
                      {decideError}
                    </Typography>
                  )}
                  {data && pending.length === 0 && (
                    <Typography color="textSecondary">
                      {t.decisions.empty}
                    </Typography>
                  )}
                  {pending.slice(0, 3).map(a => (
                    <PendingApproval
                      key={a.id}
                      approval={a}
                      onDecide={decide}
                    />
                  ))}
                  {pending.length > 3 && (
                    <Link to="/ai-platform">
                      {pending.length - 3} more in AI Platform
                    </Link>
                  )}
                </Section>
              </Grid>
              <Grid item xs={12}>
                <Section
                  title={t.activity.title}
                  subtitle={
                    <>
                      {t.activity.subtitle}{' '}
                      <Link to="/ai-platform">See everything</Link>
                    </>
                  }
                >
                  {data && (
                    <ActivityFeed
                      activity={data.activity}
                      empty={t.activity.empty}
                    />
                  )}
                </Section>
              </Grid>
            </Grid>
          </Grid>
          <Grid item xs={12} lg={4}>
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <ConnectAgent texts={t.connectAgent} />
              </Grid>
              <Grid item xs={12}>
                <Section
                  title={t.environments.title}
                  subtitle={t.environments.subtitle}
                >
                  {data && (
                    <Environments
                      environments={data.environments}
                      empty={t.environments.empty}
                    />
                  )}
                </Section>
              </Grid>
              {m && (
                <Grid item xs={12}>
                  <Section
                    title={t.costs.title}
                    subtitle={t.costs.subtitle}
                  >
                    <CostPerTeam costs={m.cost_by_team} />
                  </Section>
                </Grid>
              )}
            </Grid>
          </Grid>
        </Grid>
      </Box>
    </Box>
  );
};

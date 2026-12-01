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
import AddCircleOutlineIcon from '@material-ui/icons/AddCircleOutline';
import AgentIcon from '@material-ui/icons/Memory';
import CheckCircleIcon from '@material-ui/icons/CheckCircle';
import CloudIcon from '@material-ui/icons/Cloud';
import CodeIcon from '@material-ui/icons/Code';
import EuroIcon from '@material-ui/icons/Euro';
import ExtensionIcon from '@material-ui/icons/Extension';
import GavelIcon from '@material-ui/icons/Gavel';
import PersonIcon from '@material-ui/icons/Person';
import PolicyIcon from '@material-ui/icons/Policy';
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

const Hero = ({
  title,
  subtitle,
  overview,
}: {
  title: string;
  subtitle: string;
  overview?: Overview;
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
          {title}
        </Typography>
        <Typography variant="h3" style={{ fontWeight: 700 }}>
          {name ? `${greeting()}, ${name.split(' ')[0]}` : greeting()}
        </Typography>
        <Typography
          variant="subtitle1"
          style={{ opacity: 0.85, maxWidth: 720 }}
        >
          {subtitle}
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
              style={{ color: overview ? '#4caf50' : '#9e9e9e' }}
            />
            Platform API {overview ? 'connected' : 'connecting…'}
          </span>
          <span className={classes.status}>
            <CheckCircleIcon
              fontSize="small"
              style={{ color: me?.person ? '#4caf50' : '#9e9e9e' }}
            />
            Signed in with the platform identity
            {me?.person ? ` as ${me.person}` : ''}
          </span>
          <span className={classes.status}>
            <PolicyIcon fontSize="small" />
            Same Golden Paths and guardrails for people and agents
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

const actions = [
  {
    icon: <CloudIcon />,
    title: 'Ephemeral environment',
    text: 'Sized, with a budget and an expiry date, ready in seconds.',
    to: '/create/templates/default/ephemeral-environment',
  },
  {
    icon: <CodeIcon />,
    title: 'Spring service',
    text: 'A backend that follows the engineering standards from the first commit.',
    to: '/create/templates/default/spring-service',
  },
  {
    icon: <WebIcon />,
    title: 'Angular app',
    text: 'A frontend that calls a Spring backend, deployed to an environment.',
    to: '/create/templates/default/angular-app',
  },
  {
    icon: <ExtensionIcon />,
    title: 'API as MCP',
    text: 'Make a business API usable by any agent, with identity.',
    to: '/create/templates/default/api-mcp-adapter',
  },
  {
    icon: <AddCircleOutlineIcon />,
    title: 'Deploy a service',
    text: 'Run an image in one of your environments, with safe defaults.',
    to: '/create/templates/default/new-service',
  },
  {
    icon: <GavelIcon />,
    title: 'New capability',
    text: 'Platform team: describe it, an agent builds it, a person validates it.',
    to: '/create/templates/default/new-platform-capability',
  },
];

const QuickActions = () => {
  const classes = useStyles();
  return (
    <Grid container spacing={2}>
      {actions.map(a => (
        <Grid item xs={12} sm={6} md={4} lg={2} key={a.to}>
          <Link
            to={a.to}
            underline="none"
            style={{ display: 'block', height: '100%' }}
          >
            <Paper variant="outlined" className={classes.action}>
              <Box className={classes.actionIcon}>{a.icon}</Box>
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

const ActivityFeed = ({ activity }: { activity: Activity[] }) => {
  const classes = useStyles();
  if (activity.length === 0) {
    return (
      <Typography color="textSecondary">
        Nothing yet. Ask an agent for an environment.
      </Typography>
    );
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

/** The platform's public URLs: same host as the portal, the ports of deploy/install.sh. */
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

const ConnectAgent = () => {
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
      title="Connect your agent"
      subtitle="The platform MCP server: the same Golden Paths, with your identity."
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

const Environments = ({ environments }: { environments: Environment[] }) => {
  const classes = useStyles();
  if (environments.length === 0) {
    return (
      <Typography color="textSecondary">
        No environments yet.{' '}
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
  title,
  subtitle,
}: {
  title: string;
  subtitle: string;
}) => {
  const { overview, decide, decideError } = useOverview();
  const data = overview.value;
  const m = data?.metrics;
  const pending = data?.approvals.filter(a => a.status === 'pending') ?? [];

  return (
    <Box p={3}>
      <Hero title={title} subtitle={subtitle} overview={data} />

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
        <Typography variant="h6">Start here</Typography>
        <Typography variant="body2" color="textSecondary">
          Golden Paths: the same ones your agents use through MCP.
        </Typography>
      </Box>
      <QuickActions />

      <Box mt={3}>
        <Grid container spacing={3}>
          <Grid item xs={12} lg={8}>
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <Section
                  title="Waiting for your decision"
                  subtitle="What agents asked for and the guardrails did not let them do alone."
                >
                  {decideError && (
                    <Typography color="error" gutterBottom>
                      {decideError}
                    </Typography>
                  )}
                  {data && pending.length === 0 && (
                    <Typography color="textSecondary">
                      Nothing waiting. Agents are staying inside the guardrails.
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
                  title="Live activity"
                  subtitle={
                    <>
                      People and agents, each with their own identity.{' '}
                      <Link to="/ai-platform">See everything</Link>
                    </>
                  }
                >
                  {data && <ActivityFeed activity={data.activity} />}
                </Section>
              </Grid>
            </Grid>
          </Grid>
          <Grid item xs={12} lg={4}>
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <ConnectAgent />
              </Grid>
              <Grid item xs={12}>
                <Section
                  title="Your environments"
                  subtitle="With their budget and expiry date."
                >
                  {data && <Environments environments={data.environments} />}
                </Section>
              </Grid>
              {m && (
                <Grid item xs={12}>
                  <Section
                    title="Cost per team"
                    subtitle="Estimated, EUR per day."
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

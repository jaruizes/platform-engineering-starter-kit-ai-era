import { ReactNode } from 'react';
import { Chip, Typography, makeStyles, type Theme } from '@material-ui/core';
import { useOverview } from './useOverview';

const heroBase = (theme: Theme) =>
  theme.palette.type === 'dark'
    ? theme.palette.background.paper
    : theme.palette.text.primary;

const useStyles = makeStyles(theme => ({
  header: {
    margin: theme.spacing(3, 3, 0),
    padding: theme.spacing(3, 4),
    borderRadius: 12,
    color: '#fff',
    background: `linear-gradient(120deg, ${heroBase(theme)} 0%, ${heroBase(theme)} 45%, ${theme.palette.primary.dark} 130%)`,
  },
  title: {
    fontSize: 32,
    fontWeight: 500,
    marginBottom: theme.spacing(1),
  },
  subtitle: {
    color: 'rgba(255,255,255,0.85)',
    maxWidth: 900,
  },
  chip: {
    color: '#fff',
    borderColor: 'rgba(255,255,255,0.5)',
    marginRight: theme.spacing(1),
    marginTop: theme.spacing(2),
  },
}));

/**
 * The header of the Self Service page (the scaffolder's template list): what
 * the signed-in person can request from the platform with their teams and
 * roles. The platform API says who they are, as on the home page.
 */
export const SelfServiceHeader = ({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children?: ReactNode;
}) => {
  const classes = useStyles();
  const { overview } = useOverview(60000);
  const identity = overview.value?.identity;
  return (
    <>
      <header className={classes.header}>
        <Typography component="h1" className={classes.title}>
          {title}
        </Typography>
        <Typography className={classes.subtitle}>{subtitle}</Typography>
        {identity && (
          <div>
            {identity.teams.map(team => (
              <Chip key={team} size="small" variant="outlined" className={classes.chip} label={`team ${team}`} />
            ))}
            {identity.roles.map(role => (
              <Chip key={role} size="small" variant="outlined" className={classes.chip} label={role} />
            ))}
          </div>
        )}
      </header>
      {children}
    </>
  );
};

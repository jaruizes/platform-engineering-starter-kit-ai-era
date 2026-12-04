import { ComponentType, useEffect, useState } from 'react';
import { Content, ContentHeader, Progress, WarningPanel } from '@backstage/core-components';
import { useApi } from '@backstage/frontend-plugin-api';
import { catalogApiRef, CATALOG_FILTER_EXISTS, type CatalogApi } from '@backstage/plugin-catalog-react';
import { Typography, makeStyles } from '@material-ui/core';

const TECHDOCS = 'backstage.io/techdocs-ref';

type Entity = Awaited<ReturnType<CatalogApi['getEntities']>>['items'][number];

/**
 * What makes documentation cross-cutting (platform and standards) rather
 * than a repository's own: its kind, its spec.type or one of its tags. It
 * comes from app.branding.docs.platform, so a company can change it without
 * touching code.
 */
export type CrossCuttingRule = {
  kinds?: string[];
  types?: string[];
  tags?: string[];
};

export const DEFAULT_CROSS_CUTTING: Required<CrossCuttingRule> = {
  kinds: ['Resource', 'System', 'Domain'],
  types: ['documentation'],
  tags: ['cross-cutting'],
};

const lower = (values: string[] | undefined) => (values ?? []).map(v => v.toLowerCase());

export function isCrossCutting(entity: Entity, rule: CrossCuttingRule = DEFAULT_CROSS_CUTTING): boolean {
  const kind = entity.kind.toLowerCase();
  const type = String((entity.spec as any)?.type ?? '').toLowerCase();
  const tags = lower(entity.metadata.tags);
  return (
    lower(rule.kinds).includes(kind) ||
    (type !== '' && lower(rule.types).includes(type)) ||
    lower(rule.tags).some(tag => tags.includes(tag))
  );
}

/** Splits documented entities into cross-cutting docs and each repository's own. */
export function splitDocs(entities: Entity[], rule?: CrossCuttingRule) {
  const documented = entities.filter(e => !!e.metadata.annotations?.[TECHDOCS]);
  const byTitle = (a: Entity, b: Entity) =>
    (a.metadata.title ?? a.metadata.name).localeCompare(b.metadata.title ?? b.metadata.name);
  return {
    platform: documented.filter(e => isCrossCutting(e, rule)).sort(byTitle),
    services: documented.filter(e => !isCrossCutting(e, rule)).sort(byTitle),
  };
}

export type DocsSectionTexts = { title?: string; subtitle?: string; empty?: string };

export type DocsHomeTexts = {
  platform?: DocsSectionTexts & CrossCuttingRule;
  services?: DocsSectionTexts;
};

const useStyles = makeStyles(theme => ({
  section: { marginBottom: theme.spacing(4) },
  empty: { color: theme.palette.text.secondary, padding: theme.spacing(2, 0) },
}));

/**
 * The Docs page in two parts: what applies to everyone (engineering
 * standards, platform capabilities, guides of the platform team) and the
 * documentation of each service, which lives in its repository and links to
 * the standards it follows instead of copying them. The table that lists
 * each part is TechDocs' own, passed in by the app.
 */
export const DocsHome = ({
  texts = {},
  Table,
}: {
  texts?: DocsHomeTexts;
  Table: ComponentType<{ entities: Entity[] }>;
}) => {
  const classes = useStyles();
  const catalogApi = useApi(catalogApiRef);
  const [state, setState] = useState<{ entities?: Entity[]; error?: Error }>({});

  useEffect(() => {
    let live = true;
    catalogApi
      .getEntities({
        filter: { [`metadata.annotations.${TECHDOCS}`]: CATALOG_FILTER_EXISTS },
        fields: ['apiVersion', 'kind', 'metadata', 'relations', 'spec.owner', 'spec.type'],
      })
      .then(r => live && setState({ entities: r.items }))
      .catch(error => live && setState({ error }));
    return () => {
      live = false;
    };
  }, [catalogApi]);

  if (state.error) {
    return (
      <Content>
        <WarningPanel severity="error" title="Could not load the documentation">
          {state.error.message}
        </WarningPanel>
      </Content>
    );
  }
  if (!state.entities) {
    return (
      <Content>
        <Progress />
      </Content>
    );
  }

  const { kinds, types, tags } = texts.platform ?? {};
  const rule = kinds || types || tags ? { kinds, types, tags } : undefined;
  const { platform, services } = splitDocs(state.entities, rule);
  const sections = [
    {
      key: 'platform',
      entities: platform,
      title: texts.platform?.title ?? 'Platform and standards',
      subtitle:
        texts.platform?.subtitle ??
        'What applies to every team: engineering standards, platform capabilities and guides.',
      empty: texts.platform?.empty ?? 'No cross-cutting documentation yet.',
    },
    {
      key: 'services',
      entities: services,
      title: texts.services?.title ?? 'Service documentation',
      subtitle:
        texts.services?.subtitle ??
        'Each repository documents itself and links to the standards it follows.',
      empty:
        texts.services?.empty ??
        'No service has documentation yet. The Component Doc Writer can write it for a repository.',
    },
  ];

  return (
    <Content>
      {sections.map(section => (
        <div key={section.key} className={classes.section} data-testid={`docs-${section.key}`}>
          <ContentHeader title={section.title} />
          <Typography variant="body2" color="textSecondary" gutterBottom>
            {section.subtitle}
          </Typography>
          {section.entities.length ? (
            <Table entities={section.entities} />
          ) : (
            <Typography className={classes.empty}>{section.empty}</Typography>
          )}
        </div>
      ))}
    </Content>
  );
};

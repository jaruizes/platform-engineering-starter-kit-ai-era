import { buildsDocsOf } from './techdocs';

const entity = (annotations: Record<string, string>): any => ({
  apiVersion: 'backstage.io/v1alpha1',
  kind: 'Component',
  metadata: { name: 'x', annotations },
});

describe('TechDocs build strategy', () => {
  it('builds the documentation of repositories in the Git server', () => {
    expect(
      buildsDocsOf(
        entity({
          'backstage.io/techdocs-ref': 'dir:.',
          'backstage.io/managed-by-location':
            'url:http://localhost:3000/platform/notifications-service/src/branch/main/catalog-info.yaml',
        }),
      ),
    ).toBe(true);
  });

  it('only serves the sites built into the image', () => {
    expect(
      buildsDocsOf(
        entity({
          'backstage.io/techdocs-ref': 'dir:.',
          'backstage.io/managed-by-location': 'file:/app/standards/catalog-info.yaml',
        }),
      ),
    ).toBe(false);
    expect(buildsDocsOf(entity({ 'backstage.io/managed-by-location': 'url:http://x/y' }))).toBe(false);
  });
});

import { ConfigApi, configApiRef, useApi } from '@backstage/frontend-plugin-api';

// The portal's look comes from app.branding in the configuration, which
// `make up` takes from the branding folder (see branding/README.md). Its
// files (images, fonts) are served by the portal under /branding.

/** The URL of a file of the branding folder. */
export function brandingFileUrl(config: ConfigApi, file: string): string {
  const basePath = new URL(config.getString('app.baseUrl')).pathname.replace(/\/$/, '');
  return `${basePath}/branding/${file}`;
}

/** The URL of an image of the branding folder, or undefined if not set. */
export function useBrandingImage(
  key: 'logo' | 'logoIcon' | 'logoOnDark' | 'logoIconOnDark' | 'signIn.illustration',
): string | undefined {
  const config = useApi(configApiRef);
  const file = config.getOptionalString(`app.branding.${key}`);
  return file ? brandingFileUrl(config, file) : undefined;
}

/** A text of the branding, or the given default. */
export function useBrandingText(key: string, fallback: string): string {
  const config = useApi(configApiRef);
  return config.getOptionalString(`app.branding.${key}`) ?? fallback;
}

/** The name of the portal, for alt texts and titles. */
export function usePortalTitle(): string {
  const config = useApi(configApiRef);
  return config.getOptionalString('app.title') ?? 'Backstage';
}

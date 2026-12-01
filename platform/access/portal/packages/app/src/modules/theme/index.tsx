import { ReactNode, useMemo } from 'react';
import { configApiRef, createFrontendModule, useApi } from '@backstage/frontend-plugin-api';
import { ThemeBlueprint } from '@backstage/plugin-app-react';
import { UnifiedThemeProvider } from '@backstage/theme';
import LightIcon from '@material-ui/icons/WbSunny';
import DarkIcon from '@material-ui/icons/Brightness2';
import { brandingFileUrl } from '../../branding';
import { Brand, brandCssVariables, createBrandTheme, defaultBrand } from './brandTheme';

// The light and dark themes of the portal, in the colors and the font of
// app.branding.theme (branding/branding.yaml). They replace the Backstage
// ones, so people keep choosing light, dark or auto in their settings.

function useBrand(): Brand {
  const config = useApi(configApiRef);
  return {
    primary: config.getOptionalString('app.branding.theme.primary') ?? defaultBrand.primary,
    dark: config.getOptionalString('app.branding.theme.dark') ?? defaultBrand.dark,
    fontFamily: config.getOptionalString('app.branding.theme.fontFamily') ?? defaultBrand.fontFamily,
  };
}

/**
 * The @font-face rules of the font files in the branding folder
 * (app.branding.theme.fonts), so a licensed brand font is served by the
 * portal itself. Without files the browser uses the next font of the list.
 */
function useFontFaces(): string {
  const config = useApi(configApiRef);
  const fonts = config.getOptionalConfigArray('app.branding.theme.fonts') ?? [];
  return fonts
    .map(font => {
      const file = font.getString('file');
      const format = file.endsWith('.woff2') ? 'woff2' : file.endsWith('.woff') ? 'woff' : 'truetype';
      return `@font-face{font-family:"${font.getString('family')}";src:url("${brandingFileUrl(config, file)}") format("${format}");font-weight:${font.getOptionalNumber('weight') ?? 400};font-style:${font.getOptionalString('style') ?? 'normal'};font-display:swap;}`;
    })
    .join('\n');
}

const BrandThemeProvider = ({ variant, children }: { variant: 'light' | 'dark'; children: ReactNode }) => {
  const brand = useBrand();
  const fontFaces = useFontFaces();
  const theme = useMemo(
    () => createBrandTheme(brand, variant),
    [brand.primary, brand.dark, brand.fontFamily, variant], // eslint-disable-line react-hooks/exhaustive-deps
  );
  const css = `${fontFaces}\n${brandCssVariables(brand, variant)}`;
  return (
    <UnifiedThemeProvider theme={theme}>
      <style>{css}</style>
      {children}
    </UnifiedThemeProvider>
  );
};

export const themeModule = createFrontendModule({
  pluginId: 'app',
  extensions: [
    ThemeBlueprint.make({
      name: 'light',
      params: {
        theme: {
          id: 'light',
          title: 'Light',
          variant: 'light',
          icon: <LightIcon />,
          Provider: ({ children }) => <BrandThemeProvider variant="light">{children}</BrandThemeProvider>,
        },
      },
    }),
    ThemeBlueprint.make({
      name: 'dark',
      params: {
        theme: {
          id: 'dark',
          title: 'Dark',
          variant: 'dark',
          icon: <DarkIcon />,
          Provider: ({ children }) => <BrandThemeProvider variant="dark">{children}</BrandThemeProvider>,
        },
      },
    }),
  ],
});

import { createUnifiedTheme, PageTheme, UnifiedTheme } from '@backstage/theme';

/**
 * The organization's look, from app.branding.theme (branding/branding.yaml):
 * two brand colors and a font. Everything else is derived from them, so a
 * client changes three lines to get its own portal.
 */
export type Brand = {
  /** Buttons, links, the selected item of the sidebar. */
  primary: string;
  /** Text, titles and the dark parts of the page. */
  dark: string;
  /** CSS font-family list; the first one is the brand font. */
  fontFamily: string;
};

export const defaultBrand: Brand = {
  primary: '#FF4745',
  dark: '#181F2C',
  fontFamily: '"Helvetica Neue", Helvetica, Arial, sans-serif',
};

/** Mixes a #rrggbb color with white (amount > 0) or black (amount < 0). */
export function shade(hex: string, amount: number): string {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) {
    return hex;
  }
  const n = parseInt(m[1], 16);
  const target = amount > 0 ? 255 : 0;
  const a = Math.abs(amount);
  const mix = (c: number) => Math.round(c + (target - c) * a);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(mix);
  return `#${((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1)}`;
}

// Page themes: the dark brand color going to the primary one, with white
// text, as in the home page header. The cards of Self Service and other
// card headers use it; the page headers stay white (BackstageHeader below).
const brandPage = (base: string, primary: string): PageTheme => ({
  colors: [base, primary],
  shape: 'none',
  backgroundImage: `linear-gradient(120deg, ${base} 0%, ${base} 45%, ${shade(primary, -0.15)} 130%)`,
  fontColor: '#FFFFFF',
});

/** The colors of the light or the dark theme, derived from the brand. */
export function brandColors(brand: Brand, variant: 'light' | 'dark') {
  const light = variant === 'light';
  const { primary, dark } = brand;
  return {
    light,
    primary,
    dark,
    text: light ? dark : '#FFFFFF',
    muted: light ? shade(dark, 0.35) : shade(dark, 0.7),
    page: light ? '#F6F7F9' : dark,
    paper: light ? '#FFFFFF' : shade(dark, 0.06),
    line: light ? shade(dark, 0.88) : shade(dark, 0.18),
    nav: light ? '#FFFFFF' : shade(dark, -0.25),
  };
}

/**
 * The same colors and font for the pages built with Backstage UI (the
 * header of the catalog and of the new pages), which read CSS variables.
 */
export function brandCssVariables(brand: Brand, variant: 'light' | 'dark'): string {
  const c = brandColors(brand, variant);
  const vars: Record<string, string> = {
    '--bui-font-regular': brand.fontFamily,
    '--bui-font-weight-bold': '500',
    '--bui-bg-app': c.page,
    '--bui-bg-neutral-1': c.paper,
    '--bui-fg-primary': c.text,
    '--bui-fg-secondary': c.muted,
    '--bui-border-1': c.line,
    '--bui-bg-solid': c.primary,
    '--bui-bg-solid-hover': shade(c.primary, -0.12),
    '--bui-bg-solid-pressed': shade(c.primary, -0.2),
    '--bui-fg-solid': '#FFFFFF',
    '--bui-ring': c.primary,
  };
  const body = Object.entries(vars)
    .map(([k, v]) => `${k}:${v};`)
    .join('');
  // The dividers of the sidebar: thin lines, as in the corporate site.
  const dividers = `[class*="BackstageSidebarDivider-root"]{border:0;height:1px;align-self:stretch;margin:8px 16px;background:${c.line};}`;
  return `body[data-theme-mode='${variant}']{${body}}\n${dividers}`;
}

export function createBrandTheme(
  brand: Brand,
  variant: 'light' | 'dark',
): UnifiedTheme {
  const { light, primary, dark, text, muted, page, paper, line, nav } = brandColors(brand, variant);
  const header = brandPage(light ? dark : shade(dark, 0.06), primary);
  const headerText = light ? dark : '#FFFFFF';
  return createUnifiedTheme({
    fontFamily: brand.fontFamily,
    defaultPageTheme: 'home',
    pageTheme: {
      home: header,
      documentation: header,
      tool: header,
      service: header,
      website: header,
      library: header,
      other: header,
      app: header,
      apis: header,
      card: header,
    },
    palette: {
      type: variant,
      mode: variant,
      primary: { main: primary, dark: shade(primary, -0.15), light: shade(primary, 0.3) },
      secondary: { main: light ? dark : shade(primary, 0.4) },
      text: { primary: text, secondary: muted },
      background: { default: page, paper },
      divider: line,
      link: light ? shade(primary, -0.12) : shade(primary, 0.25),
      linkHover: light ? shade(primary, -0.3) : shade(primary, 0.45),
      navigation: {
        background: nav,
        indicator: primary,
        color: light ? dark : shade(dark, 0.75),
        selectedColor: primary,
        navItem: { hoverBackground: light ? shade(dark, 0.95) : shade(dark, 0.1) },
        submenu: { background: nav },
      },
      status: {
        ok: '#1DB954',
        warning: '#FFB020',
        error: primary,
        running: shade(dark, 0.45),
        pending: '#FFB020',
        aborted: muted,
      },
      bursts: {
        fontColor: '#FFFFFF',
        slackChannelText: '#DDDDDD',
        backgroundColor: { default: dark },
        gradient: { linear: `linear-gradient(-137deg, ${primary} 0%, ${dark} 100%)` },
      },
      banner: {
        info: dark,
        error: primary,
        text: '#FFFFFF',
        link: '#FFFFFF',
        warning: '#FFB020',
      },
      border: line,
      textContrast: text,
      textVerySubtle: line,
      textSubtle: muted,
      highlight: shade(primary, 0.85),
      errorBackground: shade(primary, 0.85),
      warningBackground: '#FFF4DE',
      infoBackground: shade(dark, 0.92),
      errorText: shade(primary, -0.3),
      infoText: dark,
      warningText: '#5C4400',
      gold: '#FFD600',
      pinSidebarButton: { icon: dark, background: line },
      tabbar: { indicator: primary },
    } as any,
    typography: {
      htmlFontSize: 16,
      fontFamily: brand.fontFamily,
      // Titles in the medium weight of the brand font, the rest regular.
      h1: { fontSize: 46, fontWeight: 500, marginBottom: 10 },
      h2: { fontSize: 34, fontWeight: 500, marginBottom: 8 },
      h3: { fontSize: 26, fontWeight: 500, marginBottom: 6 },
      h4: { fontSize: 20, fontWeight: 500, marginBottom: 6 },
      h5: { fontSize: 18, fontWeight: 500, marginBottom: 4 },
      h6: { fontSize: 16, fontWeight: 500, marginBottom: 2 },
    },
    components: {
      MuiButton: {
        styleOverrides: {
          root: { borderRadius: 999, textTransform: 'none', fontWeight: 500, paddingLeft: 20, paddingRight: 20 },
          containedPrimary: { boxShadow: 'none', color: '#FFFFFF' },
        },
      },
      MuiChip: { styleOverrides: { root: { fontWeight: 500 } } },
      MuiPaper: { styleOverrides: { rounded: { borderRadius: 10 } } },
      MuiTab: { styleOverrides: { root: { textTransform: 'none', fontWeight: 500 } } },
      MuiOutlinedInput: { styleOverrides: { root: { borderRadius: 8 } } },
      BackstageHeader: {
        styleOverrides: {
          header: { boxShadow: 'none', borderBottom: `1px solid ${line}`, backgroundImage: 'none', backgroundColor: paper },
          title: { fontWeight: 500, color: headerText },
          subtitle: { color: muted },
          type: { color: primary, fontWeight: 500 },
          breadcrumb: { color: muted },
        },
      },
      BackstageHeaderLabel: {
        styleOverrides: {
          label: { color: muted },
          value: { color: headerText },
        },
      },
      BackstageSidebar: {
        styleOverrides: {
          drawer: { borderRight: `1px solid ${line}` },
        },
      },
      // Regular items and the selected one in the primary color, as in the
      // corporate site.
      BackstageSidebarItem: {
        styleOverrides: {
          label: { fontWeight: 400 },
          selected: { '& $label': { fontWeight: 500 } },
        },
      },
      BackstageContent: {
        styleOverrides: {
          root: { backgroundColor: page },
        },
      },
    } as any,
  });
}

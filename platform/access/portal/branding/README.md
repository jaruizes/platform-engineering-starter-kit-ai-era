# Portal branding

Everything that makes the portal look like one organization lives in this folder, so a company or a client gets its own portal without changing code:

| File | What it is |
|---|---|
| `branding.yaml` | Title of the portal, organization name, colors and font (`theme`), texts of the sign-in page, of the Self Service header, of the home page (title, status, sections and quick actions) and of the Docs page (its two parts, and what counts as platform and standards rather than a service's own documentation), and which images to use. Every text has an English default in the code, so a client only writes what it wants to change |
| `logo.svg` | Logo of the sidebar when it is open and of the sign-in pages: wide, about 4:1, readable on a light background |
| `logo-icon.svg` | Sidebar logo when the sidebar is closed: square |
| `logo-white.svg`, `logo-icon-white.svg` | The same logos for the dark theme (`logoOnDark`, `logoIconOnDark`) |
| `sign-in-illustration.svg` | The image on the left of the sign-in pages (`signIn.illustration`) |
| favicon | The browser tab icon. Here it is `logo-icon.svg`; it can be an `.ico`, `.png` or `.svg` |
| fonts (optional) | Webfonts of a licensed brand font, listed in `theme.fonts`. The portal serves them; without them it uses the next font of `theme.fontFamily` |

The look here is Paradigma's: dark `#181F2C` and coral `#FF4745`, Graphik (Medium for titles, Regular for text), a white sidebar with the selected item in coral, and the astronaut sign-in page. Change `theme.primary` and `theme.dark` and the light and dark themes, the buttons, the home page header and the Keycloak window follow.

## Sign-in

Both sign-in pages come from this folder: the portal's (illustration on the left; logo, greeting and one button on the right) and the Keycloak window that opens next (same logo, colors, greeting and button, with the user and password labels of `signIn.username` and `signIn.password`). The Keycloak one is written when the platform is installed, see [platform/access/identity/theme](../../identity/theme/README.md).

Images can be SVG or PNG. Their names are the ones in `branding.yaml`; remove a line there to show the Backstage image instead.

## Branding the portal for someone else

1. Copy this folder outside the repository, for example to `~/acme-branding`.
2. Replace the images and change the texts of `branding.yaml`.
3. Start the platform with it:

   ```bash
   BRANDING_DIR=~/acme-branding make up
   ```

The portal image is built with this folder as its last layer, so changing only the branding rebuilds it in seconds. Without `BRANDING_DIR`, `make up` uses this folder.

## How it works

- The [Dockerfile](../Dockerfile) copies the folder to `branding/` in the image, its images are served under `/branding/`, and the portal starts with `--config branding/branding.yaml` merged over `app-config.yaml`.
- The keys under `app.branding` are declared in [`packages/app/config.d.ts`](../packages/app/config.d.ts), so the browser can read them.
- The light and dark themes are in [`packages/app/src/modules/theme`](../packages/app/src/modules/theme): every color is derived from `theme.primary` and `theme.dark`, for Material UI and for the Backstage UI pages.
- The tab title, the description and the favicon are set in [`index.html`](../packages/app/public/index.html) when the page is served; the logos, the sign-in page and the home page texts read the configuration in the browser.

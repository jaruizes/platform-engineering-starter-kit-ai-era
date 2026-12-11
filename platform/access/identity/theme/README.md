# Sign-in window theme

The Keycloak window where people type their user and password has the same look as the portal: the logo, the colors, the font, the illustration and the texts of the portal branding folder ([`platform/access/portal/branding`](../../portal/branding/README.md), or `BRANDING_DIR`).

| File | What it is |
|---|---|
| [`login/theme.properties`](login/theme.properties) | The `brand` login theme: the Keycloak `keycloak` theme with two style sheets on top |
| [`login/brand-login.css`](login/brand-login.css) | The layout: illustration on the left and form on the right on wide screens; only the form in the narrow window the portal opens |
| [`build.sh`](build.sh) | Writes the theme from the branding folder: `brand.css` (colors, font, logo, illustration) and the texts (`loginAccountTitle`, `doLogIn`, field labels) in English and Spanish |

`bootstrap/install.sh` runs `build.sh BRANDING_DIR <dir>`, stores the result in the ConfigMaps `keycloak-theme` and `keycloak-theme-resources`, and [the Keycloak deployment](../deploy/keycloak.yaml) mounts them as the theme `brand`, which the realm uses as `loginTheme`. The realm offers Spanish and English; Keycloak follows the browser for its own messages (errors, other screens), and the branding texts are the same in both.

The branding keys it reads: `app.title`, `app.branding.logo`, `app.branding.theme.primary`, `.dark`, `.fontFamily` and `app.branding.signIn.illustration`, `.title`, `.button`, `.username`, `.password`.

A commercial brand font (Graphik) is used in this window when it is installed on the computer; otherwise the next font of `fontFamily`. To see a change without reinstalling everything:

```bash
platform/access/identity/theme/build.sh platform/access/portal/branding /tmp/theme
kubectl -n platform-system create configmap keycloak-theme-resources --from-file=/tmp/theme/resources --dry-run=client -o yaml | kubectl apply -f -
kubectl -n platform-system rollout restart deployment/keycloak
```

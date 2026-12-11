#!/usr/bin/env bash
# Writes the Keycloak sign-in theme of the platform in the organization's
# look: the files of theme/login plus, from the portal branding folder, its
# logo, illustration, colors, font and sign-in texts (branding.yaml keys
# app.title, app.branding.logo, app.branding.theme.* and
# app.branding.signIn.*). The same branding the portal uses, so both
# sign-in pages match.
#
#   build.sh BRANDING_DIR OUT_DIR
#
# OUT_DIR gets theme.properties, messages_*.properties and a resources/
# folder; bootstrap/install.sh turns them into ConfigMaps.
set -euo pipefail

BRANDING_DIR="$1"
OUT="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$OUT/resources"

# Flattens branding.yaml to "a.b.c=value" lines (only what this script reads:
# nested keys with scalar values, comments and quotes removed).
flatten() {
  awk '
    /^[[:space:]]*(#|$)/ { next }
    /^[[:space:]]*- / { next }
    {
      match($0, /^ */); indent = RLENGTH
      line = substr($0, indent + 1)
      key = line; sub(/:.*/, "", key)
      value = line; sub(/^[^:]*:[ \t]*/, "", value)
      sub(/[ \t]+#.*$/, "", value)
      while (depth > 0 && indents[depth] >= indent) depth--
      depth++; indents[depth] = indent; keys[depth] = key
      if (value == "") next
      if (value ~ /^'\''.*'\''$/ || value ~ /^".*"$/) value = substr(value, 2, length(value) - 2)
      path = keys[1]; for (i = 2; i <= depth; i++) path = path "." keys[i]
      print path "=" value
    }' "$BRANDING_DIR/branding.yaml"
}
FLAT="$(flatten)"
get() { printf '%s\n' "$FLAT" | sed -n "s|^$1=||p" | head -1; }
value() { local v; v="$(get "$1")"; printf '%s' "${v:-$2}"; }

primary="$(value app.branding.theme.primary '#FF4745')"
dark="$(value app.branding.theme.dark '#181F2C')"
font="$(value app.branding.theme.fontFamily '"Helvetica Neue", Helvetica, Arial, sans-serif')"
logo="$(get app.branding.logo)"
illustration="$(get app.branding.signIn.illustration)"

# Mixes a #rrggbb color with white (positive percent) or black (negative).
shade() {
  local hex="${1#\#}" pct="$2" out="#" i c t
  for i in 0 2 4; do
    c=$((16#${hex:$i:2}))
    if (( pct > 0 )); then t=255; else t=0; pct=${pct#-}; fi
    printf -v out '%s%02X' "$out" $(( c + (t - c) * ${pct#-} / 100 ))
    pct="$2"
  done
  printf '%s' "$out"
}

cp "$HERE/login/brand-login.css" "$OUT/resources/"
{
  echo "/* Written by build.sh from $(basename "$BRANDING_DIR")/branding.yaml. */"
  echo ":root {"
  echo "  --brand-primary: $primary;"
  echo "  --brand-primary-dark: $(shade "$primary" -15);"
  echo "  --brand-dark: $dark;"
  echo "  --brand-field: #EEF2F8;"
  echo "  --brand-font: $font;"
  [[ -n "$logo" && -f "$BRANDING_DIR/$logo" ]] && echo "  --brand-logo: url(\"$logo\");"
  [[ -n "$illustration" && -f "$BRANDING_DIR/$illustration" ]] && echo "  --brand-illustration: url(\"$illustration\");"
  echo "}"
} > "$OUT/resources/brand.css"
for file in "$logo" "$illustration"; do
  [[ -n "$file" && -f "$BRANDING_DIR/$file" ]] && cp "$BRANDING_DIR/$file" "$OUT/resources/"
done

cp "$HERE/login/theme.properties" "$OUT/"

# The texts of the window, in the branding's language whatever the browser's.
title="$(value app.branding.signIn.title 'Welcome back!')"
button="$(value app.branding.signIn.button 'Sign in')"
username="$(value app.branding.signIn.username 'Username')"
password="$(value app.branding.signIn.password 'Password')"
portal="$(value app.title 'Platform')"
for lang in en es; do
  cat > "$OUT/messages_$lang.properties" <<PROPS
loginTitle=$portal
loginTitleHtml=$portal
loginAccountTitle=$title
doLogIn=$button
usernameOrEmail=$username
username=$username
password=$password
PROPS
done

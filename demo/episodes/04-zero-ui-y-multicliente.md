# Episodio 4 · Zero-UI y multicliente

> **Mensaje:** el portal es un canal más; la plataforma es su API. La misma operación, la misma identidad y las mismas reglas desde el terminal, desde cualquier agente o sin portal.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 5 min | Plataforma, arquitectura | marta, carlos | ✅ CLI · ⚠️ Codex y Gemini CLI | `platformctl` configurado; 🔑 para el asistente (opcional) |

**Límites:** el CLI y el asistente usan la misma API que el portal y tienen tests. Los adaptadores de Codex y Gemini CLI del repositorio apuntan a `localhost` y no se han ensayado contra AWS: hay que darles las URLs de `make info` (ver *Preparación*). Ensáyalos antes de grabar.

## La historia

Muchas plataformas son un portal con cosas detrás: si el portal cambia o se cae, la plataforma desaparece. Aquí todas las capacidades viven en una API, y el portal, el CLI y el servidor MCP son adaptadores finos. Eso permite cambiar de portal, trabajar sin portal o conectar cualquier agente sin rehacer nada.

```mermaid
flowchart LR
  cli["platformctl<br/>persona"] --> api
  ask["platformctl ask<br/>asistente en la plataforma"] --> api
  cc["Claude Code"] --> mcp["MCP de plataforma"]
  gem["Gemini CLI"] --> mcp
  cod["Codex"] --> mcp
  portal["Portal (opcional)"] --> api
  mcp --> api["API de plataforma<br/>misma identidad, mismas reglas"]
```

## Preparación

- `platformctl` con las variables de `make info` y `alias platformctl=platform/access/cli/platformctl.py`.
- Para el asistente (paso 4): acceso al modelo configurado (`make info`, sección *Platform agents*).
- Para Codex o Gemini CLI (paso 5), con las URLs reales en su configuración de usuario:
  - **Gemini CLI:** copia [`settings.json`](../../platform/ai/agent-tooling/clients/gemini-cli/settings.json) a `~/.gemini/settings.json` y sustituye `http://localhost:<puerto>` por `https://<host>:<puerto>` y el token del portal por el de `make info`. Arráncalo con `NODE_EXTRA_CA_CERTS=bootstrap/aws/.state/ca.pem`.
  - **Codex:** lo mismo con [`config.toml`](../../platform/ai/agent-tooling/clients/codex/config.toml) en `~/.codex/config.toml`, y el token de la persona en `PLATFORM_TOKEN` (`platformctl login --client codex` y `export PLATFORM_TOKEN="$(platformctl token --client codex)"`).

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | `platformctl login` como **marta** y `platformctl whoami` | «Sin portal. La misma identidad de Keycloak» | marta, checkout, roles |
| 2 | `platformctl overview` | «Lo mismo que la home del portal: mis entornos, servicios, aprobaciones y actividad» | Resumen con puntos de estado y la línea `↳` del siguiente paso |
| 3 | `platformctl request-environment payments pr-7 "No es mío" --size small --ttl 4` | «Mismas reglas: Marta no está en payments» | Denegado, con el mismo motivo que en el portal |
| 4 | `platformctl ask "¿cómo están mis entornos y qué hay pendiente de aprobar?"` y después `platformctl chat` con **«necesito un entorno pequeño para probar la PR 123, 4 horas»** | «Un asistente que vive en la plataforma: el terminal no tiene ninguna clave. Lee sin pedir permiso; para cambiar algo, pregunta» | En gris, las operaciones que consulta; antes del cambio, `Do it? [y/N]`. Responde `n` una vez y luego `y` |
| 5 | Repite el prompt del episodio 2 en **Gemini CLI** (o Codex) | «Otro agente, otro proveedor, la misma plataforma y las mismas reglas» | En el catálogo, el entorno figura pedido por `gemini-cli` (o `codex`) en nombre de marta |
| 6 | Cierra con la idea de `PORTAL=false` | «Si instalamos la plataforma sin portal, todo esto sigue funcionando: los Golden Paths, las aprobaciones y las propuestas de capacidades son de la API» | (Solo se cuenta: requiere reinstalar con `PORTAL=false make up`) |

## Evidencia que debe verse

- [ ] El mismo rechazo por equipo que en el portal, ahora en el terminal.
- [ ] El asistente pide confirmación antes de cambiar algo y respeta el «no».
- [ ] En la auditoría, lo confirmado en el asistente aparece a nombre de marta «via platform assistant».
- [ ] Un segundo cliente (Gemini CLI o Codex) identificado como tal en el catálogo.

## Para el vídeo

- Terminal a pantalla completa, letra grande.
- El momento `Do it? [y/N]` con un rótulo: «leer no pide permiso; cambiar, sí».

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| Error de certificado en `platformctl` | Falta `SSL_CERT_FILE` (la línea `export` de `make info`) |
| `ask` dice «no model access for its assistant» | Falta el acceso al modelo: [agents README, Model access](../../platform/capabilities/agents/README.md#model-access) |
| Gemini CLI no completa el login | Revisa las URLs de `authorizationUrl` y `tokenUrl` y la confianza en la CA |

## Qué hay debajo

[platformctl](../platformctl.md) · [API de plataforma](../../platform/capabilities/api) · [adaptadores de clientes](../../platform/ai/agent-tooling/README.md)

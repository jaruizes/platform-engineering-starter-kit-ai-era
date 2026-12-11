# Episodio 2 · Conectar Claude Code

> **Mensaje:** el agente actúa con la identidad de una persona, con sus equipos y nada más; no con un token genérico.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 5 min | Desarrollo, arquitectura, seguridad | marta (checkout) con Claude Code | ✅ | Claude Code instalado; CA de la demo de confianza |

## La historia

Marta ya usa Claude Code. Sin una plataforma, su agente crearía infraestructura con sus propias credenciales y a su manera, y nadie sabría qué hizo ni para quién. Aquí el agente se conecta a la plataforma, inicia sesión como Marta y consume los mismos Golden Paths que ella, con dos servidores MCP: uno para **actuar** y otro para leer **contexto**.

```mermaid
sequenceDiagram
  actor Marta
  participant CC as Claude Code
  participant KC as Keycloak
  participant MCP as MCP de plataforma (actuar)
  participant Portal as MCP del portal (contexto)
  Marta->>CC: /mcp
  CC->>KC: OAuth (cliente claude-code)
  Marta->>KC: inicia sesión como marta
  KC-->>CC: token: marta, equipo checkout, agente claude-code
  CC->>Portal: ¿cuántos entornos tiene checkout?
  CC->>MCP: request_environment (con el token)
  MCP-->>CC: creado, a nombre del agente para marta
```

## Preparación

- `make demo-reset`.
- Registra los servidores con los comandos que imprime `make info` (sección *Connect your agent*). Tienen esta forma:

  ```bash
  claude mcp add --scope local --transport http --client-id claude-code --callback-port 33418 \
    platform https://<host>:8081/mcp
  claude mcp add --scope local --transport http portal https://<host>:7007/api/mcp-actions/v1/context \
    --header "Authorization: Bearer <token del portal>"
  ```

  En el vídeo, **no muestres el token del portal**: registra los servidores antes de grabar y enseña solo `/mcp`.
- Arranca Claude Code en la raíz del repositorio para que cargue las skills de la plataforma: `NODE_EXTRA_CA_CERTS=bootstrap/aws/.state/ca.pem claude`.
- Portal abierto como **marta** en otra ventana, para ver aparecer lo que pide su agente.

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | `/mcp` en Claude Code y autentica `platform` | «El agente no tiene credenciales propias: me pide que inicie sesión» | Se abre Keycloak; entras como **marta**; `platform` y `portal` en verde |
| 2 | Prompt: **«¿Quién soy en la plataforma?»** | «La plataforma sabe quién está detrás del agente» | Herramienta `whoami`: marta, equipo checkout, cliente `claude-code` |
| 3 | Prompt: **«¿Qué Golden Paths ofrece nuestra plataforma?»** | «Descubre lo que hay, con sus parámetros y sus guardarraíles» | `list_golden_paths` con entornos, servicios, capacidades |
| 4 | Prompt: **«Necesito un entorno para probar las nuevas reglas de descuento del equipo checkout»** | «Antes de pedir, mira el contexto: cuántos entornos tiene el equipo y cuánto cuestan» | Llamadas al MCP del portal y después `request_environment` con tamaño `small` |
| 5 | En el portal, abre el entorno nuevo | «En el catálogo: lo pidió un agente, Claude Code, en nombre de Marta, cargado al equipo checkout» | Tarjeta **Golden Path request** con agente y *on behalf of* marta |

## Evidencia que debe verse

- [ ] El login de Keycloak de Marta lanzado desde el agente.
- [ ] `whoami` devuelve la persona y el agente.
- [ ] El agente consulta contexto antes de actuar.
- [ ] En el catálogo, el entorno figura como pedido por `claude-code` *on behalf of* marta.

## Para el vídeo

- Graba en pantalla partida: Claude Code a la izquierda y el portal a la derecha.
- El login de Keycloak es un buen momento para un rótulo: «el agente no tiene credenciales propias».

## Sin Claude Code

`make demo-agent` ejecuta un agente con guion (`ci-agent`, autónomo del equipo checkout, con credenciales de cliente) que hace las mismas llamadas por MCP. Sirve como plan B, pero no enseña el login como una persona.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| El agente no ve `platform` o `portal` | Comprueba `https://<host>:8081/healthz` y que Claude Code se arrancó con `NODE_EXTRA_CA_CERTS` |
| 401 o «Sign in» del servidor `platform` | Token caducado o Keycloak reiniciado: `/mcp` y autenticar otra vez |
| El agente no usa las skills | Arráncalo desde la raíz del repositorio (`.claude/skills`) |

## Qué hay debajo

[Servidor MCP de plataforma](../../platform/access/mcp) · [identidad](../../platform/access/identity/README.md) · [identidad y acceso](../../docs/identity-and-access.md) · [skills](../../platform/ai/agent-tooling/skills)

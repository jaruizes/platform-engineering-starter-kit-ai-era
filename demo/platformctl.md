# platformctl en la demo

`platformctl` es la plataforma desde el terminal, sin portal: habla con la misma API que el portal y el servidor MCP, con las mismas comprobaciones y la misma identidad. Solo necesita Python 3 (y PyYAML para `propose` con YAML). Referencia técnica: [`platform/access/cli`](../platform/access/cli/README.md).

Todos los ejemplos se ejecutan desde la raíz del repositorio. Para abreviar:

```bash
alias platformctl=platform/access/cli/platformctl.py
```

## Conectarse

En local no hace falta configurar nada. En AWS, `make info` imprime la línea `export PLATFORM_API_URL=... PLATFORM_ISSUER=... SSL_CERT_FILE=...` que hay que ejecutar antes.

```bash
platformctl login            # abre un enlace de Keycloak: entrar como una persona de users-and-teams.md
platformctl whoami           # quién soy para la plataforma: persona, equipos y roles
platformctl logout
```

Las personas, sus equipos y la contraseña: [usuarios y equipos](users-and-teams.md) o `make info`. Para cambiar de persona: `logout` y `login` otra vez.

## Comandos

| Para | Comando | Quién puede |
|---|---|---|
| Cómo está la plataforma ahora, para mis equipos: entornos, servicios, aprobaciones y actividad | `platformctl overview` (o `platformctl status`) | Cualquiera (platform-team ve todo) |
| Ver los Golden Paths y sus parámetros | `platformctl golden-paths` | Cualquiera |
| Pedir un entorno efímero | `platformctl request-environment checkout pr-123 "Probar la PR 123" --size small --ttl 8` | Miembros del equipo |
| Ver los entornos de mis equipos | `platformctl environments [--team checkout]` | Miembros del equipo |
| Borrar un entorno | `platformctl delete-environment pr-123` | Miembros del equipo |
| Crear un repositorio con un Golden Path | `platformctl create spring-service name=loyalty-points description="Loyalty points" owner=checkout module=points environment=pr-123` | Miembros del equipo propietario |
| Proponer una capacidad de plataforma | `platformctl propose my-capability.yaml` | platform-team |
| Ver peticiones de agentes pendientes | `platformctl approvals [--all]` | Miembros del equipo |
| Aprobar o rechazar una petición | `platformctl approve <id> --note "Prueba de carga"` · `platformctl reject <id> --note "Usa uno medium"` | Aprobadores del equipo, nunca sobre lo que pidió su propio agente |
| Ver los agentes de plataforma | `platformctl agents` | Cualquiera |
| Pedir trabajo a un agente | `platformctl agent run version-upgrade repository=legacy-orders-service` | Miembros del equipo propietario del repositorio |
| Proponer capacidades a partir de patrones | `platformctl agent run capability-proposer repositories=legacy-orders-service,shipments-service,notifications-service focus="..."` | platform-team |
| Seguir una tarea | `platformctl agent status version-upgrade-<task>` · `platformctl agent tasks`; o `agent run ... --wait`, que espera a la PR | Miembros del equipo |
| SBOM y vulnerabilidades de un servicio | `platformctl supply-chain notifications-service` | Miembros del equipo |
| Qué servicios usan una librería | `platformctl component commons-text [--version 1.9]` | Busca solo en los servicios de mis equipos |

## Guiones por escenario

**Recorrido por la plataforma** ([guía](guides/platform-tour.md)), como **sofia** (payments):

```bash
platformctl request-environment payments payments-dev "Test refunds" --size medium --ttl 48
platformctl request-environment checkout checkout-dev "Not mine"     # denegado: sofia no está en checkout
platformctl environments
```

Aprobaciones, como **carlos** (aprobador de checkout), después de que el agente de marta pida un entorno grande:

```bash
platformctl approvals
platformctl approve <id> --note "Prueba de carga de la semana"
```

**Agentes de plataforma y cadena de suministro** ([guía](guides/agents-and-supply-chain.md)), como **marta** (checkout):

```bash
platformctl agents
platformctl agent run version-upgrade repository=legacy-orders-service
platformctl agent status version-upgrade-<task>
platformctl agent run pr-review repository=legacy-orders-service pullRequest=1
platformctl agent run api-docs repository=shipments-service
platformctl agent run service-docs repository=notifications-service
platformctl supply-chain notifications-service
platformctl component commons-text
platformctl agent run vulnerability-fix repository=notifications-service
platformctl agent run pr-review repository=notifications-service pullRequest=1 focus=security
```

Como **luis** (payments), las mismas peticiones sobre repositorios de checkout se deniegan y quedan en la auditoría.

## Salida

En un terminal, `platformctl` usa colores, puntos de estado (verde: listo; amarillo: en curso o esperando a una persona; rojo: fallo o denegado), etiquetas de equipo y una línea `↳` con el siguiente paso. Sin terminal (o con `NO_COLOR=1`) sale el mismo texto sin colores; `PLATFORM_COLOR=always` los fuerza. Con `--json` (antes del comando) imprime la respuesta de la API tal cual, para scripts y agentes:

```bash
platformctl --json agent tasks
```

## Para agentes sin inicio de sesión OAuth (Codex)

Codex no tiene inicio de sesión OAuth propio para servidores MCP: se le da un token del cliente `codex`, en nombre de la persona.

```bash
platformctl login --client codex
export PLATFORM_TOKEN="$(platformctl token --client codex)"
```

## Variables

| Variable | Por defecto |
|---|---|
| `PLATFORM_API_URL` | `http://localhost:8083`; en AWS, `https://<host>:8083` (`make info`) |
| `PLATFORM_ISSUER` | `http://localhost:8180/realms/platform`; en AWS, `https://<host>:8180/realms/platform` |
| `SSL_CERT_FILE` | En AWS, la CA de la demo: `deploy/aws/.state/ca.pem` |
| `PLATFORM_TOKEN` | Un token que se usa en lugar del de `login` (automatización) |

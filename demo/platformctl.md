# platformctl en la demo

`platformctl` es la plataforma desde el terminal, sin portal: habla con la misma API que el portal y el servidor MCP, con las mismas comprobaciones y la misma identidad. Solo necesita Python 3 (y PyYAML para `propose` con YAML). Referencia técnica: [`platform/access/cli`](../platform/access/cli/README.md).

Todos los ejemplos se ejecutan desde la raíz del repositorio. Para abreviar:

```bash
alias platformctl=platform/access/cli/platformctl.py
```

## Conectarse

`make info` imprime la línea `export PLATFORM_API_URL=... PLATFORM_ISSUER=... SSL_CERT_FILE=...` que hay que ejecutar antes.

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
| Qué se cae si falla algo, y a quién llamar | `platformctl impact shop-kafka` | Cualquiera |
| Qué necesita una funcionalidad o un servicio | `platformctl needs "Seguir mi envío"` | Cualquiera |
| Qué puede estar fallando cuando algo da errores | `platformctl diagnose Comprar [--environment shop]` | Cualquiera; el estado en vivo, solo de los entornos que puedes ver |
| Buscar piezas del catálogo por lo que significan | `platformctl find "cobros con tarjeta"` | Cualquiera |
| El grafo de relaciones: qué tiene y dónde vive | `platformctl graph [--sync]` | Cualquiera |
| Preguntar o pedir algo con tus palabras | `platformctl ask "¿qué se rompe si cae legacy-orders-service?"` · `platformctl chat` | Cualquiera: el asistente puede lo mismo que tú, y pregunta antes de cambiar nada |

## Ejemplos por episodio

**Una persona pide lo que necesita** ([episodio 1](episodes/01-una-persona-pide-lo-que-necesita.md)), como **sofia** (payments):

```bash
platformctl request-environment payments payments-dev "Test refunds" --size medium --ttl 48
platformctl request-environment checkout checkout-dev "Not mine"     # denegado: sofia no está en checkout
platformctl environments
```

Aprobaciones ([episodio 3](episodes/03-guardarrailes-y-aprobacion-humana.md)), como **carlos** (aprobador de checkout), después de que el agente de marta pida un entorno grande:

```bash
platformctl approvals
platformctl approve <id> --note "Prueba de carga de la semana"
```

**Agentes de plataforma y cadena de suministro** (episodios [9](episodes/09-agentes-de-plataforma.md) y [10](episodes/10-cadena-de-suministro.md)), como **marta** (checkout):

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

**¿Qué se cae si falla X?** ([episodio 11](episodes/11-que-se-cae-si-falla.md)), como **marta** (checkout), con la tienda desplegada (`make shop-up`):

```bash
platformctl graph --sync
platformctl impact shop-kafka                # Comprar sigue; envíos y avisos se degradan
make shop-break PIECE=shop-payments-db
platformctl diagnose Comprar                 # causa probable: shop-payments-db (equipo payments)
make shop-fix PIECE=shop-payments-db
platformctl impact shop-shipments            # Seguir mi envío se degrada, no se cae (el BFF tiene plan B)
platformctl needs "Seguir mi envío"
platformctl find "cobros con tarjeta"
platformctl ask "¿qué servicios dejan de recibir eventos si cae Kafka y de quién son?"
```

Como **luis** (payments), las mismas peticiones sobre repositorios de checkout se deniegan y quedan en la auditoría.

## El asistente: la plataforma en conversación

`platformctl ask "…"` responde una pregunta y `platformctl chat` abre una conversación (`/new` empieza otra, `/exit` o Ctrl-D sale). Contesta en el idioma en el que escribes.

```bash
platformctl ask "¿cómo están mis entornos y qué hay pendiente de aprobar?"
platformctl ask "¿qué se rompe si cae shop-inventory y de quién es cada cosa?"
platformctl ask "necesito un entorno pequeño para probar la PR 123, 4 horas"
platformctl ask "¿qué vulnerabilidades críticas tiene notifications-service? arréglalas"
platformctl ask "¿cómo tiene que ser la arquitectura de un servicio Spring nuevo?"
platformctl chat
```

- **El modelo se ejecuta en la plataforma**, como los agentes y con el mismo acceso al modelo (el secreto `platform-agents-model`). El terminal solo envía la conversación y pinta la respuesta según llega; no tiene ninguna clave.
- **Sus herramientas son las operaciones de la plataforma** (las mismas del portal, la CLI y el servidor MCP) con tu identidad: no puede ver ni hacer nada que tú no puedas. Además lee el catálogo (de quién es cada componente y qué depende de qué) y los estándares de ingeniería.
- **Leer no pide permiso; cambiar, sí.** Cada cambio que propone (pedir o borrar un entorno, desplegar, crear un repositorio, pedir una capacidad, lanzar un agente) se muestra tal cual y solo se hace si respondes `y` (también vale `s`). `--yes` dice que sí a todo; con `--json` nunca se hace ningún cambio.
- **Auditoría:** lo que confirmas queda a tu nombre con «via platform assistant».
- **Aprobaciones:** el asistente nunca aprueba ni rechaza; te dice el comando (`platformctl approve <id>`).
- En gris salen las operaciones que consulta; al final, el modelo, los tokens y el coste estimado de la respuesta.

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
| `PLATFORM_API_URL` | `https://<host>:8083` (`make info`) |
| `PLATFORM_ISSUER` | `https://<host>:8180/realms/platform` |
| `SSL_CERT_FILE` | La CA de la demo: `bootstrap/aws/.state/ca.pem` |
| `PLATFORM_TOKEN` | Un token que se usa en lugar del de `login` (automatización) |

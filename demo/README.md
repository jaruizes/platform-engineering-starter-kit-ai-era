# Demo

Todo lo que se enseña de la plataforma está aquí: las guías de cada escenario, las especificaciones que se dan a los agentes, los datos, los repositorios de ejemplo, las personas con las que se inicia sesión y el uso del CLI. La plataforma en sí está en [`platform/`](../platform) y su despliegue en [`deploy/`](../deploy).

## Antes de empezar

```bash
make up            # una vez: la plataforma en local (o make aws-up en AWS)
make info          # dónde abrir cada cosa, con quién entrar y con qué contraseña
make demo-reset    # antes de cada demo: estado limpio
```

`make info` repite el resumen del final de `make up`: URLs, personas por equipo con su contraseña, cómo conectar Claude Code y `platformctl`, cuentas de administración y si los agentes de plataforma tienen acceso al modelo.

## Escenarios

| Escenario | Qué se enseña | Guía |
|---|---|---|
| Recorrido por la plataforma | Una persona y un agente consumen los mismos Golden Paths con los mismos guardarraíles; aprobaciones, métricas, estándares y nuevas capacidades | [guides/platform-tour.md](guides/platform-tour.md) (inglés) |
| Retail Sales Insights | De una spec de producto a una aplicación desplegada (Spec 01) y a su acceso conversacional Zero-UI (Spec 02) | [guides/retail-sales-insights.md](guides/retail-sales-insights.md) y el [runbook del presentador](guides/retail-sales-insights-runbook.md) |
| Agentes de plataforma y cadena de suministro | Actualización de versiones, revisión de PR, documentación de APIs, SBOM, vulnerabilidades, remediación y revisión OWASP | [guides/agents-and-supply-chain.md](guides/agents-and-supply-chain.md) |
| ¿Qué se cae si falla X? | Una tienda con web, BFF, cinco servicios y Kafka; la plataforma dice qué funcionalidades se caen o se degradan si falla una pieza, y qué está fallando cuando una funcionalidad da errores, desde el CLI, Claude Code y el portal. Se rompen piezas en vivo | [guides/what-breaks-if.md](guides/what-breaks-if.md) |
| Servicio Spring con quality gate | Un agente implementa una spec con el Golden Path y el pipeline aplica las mismas puertas de calidad que a una persona | [guides/quality-gated-spring.md](guides/quality-gated-spring.md) (inglés) |

## Qué hay en cada carpeta

| Ruta | Contenido |
|---|---|
| [`users-and-teams.md`](users-and-teams.md) | Personas, equipos y roles de la demo, y la matriz de pruebas de identidad y aprobaciones |
| [`platformctl.md`](platformctl.md) | Uso del CLI `platformctl`, con ejemplos de cada comando para la demo |
| [`guides/`](guides) | Guías del presentador de cada escenario |
| [`specs/`](specs) | Especificaciones de producto (SDD) que se entregan al agente: Retail Sales Insights 01 y 02, `discount-service`, `loyalty-points` |
| [`data/`](data) | Datos deterministas de Retail Sales Insights (SQL, CSV y operaciones permitidas para Spec 02) con los valores esperados |
| [`repositories/`](repositories) | Repositorios de ejemplo que `make up` publica en Gitea para los agentes de plataforma: `legacy-orders-service`, `shipments-service`, `notifications-service` |
| [`shop/`](shop) | La tienda del escenario "¿Qué se cae si falla X?": 8 repositorios que `make shop-up` publica en Gitea, y su entorno |
| [`scripts/`](scripts) | `reset.sh` (lo que hace `make demo-reset`), `quality-gated-spring-e2e.sh` (`make demo-spring-e2e`) y `shop.sh` (`make shop-up`, `shop-break`, `shop-fix`...) |
| [`manifests/`](manifests) | Recursos que aplica `make demo-developer` (entorno y servicio del acto 1 del recorrido) |
| [`tests/`](tests) | Comprobaciones de los datos de Retail y de las plantillas de los Golden Paths (parte de `make test`) |

## Qué se entrega al agente

Solo la spec que toca y, si hace falta, sus datos. Las guías son para quien presenta: lo que se quiere ver es cómo el agente descubre la plataforma (servidores MCP, catálogo, Golden Paths, estándares y skills) sin que nadie le diga paso a paso qué hacer.

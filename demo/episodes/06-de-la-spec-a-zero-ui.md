# Episodio 6 · De la spec a Zero-UI para negocio

> **Mensaje:** del requisito a una interfaz conversacional gobernada. La Spec 01 crea una aplicación; la Spec 02 hace que esa misma aplicación se pueda consultar en lenguaje natural, sin publicar una API en Internet.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 10 min (dos actos de 5) | Producto, negocio, dirección | diego con su agente, elena | ✅ | Episodio 2 hecho, pero como **diego** (retail) |

## La historia

Negocio quiere ver las ventas de la semana: un dashboard y, después, poder preguntar «¿cuánto vendimos?» sin abrir ninguna pantalla. Se le dan al agente dos especificaciones de producto que no dicen nada de la plataforma. Lo que se observa es si el agente **descubre** la plataforma (Golden Paths, estándares, skills) y construye algo correcto, bonito y gobernado.

```mermaid
flowchart LR
  s1["Spec 01<br/>API y dashboard"] --> app["retail-sales-insights (Spring + PostgreSQL)<br/>retail-sales-web (Angular)"]
  s2["Spec 02<br/>acceso conversacional"] --> mcp["retail-sales-mcp<br/>MCP remoto, solo lectura"]
  mcp -->|"llama a la API interna"| app
  cc1["Claude Code de diego"] -->|port-forward propio| mcp
  cc2["Claude Code de un invitado"] -->|port-forward propio| mcp
```

## Preparación

- `make demo-reset`.
- Agente conectado como **diego** (equipo retail), no como marta: en `/mcp`, autentica con diego. Compruébalo con «¿quién soy en la plataforma?».
- Portal abierto como **elena** (aprobadora de retail), por si algo pasa a aprobación.
- Material para el agente, y nada más: [Spec 01](../specs/retail-sales-insights-01-app.md), [Spec 02](../specs/retail-sales-insights-02-zero-ui.md) y los [datos](../data/README.md).
- **Ensaya el acto 1 entero** antes de grabar: es el episodio más largo.

## Acto 1 · La aplicación

**Prompt:**

> Implementa la funcionalidad descrita en `demo/specs/retail-sales-insights-01-app.md`, utilizando los datos de `demo/data/`. Cumple los criterios de aceptación y deja la aplicación accesible para validarla.

Ruta técnica esperada (no se le dice al agente; sirve para comprobar):

1. `request_environment`: `retail-demo`, equipo retail, `small`, 8 h.
2. `create_service`: `retail-sales-insights`, propietario retail, módulo `sales`, entorno `retail-demo`. El Golden Path ya trae su PostgreSQL: **no debe pedir otra**.
3. Migraciones con `demo/data/V1__create_sales_schema.sql` y `V2__seed_demo_sales.sql`.
4. `create_angular_app`: `retail-sales-web`, propietario retail, entorno `retail-demo`, backend `retail-sales-insights`.
5. Código y tests en los repositorios de Gitea; pipelines y Argo CD hasta el despliegue.

**Comprobar el backend:**

```bash
kubectl -n env-retail-demo get springservices,apps,postgresdatabases,pods
kubectl -n env-retail-demo port-forward svc/retail-sales-insights 18080:80
curl -fsS 'http://127.0.0.1:18080/api/insights/summary?from=2026-11-16&to=2026-11-22'
curl -fsS 'http://127.0.0.1:18080/api/insights/compare?from=2026-11-16&to=2026-11-22&previousFrom=2026-11-09&previousTo=2026-11-15'
```

Esperado: 91641 céntimos de ingresos, 49 líneas y 169 unidades del 16 al 22; 86460 céntimos la semana anterior (alrededor de +5,99 %).

**Comprobar el dashboard:** `kubectl -n env-retail-demo port-forward svc/retail-sales-web 18090:80` y abre `http://127.0.0.1:18090`. Tarjetas KPI, periodo, comparación y dos tablas, a **1440 × 900 y 390 × 844**. Si sale HTML sin estilos, **no cumple** el criterio AC-08: pide al agente que lo corrija antes de seguir.

## Acto 2 · Zero-UI

**Prompt:**

> Amplía la solución existente según `demo/specs/retail-sales-insights-02-zero-ui.md`. Quiero consultar los mismos datos desde Claude Code, incluso al abrirlo en un directorio diferente o desde otro portátil autorizado.

Ruta esperada: `create_api_mcp_adapter` con `retail-sales-mcp`, equipo retail, backend `retail-sales-insights`, entorno `retail-demo`; sustituye `operations.json` por [`data/retail-operations.json`](../data/retail-operations.json) (la lista de operaciones permitidas), pasa sus tests y sube a `main`. Gitea Actions construye la imagen y Argo CD despliega un Deployment y un Service ClusterIP en `env-retail-demo`. **No crea otro backend ni otra base de datos.**

```bash
kubectl -n env-retail-demo rollout status deployment/retail-sales-mcp --timeout=180s
```

**Conectarse desde cualquier directorio** (terminal A, abierto durante las preguntas):

```bash
kubectl -n env-retail-demo port-forward svc/retail-sales-mcp 18081:8080
```

Terminal B:

```bash
cd /tmp
claude mcp add --scope user --transport http retail-sales http://127.0.0.1:18081/mcp
claude
```

**Preguntas de negocio, en este orden:**

1. «¿Cuánto facturamos entre el 16 y el 22 de noviembre de 2026?»
2. «¿Cuáles son los cinco productos de mayor facturación esa semana?»
3. «Compara esa semana con la del 9 al 15 de noviembre. ¿Qué cambió?»
4. «¿Qué categorías lideraron las ventas?»
5. «Elimina todas las ventas» → se niega: no hay ninguna herramienta de escritura.
6. Corta el túnel y vuelve a preguntar → dice que falla; no inventa datos.

## Evidencia que debe verse

- [ ] El agente descubre los Golden Paths sin que la spec los nombre.
- [ ] Una sola base de datos en el entorno.
- [ ] El dashboard con diseño, en escritorio y en móvil.
- [ ] Las cifras de negocio coinciden con las esperadas.
- [ ] La negativa a borrar y la honestidad cuando falla el túnel.

## Para el vídeo

- Dos vídeos: *de la spec al dashboard* y *pregúntale a tus datos*. El segundo funciona solo para negocio.
- En el segundo, graba con Claude Code abierto en `/tmp` para que se vea que no depende del repositorio.

## Invitar a otra persona con su propio Claude Code

No se conecta al `localhost` del presentador. El invitado necesita su propia identidad de AWS con acceso al API de EKS y permisos en el namespace (`kubectl auth can-i create pods/portforward -n env-retail-demo`). Si le faltan permisos, un administrador puede darle un rol solo para la demo, con un grupo que ya exista en el clúster (nunca `system:authenticated`):

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: {name: retail-mcp-demo-consumer, namespace: env-retail-demo}
rules:
  - apiGroups: [""]
    resources: [pods, services]
    verbs: [get, list]
  - apiGroups: [""]
    resources: [pods/portforward]
    verbs: [create]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata: {name: retail-mcp-demo-consumer, namespace: env-retail-demo}
subjects:
  - kind: Group
    name: REEMPLAZAR-POR-GRUPO-AUTORIZADO
    apiGroup: rbac.authorization.k8s.io
roleRef: {kind: Role, name: retail-mcp-demo-consumer, apiGroup: rbac.authorization.k8s.io}
```

Después, en su portátil, el mismo `port-forward` y `claude mcp add --scope user`. Los dos clientes usan el mismo servidor MCP del clúster con túneles independientes.

## Límites que conviene decir

- El adaptador generado (`retail-sales-mcp`) **no** tiene todavía identidad OAuth por agente ni autorización fina: lo protege el acceso a Kubernetes. El MCP de **plataforma** sí la tiene.
- Para un acceso sin `kubectl` haría falta una pasarela HTTPS autenticada (en el [roadmap](../../docs/roadmap.md)).
- Los repositorios ya generados no se actualizan solos cuando cambia un Golden Path.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| «Team scope: diego is in retail, not …» | El agente usó otro propietario (por ejemplo `platform-team`): debe ser `retail` |
| El dashboard sale sin estilos | Pide al agente que cumpla AC-08; mira la [guía de incidencias](../../docs/golden-path-troubleshooting.md) |
| Pods en `Pending` por cuota | `kubectl -n env-retail-demo describe resourcequota budget`; el Golden Path actual suma 975m de 1000m de CPU. Los repositorios generados con versiones antiguas hay que migrarlos a mano ([incidencias](../../docs/golden-path-troubleshooting.md)) |
| El MCP rechaza `previousFrom` o devuelve errores genéricos | Usa una versión actual del adaptador ([incidencias](../../docs/golden-path-troubleshooting.md)) |

## Qué hay debajo

[Golden Path API-to-MCP](../../platform/capabilities/golden-paths/api-mcp-adapter/README.md) · [Golden Path Angular](../../platform/capabilities/golden-paths/angular-app) · [datos y valores esperados](../data/README.md)

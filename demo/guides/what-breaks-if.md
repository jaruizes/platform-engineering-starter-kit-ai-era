# ¿Qué se cae si falla X?

Guía del presentador para el escenario del **grafo de relaciones**: una tienda
online de verdad (una web, un BFF, cinco servicios, cinco bases de datos y un
Kafka) y una plataforma que sabe cómo se relaciona todo, porque cada
repositorio lo declara en su `catalog-info.yaml`. Con eso responde, desde
cualquier canal, a tres preguntas:

- **¿Qué se cae si falla X?** Qué funcionalidades de negocio se caen, cuáles
  solo se degradan, qué piezas se ven afectadas (con la cadena que lo explica)
  y a qué equipos hay que llamar.
- **¿Qué necesita esta funcionalidad?** Todo lo que hay detrás de "Comprar",
  y qué le pasaría si cada pieza fallase.
- **La funcionalidad X da errores, ¿qué puede estar fallando?** Las piezas
  que necesita, ordenadas con su estado en vivo en el entorno: la causa
  probable primero y, separadas, las que solo fallan como consecuencia.

Las respuestas salen del mismo sitio para todos: la API de la plataforma
(capa cognitiva, [`platform/cognitive/relation-graph`](../../platform/cognitive/relation-graph)),
que guarda el grafo en **FalkorDB**. Se ven igual en `platformctl`, en Claude
Code (servidor MCP de la plataforma), en el asistente (`platformctl ask`) y en
el portal (tarjeta "What breaks if this fails" de cada componente).

## La tienda

```text
                    ┌────────────┐
   navegador ─────► │  shop-web  │  Angular (Comprar · Seguir mi envío · Mis avisos)
                    └─────┬──────┘
                          │ /api
                    ┌─────▼──────┐
                    │  shop-bff  │  sin base de datos
                    └─┬───┬───┬──┘
        productos     │   │   │  seguimiento (con plan B)      avisos
   ┌──────────────────┘   │   └──────────────┐ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐
   │                ┌─────▼──────┐     ┌─────▼────────┐        ┌───────▼──────────┐
   │                │ shop-orders│     │shop-shipments│        │shop-notifications│
   │                └─┬───┬───┬──┘     └──────▲───┬───┘        └───────▲──────────┘
   │     reserva stock│   │   │outbox         │   │ outbox             │
┌──▼───────────┐ ┌────▼─┐ │   └──► order-paid ┴───┼───────────────────►│
│shop-inventory│ │ pago │ │                       └─► shipment-dispatched
└──────────────┘ └──────┘ │                  (Kafka shop-kafka: capacidad Message broker)
          shop-payments ◄─┘
```

| Repositorio | Qué es | Equipo |
|---|---|---|
| [`shop-web`](../shop/shop-web) | Web Angular: comprar, seguir el envío y ver los avisos. Si algo falla, enseña la cadena de piezas que falla | checkout |
| [`shop-bff`](../shop/shop-bff) | BFF de la web, sin base de datos. Si `shop-shipments` falla, enseña el pedido sin su envío (plan B) | checkout |
| [`shop-orders`](../shop/shop-orders) | Pedidos: reserva stock y cobra en síncrono; anuncia `order-paid` en Kafka por un *outbox* | checkout |
| [`shop-inventory`](../shop/shop-inventory) | Productos y stock | retail |
| [`shop-payments`](../shop/shop-payments) | Cobros con tarjeta (las que acaban en 0000 se rechazan) | payments |
| [`shop-shipments`](../shop/shop-shipments) | Envía los pedidos pagados y anuncia `shipment-dispatched` | checkout |
| [`shop-notifications`](../shop/shop-notifications) | Avisos al cliente a partir de los dos eventos | checkout |
| [`shop`](../shop/shop) | El sistema: las tres funcionalidades de negocio (Comprar, Seguir mi envío, Recibir avisos) y su Kafka (`deploy/message-broker.yaml`) | checkout |

Todos se crearon con los Golden Paths de la plataforma (Spring service y
Angular app) y siguen sus estándares (backend v2 hexagonal, ArchUnit en cada
build). Cada uno declara en su `catalog-info.yaml` lo que necesita y la
plataforma deduce el resto:

| En el catálogo | Qué entiende el grafo |
|---|---|
| `dependsOn` de una funcionalidad (`spec.type: feature`) | Las piezas que la sirven |
| `consumesApis` de una API REST | Llamada síncrona: si cae, cae quien llama |
| `dependsOn` de un `Resource` | Su base de datos: si cae, cae el servicio |
| `consumesApis` / `providesApis` de una API `asyncapi` | Eventos: si cae quien los publica, quien los consume sigue respondiendo pero sin datos nuevos (degradado) |
| Anotación `platform.starterkit.dev/message-broker` en el evento | El Kafka que lo transporta |
| Anotación `platform.starterkit.dev/publishing: outbox` | El servicio publica con *outbox*: si Kafka cae, sigue funcionando y sus eventos esperan |
| Anotación `platform.starterkit.dev/optional-dependencies` | Tiene plan B para esa dependencia: si cae, se degrada en vez de caerse |

## Preparación (una vez, antes de la demo)

```bash
make up            # la plataforma, si no está
make shop-up       # entorno shop (large, 72 h) y los 8 repositorios de la tienda en Gitea
```

`make shop-up` crea el entorno `shop` del equipo checkout, le da un
presupuesto aprobado de cinco bases de datos (el guardarraíl GR-2 de
`postgres-database` permite dos; el equipo de plataforma aprueba más con la
etiqueta `platform.starterkit.dev/database-budget` del namespace) y publica
los repositorios. A partir de ahí trabaja la plataforma como con cualquier
servicio: el pipeline de cada repositorio construye y valida su imagen
(Gitea Actions, unos minutos cada uno) y Argo CD aplica su `deploy/`: el
Kafka y las bases de datos primero, cada servicio cuando su imagen está.

```bash
make shop-status             # hasta ver todo a 1/1
platformctl graph --sync     # el grafo lee ya los repositorios nuevos (si no, lo hace solo en un minuto)
make shop-open               # la web en http://localhost:4200 (déjalo abierto en otra terminal)
make graph-ui                # opcional: el navegador de FalkorDB en http://localhost:3001
```

Haz una compra de prueba en la web (con la tarjeta que trae puesta) y mira
"Seguir mi envío" y "Mis avisos": el envío y los dos avisos llegan en un par
de segundos, por Kafka.

Recursos: el entorno `shop` es `large` (8 CPU y 16 GiB de cuota). En local,
con `make up` funcionando, la tienda añade unos 5 GiB de memoria en uso.

## Guion

Entra con **marta** (checkout) en `platformctl login` y en el portal. Todas
las preguntas funcionan igual en los tres canales; elige el que mejor luzca
en cada momento.

### 1. La pregunta en frío: ¿qué se cae si falla Kafka?

Sin romper nada todavía:

```bash
platformctl impact shop-kafka
```

En Claude Code, con el servidor MCP de la plataforma conectado: *"¿Qué se cae
si falla el Kafka de la tienda?"* (usa la herramienta `what_breaks_if`). En
el portal: la página de `shop-kafka`, tarjeta "What breaks if this fails".

Qué responde, y por qué es lo interesante:

| Funcionalidad | Si cae `shop-kafka` | Por qué |
|---|---|---|
| Comprar | **Sigue funcionando** | `shop-orders` publica con *outbox*: los pedidos se pagan y sus eventos esperan |
| Seguir mi envío | Degradada | `shop-shipments` no recibe pedidos nuevos: no salen envíos hasta que vuelva |
| Recibir avisos | Degradada | `shop-notifications` no recibe eventos nuevos |

Y las piezas: `shop-orders` *buffered* (sus eventos esperan en su outbox),
`shop-shipments` y `shop-notifications` degradadas, con la cadena que lo
explica y el equipo al que llamar (checkout).

### 2. Romperlo de verdad

```bash
make shop-break PIECE=shop-kafka
```

En la web: **compra**. Funciona. En "Seguir mi envío" el pedido sale pagado
pero "aún no ha salido del almacén", y en "Mis avisos" no hay nada nuevo. Es
exactamente lo que la plataforma había dicho. En los logs de `shop-orders`
se ve el *outbox* esperando (`Kafka is not available; 1 events wait in the outbox`).

```bash
make shop-fix PIECE=shop-kafka
```

En segundos el envío aparece y llegan los dos avisos: nada se ha perdido.

### 3. Una funcionalidad da errores: ¿qué está fallando?

```bash
make shop-break PIECE=shop-payments-db
```

En la web, comprar falla y la web enseña la cadena que le devuelve el BFF:
`shop-orders → shop-payments → shop-payments-db`, con la pregunta que hay
que hacer a la plataforma. Hazla:

```bash
platformctl diagnose Comprar
```

O en Claude Code: *"Comprar da errores, ¿qué puede estar fallando?"*
(herramienta `diagnose`). La plataforma recorre todo lo que necesita Comprar,
mira su estado en vivo en `env-shop` y responde: **causa probable
`shop-payments-db`** (está caída y no depende de nada caído), del equipo
**payments**, con su runbook. `shop-payments` aparece como funcionando: su
proceso está vivo, el problema está debajo. Después:

```bash
platformctl impact shop-payments-db   # qué más se lleva por delante: solo Comprar
make shop-fix PIECE=shop-payments-db
```

### 4. Caerse no es lo mismo que degradarse

```bash
platformctl impact shop-shipments
make shop-break PIECE=shop-shipments
```

La plataforma dice que **Seguir mi envío se degrada, no se cae**: el BFF
tiene plan B (anotación `optional-dependencies`) y enseña el pedido sin su
envío. En la web se ve igual: el pedido, y "ahora no podemos decirte dónde
está el envío", con la pieza que falla. Comprar sigue funcionando. Compara
con `platformctl impact shop-orders`: sin pedidos, Comprar **y** Seguir mi
envío se caen.

```bash
make shop-fix PIECE=shop-shipments
```

### 5. Preguntas con tus palabras

```bash
platformctl find "cobros con tarjeta"          # shop-payments, por lo que significa
platformctl needs "Seguir mi envío"            # todo lo que hay detrás, y qué pasaría si cada pieza cae
platformctl ask "¿qué servicios dejan de recibir eventos si cae Kafka y de quién son?"
platformctl ask "voy a parar la base de datos de inventario 10 minutos, ¿a quién aviso?"
```

`find` busca en el texto del catálogo (descripciones, etiquetas, títulos) y,
si la plataforma tiene un modelo de embeddings (`EMBEDDINGS_API_KEY`),
también por significado. El asistente usa las mismas herramientas que el
servidor MCP.

### 6. El grafo por dentro (opcional)

`make graph-ui` abre el navegador de FalkorDB (conectar a `localhost:6379`,
grafo `platform`). Consultas que lucen:

```cypher
// Todo lo que necesita Comprar, a cualquier profundidad
MATCH p = (:Node {name: 'feature-comprar'})-[:NEEDS*1..6]->(n) RETURN p

// Quién depende de Kafka
MATCH p = (n)-[:NEEDS*1..4]->(:Node {name: 'shop-kafka'}) RETURN p
```

## Después de la demo

```bash
make shop-fix              # todas las piezas arriba
make shop-down             # borra los repositorios (Argo CD borra lo desplegado) y el entorno
```

El entorno caduca solo a las 72 horas.

## Si algo no sale

| Síntoma | Qué mirar |
|---|---|
| `platformctl impact` no conoce `shop-…` | El grafo aún no ha leído los repositorios: `platformctl graph --sync`. `platformctl graph` dice dónde vive (FalkorDB o memoria) y cuántas piezas tiene |
| Un servicio no arranca | `get_service_status` por MCP (o `platformctl overview`): pipeline, Argo CD y logs |
| `diagnose` dice "no live data" | La API de la plataforma no puede leer `env-shop` con tu identidad: entra como alguien de checkout |
| La base de datos número 3 se rechaza con `[GR-2]` | Falta la etiqueta de presupuesto en `env-shop`: vuelve a lanzar `make shop-up` |
| `shop-break` no tumba la pieza | Comprueba que el recurso compuesto está pausado (`crossplane.io/paused`) y la réplica a 0: `make shop-status` |

## Qué está probado y qué no

- Los seis servicios pasan `./mvnw verify` (tests, reglas de arquitectura
  ArchUnit y arranque con PostgreSQL en Testcontainers) y la web pasa lint,
  tests y build.
- La tienda se ha probado entera fuera del clúster (los seis servicios con
  PostgreSQL y Kafka 4.1.1 en contenedores): compra, envío y avisos por
  Kafka; Kafka caído (se compra, los eventos esperan en el outbox y llegan al
  volver), un servicio caído, una base de datos caída (cadena
  `shop-orders → shop-payments → shop-payments-db`) y `shop-shipments` caído
  (seguimiento degradado).
- Las respuestas del grafo para la tienda están en los tests de
  `platform/cognitive/relation-graph` (en memoria y en FalkorDB).
- **No se ha ejecutado todavía en un clúster** (`make up` + `make shop-up`):
  los pipelines, Argo CD, la capacidad Message broker en Kubernetes y
  `shop-break`/`shop-fix` están sin probar ahí. Ensáyalo antes de la demo.

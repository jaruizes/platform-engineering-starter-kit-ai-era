# Episodio 11 · ¿Qué se cae si falla X?

> **Mensaje:** el catálogo convertido en conocimiento operativo. La plataforma sabe qué funcionalidades de negocio se caen, cuáles solo se degradan y a quién llamar, porque cada repositorio declara lo que necesita.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 8 min | Dirección, operaciones, arquitectura | marta (checkout) | ✅ ⚠️ | `make shop-up` hecho con antelación (20–30 min); cuatro nodos (lo que crea `make up` por defecto) |

**Límites:** la tienda y las respuestas del grafo están probadas fuera del clúster (servicios con PostgreSQL y Kafka en contenedores, y tests del grafo), pero **la tienda completa no se ha ejecutado todavía en el clúster**: pipelines, Argo CD, la capacidad Message broker y `shop-break`/`shop-fix`. Ensáyala entera antes de grabar.

## La historia

Un martes a las once algo falla y nadie sabe qué impacto tiene: ¿se puede comprar?, ¿a quién llamamos? La respuesta suele estar repartida entre la cabeza de tres personas. Aquí la plataforma la da desde cualquier canal, y la demo lo demuestra rompiendo piezas de verdad en una tienda online.

```mermaid
flowchart TB
  web["shop-web<br/>Angular"] -->|/api| bff["shop-bff<br/>sin base de datos"]
  bff --> orders["shop-orders"]
  bff --> inv["shop-inventory"]
  bff -.plan B.-> ship["shop-shipments"]
  bff --> notif["shop-notifications"]
  orders -->|reserva stock| inv
  orders -->|cobra| pay["shop-payments"]
  orders -->|"order-paid (outbox)"| kafka[("shop-kafka")]
  kafka --> ship
  kafka --> notif
  ship -->|shipment-dispatched| kafka
  orders --- odb[("orders-db")]
  inv --- idb[("inventory-db")]
  pay --- pdb[("payments-db")]
  ship --- sdb[("shipments-db")]
  notif --- ndb[("notifications-db")]
```

Tres funcionalidades de negocio: **Comprar**, **Seguir mi envío** y **Recibir avisos**. Los equipos: checkout (casi todo), retail (`shop-inventory`) y payments (`shop-payments`). El detalle de cada repositorio está en [`shop/`](../shop/README.md).

## Preparación

```bash
make shop-up                  # entorno shop (large, 72 h) y los 8 repositorios en Gitea
make shop-status              # hasta ver todo 1/1 (los pipelines tardan unos minutos cada uno)
platformctl graph --sync      # el grafo lee ya los repositorios nuevos
make shop-open                # la web en http://localhost:4200 (déjalo en otra terminal)
```

- Haz una compra de prueba y mira *Seguir mi envío* y *Mis avisos*: el envío y los dos avisos llegan en un par de segundos, por Kafka.
- `platformctl login` como **marta**, y el portal con su sesión.

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Sin romper nada: `platformctl impact shop-kafka` (o en Claude Code: **«¿Qué se cae si falla el Kafka de la tienda?»**, o la tarjeta *What breaks if this fails* de `shop-kafka` en el portal) | «Antes de romperlo, le pregunto a la plataforma» | **Comprar sigue funcionando** (los pedidos usan *outbox*); *Seguir mi envío* y *Recibir avisos*, **degradadas**; equipo checkout |
| 2 | `make shop-break PIECE=shop-kafka` y compra en la web | «Ahora lo rompo de verdad» | Se compra; el pedido está pagado pero «aún no ha salido del almacén»; sin avisos nuevos. En los logs de `shop-orders`: eventos esperando en el outbox |
| 3 | `make shop-fix PIECE=shop-kafka` | «Vuelve Kafka y no se ha perdido nada» | El envío y los avisos aparecen en segundos |
| 4 | `make shop-break PIECE=shop-payments-db` y compra | «Otro fallo. Ahora la web da errores» | Comprar falla; la web enseña la cadena `shop-orders → shop-payments → shop-payments-db` |
| 5 | `platformctl diagnose Comprar` (o **«Comprar da errores, ¿qué puede estar fallando?»**) | «La plataforma mira el estado en vivo de todo lo que necesita Comprar» | **Causa probable: `shop-payments-db`**, equipo payments, con su runbook; `shop-payments` vivo, el problema está debajo |
| 6 | `platformctl impact shop-payments-db` y `make shop-fix PIECE=shop-payments-db` | «¿Qué más se lleva por delante? Solo Comprar» | El impacto acotado |
| 7 | `platformctl impact shop-shipments`, `make shop-break PIECE=shop-shipments` | «Caerse no es lo mismo que degradarse: el BFF tiene plan B» | *Seguir mi envío* degradado, no caído: el pedido sin su envío. Compara con `platformctl impact shop-orders` |
| 8 | `platformctl ask "voy a parar la base de datos de inventario 10 minutos, ¿a quién aviso?"` (🔑) | «Y con mis palabras» | Funcionalidades afectadas y equipos |

Después: `make shop-fix` (todo arriba).

**Más preguntas que lucen:** `platformctl needs "Seguir mi envío"`, `platformctl find "cobros con tarjeta"`. **El grafo por dentro:** `make graph-ui` abre el navegador de FalkorDB en `http://localhost:3001` (conectar a `localhost:6379`, grafo `platform`).

## Evidencia que debe verse

- [ ] La predicción del paso 1 coincide exactamente con lo que pasa en el paso 2.
- [ ] La causa probable señalada sin mirar logs, con su equipo.
- [ ] La diferencia entre caído y degradado.
- [ ] La misma respuesta en el CLI, en Claude Code y en el portal (al menos dos canales).

## Para el vídeo

- Pantalla partida: la web de la tienda y el terminal.
- Es el mejor episodio para la versión *Pitch*: los pasos 1–3 funcionan solos en 3 minutos.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| `platformctl impact` no conoce `shop-…` | `platformctl graph --sync` |
| Un servicio no arranca | `get_service_status` por MCP o `platformctl overview`: pipeline, Argo CD y logs |
| `diagnose` dice «no live data» | Entra como alguien de checkout |
| La tercera base de datos se rechaza con `[GR-2]` | Falta el presupuesto aprobado en el namespace: vuelve a lanzar `make shop-up` |
| Alguna base de datos en `Pending` | Faltan nodos: la tienda necesita los cuatro nodos por defecto |

Al terminar: `make shop-down` borra los repositorios (Argo CD borra lo desplegado) y el entorno. Si no, caduca a las 72 horas.

## Qué hay debajo

[Grafo de relaciones](../../platform/cognitive/relation-graph/README.md) · [la tienda](../shop/README.md) · [capacidad Message broker](../../platform/capabilities/infrastructure/message-broker)

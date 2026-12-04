# Tienda de la demo

Una tienda online pequeña pero de verdad para el escenario
[¿Qué se cae si falla X?](../guides/what-breaks-if.md): una web Angular, un
BFF, cinco servicios Spring Boot (cada uno con su PostgreSQL) y un Kafka. Cada
carpeta es un repositorio que `make shop-up` publica en el servidor Git
(organización `platform`); sus pipelines construyen las imágenes y Argo CD
los despliega en el entorno `shop`.

| Repositorio | Qué es |
|---|---|
| [`shop`](shop) | El sistema: funcionalidades de negocio (Comprar, Seguir mi envío, Recibir avisos) y su Kafka |
| [`shop-web`](shop-web) | Web Angular |
| [`shop-bff`](shop-bff) | BFF de la web |
| [`shop-orders`](shop-orders) | Pedidos (publica `order-paid`) |
| [`shop-inventory`](shop-inventory) | Productos y stock |
| [`shop-payments`](shop-payments) | Cobros |
| [`shop-shipments`](shop-shipments) | Envíos (consume `order-paid`, publica `shipment-dispatched`) |
| [`shop-notifications`](shop-notifications) | Avisos (consume los dos eventos) |

Se crearon con los Golden Paths de la plataforma (Spring service y Angular
app). [`environment.yaml`](environment.yaml) es su entorno.

Para probarla en un portátil sin la plataforma: `./mvnw verify` en cada
servicio y `npm install && npm test && npm run build` en `shop-web`.

Tarda unos 20-30 minutos en estar entera: cada servicio aparece cuando su
pipeline (Maven, tests, Sonar, Jib) escribe la imagen. En AWS necesita un
nodo más que la plataforma: `NODE_COUNT=3 make aws-up` antes de
`make shop-up`. Con dos nodos, alguna base de datos se queda en `Pending`.

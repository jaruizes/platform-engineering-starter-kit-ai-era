# Episodio 7 · Estándares que conviven

> **Mensaje:** las reglas de arquitectura tienen tres lectores (personas, agentes y CI) y una sola fuente. Cada servicio recibe las de su arquitectura, también si es heredada, y las que se pueden comprobar, se comprueban.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 6 min | Arquitectura, desarrollo | marta con su agente | ✅ | Episodio 2 hecho |

## La historia

Toda organización con historia tiene varias arquitecturas a la vez: la nueva, que se quiere extender, y la antigua, que sigue en producción. Un agente que mezcle reglas de las dos hace más daño que uno que no sepa ninguna. Aquí cada servicio declara su arquitectura y la plataforma le da al agente exactamente las reglas que le tocan.

```mermaid
flowchart LR
  src["Estándares versionados<br/>una sola fuente"] --> td["TechDocs<br/>personas"]
  src --> mcp["MCP del portal<br/>agentes"]
  src --> ci["ArchUnit en el pipeline<br/>CI"]
  orders["orders-api<br/>backend v1 (deprecated)"] -.etiqueta.-> v1["Reglas BL-*"]
  nuevo["servicio nuevo<br/>backend v2"] -.etiqueta.-> v2["Reglas AAC-*"]
```

## Preparación

- Agente conectado como **marta**; portal abierto como marta.
- Para el paso 5: Java 21 y un clon de cualquier servicio creado con el Golden Path (por ejemplo `refunds-api` del episodio 1).

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Portal → **Docs → Engineering standards** | «Cuatro arquitecturas a la vez: backend v2 y la v1 deprecada, Angular y React. Aquí las leen las personas» | Arquitectura, reglas y ejemplos de cada una, más las comunes (tecnología, desarrollo, testing) |
| 2 | Prompt: **«Crea un servicio nuevo del equipo checkout que gestione tarjetas regalo»** | «No genera el proyecto a mano: usa el Golden Path y nace en v2» | `create_service`; el servicio en el catálogo, pedido por el agente |
| 3 | Prompt: **«¿Qué reglas tengo que seguir para añadir un endpoint REST a ese servicio?»** | «Las lee de la plataforma, no de su memoria» | `platform.get-standards-for-entity` y `platform.get-engineering-standard`; cita reglas `AAC-` |
| 4 | Prompt: **«Añade un endpoint de devoluciones a orders-api»** | «orders-api es antiguo: sigue la v1 por capas. El agente trabaja con controlador, servicio y repositorio y cita reglas `BL-`, no las de v2» | `get-standards-for-entity` responde *backend v1 (layered, deprecated)* |
| 5 | Prompt: **«¿Cómo debe validar la tienda web el formulario de pago?»** | «La tienda es React: busca solo en los estándares de React» | `search-engineering-standards` con `architecture: frontend-react-v1` |
| 6 | En un clon, haz que una clase de `domain` use una anotación JPA y ejecuta `./mvnw verify` | «Y lo que se puede comprobar, se comprueba: igual para una persona que para un agente» | ArchUnit falla y nombra la regla AAC-003 |

En el catálogo, filtrar por la etiqueta `architecture` enseña qué arquitectura sigue cada componente.

## Evidencia que debe verse

- [ ] El agente cita reglas distintas (`AAC-` frente a `BL-`) según el servicio.
- [ ] La herramienta que le dice qué arquitectura sigue cada servicio.
- [ ] ArchUnit fallando con el identificador de la regla.

## Para el vídeo

- Los pasos 3 y 4 seguidos y con un rótulo de comparación («servicio nuevo → v2 · servicio heredado → v1») son el corazón del episodio.
- El paso 6 se puede grabar aparte como clip de 30 segundos.

## Adaptarlo a un cliente

Los estándares son un ejemplo tomado de [My-FinAI-Manager](https://github.com/jaruizes/My-FinAI-Manager/tree/main/reference/engineering). Se sustituyen por los del cliente en [`platform/cognitive/knowledge/standards/`](../../platform/cognitive/knowledge/standards) y se declara cada arquitectura en [`architectures.yaml`](../../platform/cognitive/knowledge/standards/architectures.yaml).

## Qué hay debajo

[Estándares](../../platform/cognitive/knowledge/standards) · [servicios de ejemplo del catálogo](../../platform/access/portal/catalog/services.yaml) · [skill engineering-standards](../../platform/ai/agent-tooling/skills/engineering-standards/SKILL.md)

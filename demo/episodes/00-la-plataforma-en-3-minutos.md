# Episodio 0 · La plataforma en 3 minutos

> **Mensaje:** una plataforma para personas **y** agentes, no otro portal.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 3 min | Cualquiera; abre todas las versiones | marta (portal) | ✅ | Plataforma levantada |

## La historia

Con la IA, más personas y más agentes producen más software, más rápido. Sin una plataforma, cada equipo y cada agente resuelve a su manera la infraestructura, la seguridad y la entrega, y nadie sabe qué se ha creado, quién lo ha hecho ni cuánto cuesta. Este kit es una plataforma pensada desde el principio para dos tipos de consumidores: personas y agentes.

```mermaid
flowchart LR
  person["Personas"] --> portal["Portal"] & cli["CLI"]
  agent["Agentes de IA"] --> mcp["Servidor MCP"]
  portal & cli & mcp --> api["API de plataforma<br/>identidad · Golden Paths · aprobaciones"]
  api --> run["Kubernetes en AWS<br/>con guardarraíles"]
```

## Preparación

- `make demo-reset` y, para que el portal no esté vacío, deja creado un entorno de cada tipo: uno pedido por una persona (episodio 1) y otro por un agente (episodio 2).
- Sesión iniciada como **marta** en `https://<host>:7007`.

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Abre la **home** del portal | «Esta es la plataforma de un equipo de desarrollo. Lo primero que ves es lo tuyo: tus entornos, lo que espera tu decisión y la actividad en vivo» | *Your environments*, *Waiting for your decision*, *Live activity* |
| 2 | Señala la tarjeta **Connect your agent** | «Y aquí está lo diferente: la misma plataforma se conecta a Claude Code, Codex o Gemini CLI» | Las tres pestañas con su configuración |
| 3 | Abre **Self Service** | «Lo que la plataforma ofrece: entornos, servicios Spring, aplicaciones Angular, bases de datos, Kafka, agentes. Las tarjetas *coming soon* son lo próximo, y lo decimos tal cual» | Categorías de Self Service con sus tarjetas |
| 4 | Abre la página **AI Platform** | «Lo que han pedido las personas y lo que han pedido los agentes, lo que han parado los guardarraíles y lo que espera a una persona» | *Environments requested by agents*, *Caught by guardrails*, *Waiting for a human* |
| 5 | Abre **Docs → Engineering standards** | «Las reglas de la casa, que leen las personas aquí y los agentes por MCP» | Las cuatro arquitecturas |
| 6 | Cierra con la consola en `https://<host>:8080` | «Todo esto también es una API: el portal es solo uno de los canales» | La consola de solo lectura |

## Evidencia que debe verse

- [ ] Una persona y un agente aparecen como solicitantes en la actividad o en *AI Platform*.
- [ ] La tarjeta *Connect your agent* con los tres clientes.
- [ ] Las tarjetas *coming soon* (honestidad: lo que no está, se dice).

## Para el vídeo

- Es el único episodio sin acción: graba con el cursor tranquilo y rótulos sobre cada zona.
- Puede servir de cabecera para cualquier versión de la demo.

## Qué hay debajo

[Arquitectura lógica](../../docs/logical-architecture.md) · [Estado actual](../../docs/current-state.md)

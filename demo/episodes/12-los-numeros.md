# Episodio 12 · Los números

> **Mensaje:** las métricas de siempre siguen valiendo, y la era de la IA añade una pregunta: ¿el trabajo de los agentes está gobernado y crea valor?

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 4 min | Dirección, plataforma | ana (platform-team: ve todos los equipos) | ⚠️ parcial | Haber hecho antes los episodios 1–3 (o varias peticiones de personas y agentes) |

**Límites:** el coste es una **estimación** por tamaño de entorno (definida en la composición), no un coste medido. Todavía no hay AI gateway (coste por modelo, por agente y cuotas por equipo), ni OpenCost, ni trazas de las acciones de los agentes en un sistema de observabilidad. Dilo así: es lo que viene en el [roadmap](../../docs/roadmap.md). No prometas lo que no se ve.

## La historia

Dirección pregunta tres cosas: qué se ha creado, quién lo ha hecho (¿una persona o un agente?, ¿para qué equipo?) y cuánto cuesta. Sin plataforma, nadie lo sabe. Aquí cada petición lleva su solicitante y su equipo, y la plataforma lo agrega.

```mermaid
flowchart LR
  req["Cada petición<br/>quién · para quién · equipo"] --> k8s["Anotaciones y eventos<br/>en Kubernetes"]
  k8s --> page["Página AI Platform"]
  k8s --> console["Consola"]
  k8s --> prom["/metrics<br/>formato Prometheus"]
```

## Preparación

- Que haya actividad: peticiones de personas y de agentes, alguna rechazada y alguna aprobada (episodios 1–3, o `make demo-agent`).
- Portal con la sesión de **ana**.

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Portal → **AI Platform** | «Qué parte de lo que se pide lo piden agentes, y si pasan los guardarraíles a la primera» | *Environments requested by agents*, *Agent requests passing guardrails first time*, *Agent requests caught by policy* |
| 2 | Bloque de aprobaciones | «Lo que espera a una persona y quién aprobó qué» | *Waiting for a human*, aprobaciones con agente, persona y aprobador |
| 3 | **Estimated cost per team (EUR/day)** | «El coste estimado por equipo y la parte que viene de los agentes. Hoy es una estimación por tamaño; el coste medido llega con el AI gateway y OpenCost» | Coste por equipo |
| 4 | Catálogo filtrado por tipo **AiResource**, y **APIs** | «El gobierno de la IA también está en el catálogo: las reglas que siguen los agentes, enlazadas a la política que las aplica, las skills y los servidores MCP» | Reglas, skills y los dos servidores MCP |
| 5 | `https://<host>:8080/metrics` | «Y todo en formato Prometheus, para el sistema de métricas que ya tengáis» | Métricas `platform_*`, coste por equipo incluido |

**Frase de cierre de la serie:** *autonomía para los agentes, control para la organización.*

## Evidencia que debe verse

- [ ] Peticiones de personas y de agentes separadas.
- [ ] Rechazos por política contados como valor, no como error.
- [ ] Coste por equipo, presentado como estimación.
- [ ] Las reglas de los agentes como entidades del catálogo.

## Para el vídeo

- Corto y con rótulos sobre cada cifra.
- Úsalo como cierre de las versiones *Pitch* y *Gobierno*.
- Cuando exista el AI gateway, este es el primer vídeo que hay que regrabar.

## Qué hay debajo

[Consola y métricas](../../platform/capabilities/api/platform_api/console.py) · [coste por tamaño en la composición](../../platform/capabilities/infrastructure/environments/composition.yaml) · [roadmap](../../docs/roadmap.md)

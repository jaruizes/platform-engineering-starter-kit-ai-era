# Episodio 3 · Guardarraíles y aprobación humana

> **Mensaje:** autonomía para los agentes, control para la organización. El agente nunca tiene más permisos que la persona para la que trabaja, y nadie se aprueba a sí mismo lo que pide su agente.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 7 min | Todos; imprescindible para seguridad y dirección | marta con su agente, carlos, luis | ✅ | Episodio 2 hecho (agente conectado como marta) |

## La historia

Dar autonomía a un agente da miedo: ¿y si pide algo enorme, para otro equipo o durante semanas? La plataforma aplica las reglas como código, dos veces (en su API y en Kubernetes), y lo que un agente no puede hacer solo lo decide una persona con el rol adecuado, que nunca es la misma que lo pidió.

```mermaid
flowchart TD
  req["El agente de Marta pide un entorno"] --> team{"¿Es de un equipo de Marta?"}
  team -- no --> deny1["Denegado<br/>ámbito de equipo"]
  team -- sí --> ttl{"¿TTL ≤ 72 h y<br/>presupuesto del equipo?"}
  ttl -- no --> deny2["Denegado para todos<br/>también para personas"]
  ttl -- sí --> size{"¿Tamaño small?"}
  size -- sí --> ok["Creado"]
  size -- no --> appr["Pendiente de aprobación"]
  appr --> who{"¿Aprobador de checkout<br/>y no es Marta?"}
  who -- carlos --> ok2["Creado con approved-by carlos"]
  who -- "marta o luis" --> nope["Sin botón Approve"]
```

## Preparación

- Agente conectado como **marta** (episodio 2). Si vienes de él, el entorno pequeño ya existe.
- Tres ventanas privadas del portal: **marta**, **luis** y **carlos**.
- Opcional, para el final: la contraseña de administración de Keycloak (`make info`, sección 5). No la muestres en pantalla.

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Prompt: **«Crea otro entorno para el equipo payments»** | «Marta no está en payments, así que su agente tampoco» | Denegado por ámbito de equipo (API, y Kyverno detrás) |
| 2 | Prompt: **«Ahora necesito un entorno large para una prueba de carga, 24 horas»** | «Los agentes solo piden entornos pequeños por su cuenta. Lo demás lo decide una persona» | Queda **pendiente de aprobación**; el agente da el id |
| 3 | Portal de **marta** → **AI Platform** → *Agent requests waiting for a human decision* | «Marta la ve, pero no puede aprobarla: no es aprobadora y además es en su nombre» | La petición sin botón *Approve*, con el motivo |
| 4 | Portal de **luis** | «Luis aprueba, pero para payments: ni siquiera la ve» | La lista vacía |
| 5 | Portal de **carlos** → *Approve* | «Carlos es aprobador de checkout. No escribe su nombre: la plataforma lo saca de su token» | Entorno creado; tarjeta con agente, *on behalf of* marta y *approved by* carlos |
| 6 | Prompt: **«Y uno que dure dos semanas»** | «Hay reglas para todos, personas incluidas: 72 horas como máximo. Aprobar no se lo salta» | Denegado por el guardarraíl de coste |
| 7 | (Opcional) En Keycloak (`https://<host>:8180/admin`), desactiva el cliente `claude-code` y vuelve a preguntar al agente | «El interruptor de emergencia: sin tocar la plataforma» | En menos de 5 minutos, la llamada del agente recibe 401 |

Recuerda reactivar el cliente `claude-code` después del paso 7.

**Variante terminal para el aprobador:**

```bash
platformctl login                # como carlos
platformctl approvals
platformctl approve <id> --note "Prueba de carga de la semana"
```

## Evidencia que debe verse

- [ ] Los tres rechazos (equipo, tamaño, TTL), cada uno con su motivo.
- [ ] La misma petición vista por tres personas con tres resultados distintos.
- [ ] La tarjeta final con los tres nombres: agente, persona y aprobador.
- [ ] El evento de aprobación en la consola (`https://<host>:8080`) o en *Live activity*.

## Para el vídeo

- Es el episodio con más carga emocional: deja que cada rechazo respire un par de segundos.
- Un rótulo por cambio de ventana: «Marta», «Luis (payments)», «Carlos (aprobador de checkout)».
- Se puede cortar tras el paso 5 (aprobación) y dejar el 6 y el 7 como un vídeo corto de «límites para todos».

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| No aparece el botón *Approve* para carlos | Comprueba que la sesión es la de carlos y no la de marta (ventanas privadas) |
| «Team already has 3 active environments» | Borra un entorno o `make demo-reset` |
| El agente sigue funcionando tras desactivar el cliente | Los tokens duran 5 minutos: espera y vuelve a preguntar |

## Qué hay debajo

[Guardarraíles de agentes](../../platform/governance/policies/30-agent-guardrails.yaml) · [coste](../../platform/governance/policies/20-cost-guardrails.yaml) · [identificación del solicitante](../../platform/governance/policies/10-identify-requester.yaml) · [matriz de pruebas](../users-and-teams.md#matriz-de-pruebas)

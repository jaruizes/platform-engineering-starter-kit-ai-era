# Episodio 1 · Una persona pide lo que necesita

> **Mensaje:** Golden Paths, no golden cages. La persona dice *qué* necesita; la plataforma se encarga del *cómo*.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 6 min | Desarrollo, plataforma | sofia (payments) | ✅ | Plataforma levantada |

## La historia

Sofía tiene que probar un cambio en las devoluciones. Antes abría un ticket y esperaba días a que alguien le creara un namespace con sus cuotas, permisos y etiquetas de coste. Ahora lo pide ella, en minutos, sin saber nada de Kubernetes, y lo que obtiene ya cumple las reglas de la organización.

```mermaid
sequenceDiagram
  actor Sofia as Sofía (payments)
  participant Portal
  participant API as API de plataforma
  participant K8s as Kubernetes + Crossplane
  participant Git as Gitea + Argo CD
  Sofia->>Portal: entorno payments-dev, medium, 48 h
  Portal->>API: con el token de Sofía
  API->>K8s: Environment (equipo payments)
  K8s-->>Sofia: namespace con cuota, permisos y caducidad
  Sofia->>Portal: servicio Spring refunds-api
  Portal->>API: Golden Path spring-service
  API->>Git: repositorio con estándares y pipeline
  Git->>K8s: imagen y despliegue en env-payments-dev
```

## Preparación

- `make demo-reset`.
- Ventana privada con la sesión de **sofia** en `https://<host>:7007`.

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | **Self Service → Ephemeral environment**: nombre `payments-dev`, equipo *Checkout*, un propósito, tamaño *medium*, 48 h | «Primero, por error, lo pido para otro equipo» | **Denegado**: Sofía no está en checkout |
| 2 | Repite con equipo *Payments* | «Solo digo equipo, propósito, tamaño y cuánto tiempo. Ni namespaces, ni cuotas, ni permisos» | El entorno se crea en segundos |
| 3 | Abre el entorno en el catálogo | «Tiene presupuesto de CPU y memoria, acceso para su equipo, fecha de caducidad y un coste estimado» | Tarjeta **Golden Path request**: *requested by* sofia, humana, equipo payments, coste por día |
| 4 | **Self Service → Spring service**: `refunds-api`, propietario *Payments*, entorno `payments-dev` | «Ahora un servicio. Nace siguiendo los estándares de la casa desde el primer commit» | El formulario termina con enlaces al repositorio y al catálogo |
| 5 | Abre el repositorio en Gitea (`https://<host>:3000/platform/refunds-api`) | «Estructura hexagonal, reglas de arquitectura, `AGENTS.md` y su pipeline» | Carpetas `domain`, `business`, `infrastructure`; `.gitea/workflows` |
| 6 | Espera al pipeline (acelerado) y abre la pestaña **Kubernetes** del servicio | «El pipeline lo construye y lo valida, y Argo CD lo despliega en su entorno» | Pods en marcha con sondas de salud, límites y etiquetas de propietario |

**Variante terminal** (misma API, misma identidad):

```bash
platformctl login        # como sofia
platformctl request-environment payments payments-dev "Probar devoluciones" --size medium --ttl 48
platformctl request-environment checkout checkout-dev "No es mío"    # denegado
platformctl environments
```

## Evidencia que debe verse

- [ ] El rechazo por equipo, con su motivo.
- [ ] *Requested by* sofia, tipo humano, en la tarjeta del entorno.
- [ ] El coste estimado y la caducidad del entorno.
- [ ] El repositorio con la estructura de los estándares y su pipeline en verde.
- [ ] Los pods del servicio en el entorno.

## Para el vídeo

- Acelera el pipeline y la sincronización de Argo CD (unos minutos).
- Se puede cortar en dos vídeos: *entorno* (pasos 1–3) y *servicio* (pasos 4–6).

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| El portal vuelve a pedir login | Keycloak no guarda sesiones al reiniciar: inicia sesión otra vez |
| «Team already has 3 active environments» | Es el guardarraíl de presupuesto: `make demo-reset` |
| «The repository with the same name already exists» | Otro nombre, o `make demo-reset` |
| El servicio no aparece en el catálogo | Se descubre desde Gitea cada 15 segundos: espera o comprueba el repositorio |

## Qué hay debajo

[`Environment`](../../platform/capabilities/infrastructure/environments) y [`SpringService`](../../platform/capabilities/golden-paths/spring-service) (Crossplane v2) · [guardarraíl de coste](../../platform/governance/policies/20-cost-guardrails.yaml) · [pertenencia a equipo](../../platform/governance/policies/40-team-membership.yaml) · [entrega](../../platform/capabilities/delivery)

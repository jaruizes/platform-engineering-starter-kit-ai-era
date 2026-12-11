# Episodio 9 · Agentes de plataforma

> **Mensaje:** además de servir a los agentes de las personas, la plataforma ejecuta los suyos: con identidad propia, sin acceso al clúster y siempre acabando en una pull request o una revisión que decide una persona.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 10 min (tres clips) | Desarrollo, plataforma, dirección | marta, carlos, ana, luis | ✅ 🔑 | Acceso al modelo; pipelines de `main` de los repositorios de ejemplo terminados |

## La historia

Hay trabajo que nadie quiere hacer y que se acumula: actualizar un servicio antiguo, documentar APIs, revisar pull requests. La plataforma ofrece agentes que lo hacen sobre los repositorios de un equipo, pero con reglas: cada uno tiene su cuenta de Git, solo puede abrir una PR o comentar, y quien decide es una persona del equipo.

```mermaid
sequenceDiagram
  actor Marta
  participant API as API de plataforma
  participant Job as Job del agente<br/>(namespace platform-agents)
  participant Git as Gitea
  actor Carlos
  Marta->>API: version-upgrade sobre legacy-orders-service
  API->>API: ¿el repositorio es de un equipo de Marta?
  API->>Job: un Job por tarea, cuenta agent-version-upgrade
  Job->>Git: rama y pull request (no puede fusionar)
  Git->>Git: el pipeline de la PR compila, prueba y escanea
  Marta->>API: pr-review sobre esa PR
  API->>Job: cuenta agent-pr-review (solo comenta)
  Job->>Git: revisión con comentarios
  Carlos->>Git: decide y fusiona
```

## Preparación

- Acceso al modelo comprobado en `make info` (sección *Platform agents*).
- `make demo-reset` deja los repositorios de ejemplo como al principio. Después, **espera a que terminen los pipelines de `main`** de `legacy-orders-service`, `shipments-service` y `notifications-service` en Gitea: la primera vez Trivy descarga su base de datos.
- `platformctl login` como **marta** y `platformctl agents`: deben aparecer `version-upgrade`, `api-docs`, `service-docs`, `pr-review`, `vulnerability-fix` y `capability-proposer`.
- **Ensaya cada tarea con modelo antes de grabar**: el tiempo y el coste por tarea varían.

Los repositorios de ejemplo están en [`repositories/`](../repositories).

## Guion

### Clip 1 · Modernizar un servicio heredado (4 min)

`legacy-orders-service` es Spring Boot 2.7 sobre Java 11: `javax.*`, `WebSecurityConfigurerAdapter`, springfox, JUnit 4 y librerías antiguas. Compila y pasa sus tests.

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Portal (marta): *Self Service → AI agents for your repositories → Component Version Upgrader*, repositorio `legacy-orders-service`, objetivo vacío (los estándares: Java 21 y Spring Boot 3.5) | «Le pido el trabajo a la plataforma, no a mi agente» | El formulario espera y enlaza la PR |
| 2 | `kubectl -n platform-agents get jobs` y, en Gitea, el autor de la rama | «Corre como un Job, con su propia cuenta de Git, no con la de Marta» | Job y autor `agent-version-upgrade` |
| 3 | Abre la PR | «Versiones antes y después, y los cambios agrupados por motivo. No puede hacer push a main ni fusionar» | Tabla de versiones; coste y turnos al pie |
| 4 | Log del pipeline de la PR, paso *Supply chain gate* | «La prueba objetiva no es lo que dice el modelo: el pipeline compara con main» | «fixes N, adds M» |

Variante CLI: `platformctl agent run version-upgrade repository=legacy-orders-service` y `platformctl agent status version-upgrade-<task>`.

### Clip 2 · Un agente revisa a otro agente (3 min)

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 5 | `platformctl agent run pr-review repository=legacy-orders-service pullRequest=1` | «Ahora otro agente revisa esa PR contra los estándares» | Revisión de `agent-pr-review` con comentarios `blocking` o `suggestion` |
| 6 | Señala que no hay aprobación del agente | «Nunca aprueba: su cuenta ni siquiera puede escribir código. Decide Carlos» | Solo comentarios y un resumen para quien decide |

### Clip 3 · Documentación que vive donde debe (3 min)

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 7 | `platformctl agent run api-docs repository=shipments-service` | «Un servicio con API REST y eventos Kafka, y sin documentación» | PR con `openapi.yaml`, `asyncapi.yaml`, guía y entidades `API` del catálogo |
| 8 | `platformctl agent run service-docs repository=notifications-service` | «Y la documentación del servicio en el portal» | PR con `mkdocs.yml` y `docs/`; `architecture.md` **enlaza** a los estándares en vez de copiarlos; la etiqueta de arquitectura deducida y marcada como deducción |
| 9 | Fusiona la PR del paso 8 y abre **Docs** en el portal | «Lo común vive una vez; cada repositorio documenta lo suyo» | El servicio aparece en *Service documentation* en menos de un minuto |

### Extra · La plataforma aprende de los equipos (como ana)

```bash
platformctl agent run capability-proposer \
  repositories=legacy-orders-service,shipments-service,notifications-service \
  focus="Integraciones o infraestructura que varios servicios montan a mano"
```

Abre una PR en el **repositorio de la plataforma** con propuestas de `capability.yaml`, con la evidencia de cada caso. Como marta, se deniega: lee código de varios equipos. Enlaza con el [episodio 8](08-nueva-capacidad.md).

**Control de identidad:** como **luis** (payments), cualquier agente sobre repositorios de checkout se deniega y queda en la auditoría.

## Evidencia que debe verse

- [ ] El Job en `platform-agents` y la cuenta propia del agente en Gitea.
- [ ] Ninguna PR fusionada ni aprobada por un agente.
- [ ] El pipeline de la PR como prueba independiente del modelo.
- [ ] El coste de la tarea al pie de la PR.
- [ ] La denegación a luis.

## Para el vídeo

- Tres clips independientes; el 1 y el 2 funcionan mejor seguidos.
- Acelera la espera de la tarea; muestra a velocidad normal la PR terminada.
- Una actualización mayor puede no compilar a la primera: si pasa, enséñalo como lo que es, una propuesta que decide una persona.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| La tarea falla con «no model access» | Falta el secreto `platform-agents-model`: [agents README, Model access](../../platform/capabilities/agents/README.md#model-access) |
| La PR de actualización no compila | Es una propuesta: pide otra pasada o corrige a mano. No la fusiones en directo sin haberla probado |
| La pestaña Docs no muestra el sitio | La PR no está fusionada o su `mkdocs.yml` no es válido; mira el log del portal |

## Qué hay debajo

[Agentes de plataforma](../../platform/capabilities/agents/README.md) · [runner](../../platform/capabilities/agents/runner) · [repositorios de ejemplo](../repositories)

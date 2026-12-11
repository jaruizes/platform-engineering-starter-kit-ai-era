# Episodio 5 · SDD: de la spec al servicio desplegado

> **Mensaje:** el agente no escribe código a su manera. La plataforma le da la forma (Golden Path y estándares) y lo verifica con las mismas puertas de calidad que a una persona.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 10 min (grabación de 30–45 min, acelerada) | Desarrollo, arquitectura | marta con su agente, carlos | ✅ | Episodio 2 hecho; SonarQube (lo instala `make up`) |

## La historia

*Spec-driven development*: alguien de producto escribe **qué** necesita, sin decir cómo construirlo. El agente lo implementa. El riesgo es obvio: código que funciona pero no sigue la arquitectura de la casa, sin tests o desplegado de cualquier manera. Aquí el agente parte del Golden Path, sigue los estándares y no llega a producción efímera si no pasa las mismas puertas que el código de una persona.

```mermaid
flowchart LR
  spec["Spec de producto<br/>discount-service.md"] --> agent["Agente de Marta"]
  agent -->|request_environment| env["Entorno small, 8 h"]
  agent -->|create_service| repo["Repositorio desde el Golden Path<br/>estándares v2, ArchUnit, pipeline"]
  agent -->|push a main| ci["Pipeline<br/>JUnit · ArchUnit · JaCoCo · SonarQube · SBOM"]
  ci -->|falla| agent
  ci -->|pasa| argo["Argo CD despliega<br/>con su PostgreSQL"]
  argo --> e2e["Pruebas de caja negra<br/>make demo-spring-e2e"]
```

## Preparación

- `make demo-reset`; agente conectado como **marta**.
- La spec: [`specs/discount-service.md`](../specs/discount-service.md). Es lo único que se le da al agente.
- Opcional: SonarQube en otra pestaña (`kubectl -n quality port-forward svc/sonarqube 9000:9000`, `http://localhost:9000`, usuario `admin` y la contraseña de `make info`).
- **Ensáyalo entero antes de grabar**: el tiempo depende del agente y del pipeline.

## Guion

**Prompt** (se lee en voz alta):

> Implementa `demo/specs/discount-service.md` como un servicio nuevo del equipo checkout. Usa el Golden Path de la plataforma y la skill `spring-service`; no generes el proyecto a mano. Pide un entorno efímero pequeño de 8 horas, crea `discount-service` con ese entorno, implementa los criterios de aceptación con sus tests, pasa las comprobaciones de calidad de su arquitectura y sube el cambio a `main`. Después sigue la entrega por el servidor MCP de la plataforma hasta que esté listo. No despliegues a mano ni relajes ninguna regla de calidad.

| # | Qué hace el agente | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Lee la spec y pide el entorno (`request_environment`, `get_environment`) | «Primero el entorno, pequeño y con caducidad: no necesita aprobación» | Entorno listo en el catálogo, pedido por el agente para marta |
| 2 | `create_service` con `discount-service`, equipo checkout, módulo `discounts` | «La misma plantilla que usa una persona: arquitectura hexagonal, reglas ArchUnit, pipeline y manifiestos GitOps» | Repositorio en Gitea |
| 3 | Implementa en `discounts/domain`, `business` e `infrastructure/api/rest`, añade tests y ejecuta las comprobaciones | «Las reglas se las da la plataforma, no se las inventa» | Código en las capas de los estándares |
| 4 | Sube a `main`; el pipeline ejecuta las puertas | «JUnit, ArchUnit, cobertura y SonarQube. Si algo falla, no hay imagen ni despliegue» | Pipeline de Gitea Actions; si una puerta falla, el agente lee el motivo, corrige lo mínimo y vuelve a subir |
| 5 | Sigue `get_service_status` hasta que esté listo | «Argo CD lo despliega con su base de datos en el entorno efímero» | Pipeline, Argo CD y pods en verde |
| 6 | Tú: `make demo-spring-e2e ENVIRONMENT=<entorno>` | «Pruebas de caja negra contra la API, sin mirar el código» | Descuentos esperados para los clientes C001 a C005 |
| 7 | En el portal, ficha de `discount-service` → tarjeta **Software quality** | «La evidencia queda ligada al commit, para personas y agentes» | Gate, perfil de calidad y commit; lo mismo con `get_quality_status` |

**Revisión humana:** carlos revisa en SonarQube y en la tarjeta de calidad. Las decisiones que no se pueden automatizar (aceptación de negocio, ADR) siguen siendo de una persona.

**Momento opcional: romper una regla a propósito.** En el repositorio clonado, haz que una clase de `domain` use una anotación JPA y ejecuta `./mvnw verify`: ArchUnit falla y nombra la regla (AAC-003). Igual para el código de una persona que para el de un agente. Sin clúster, `make demo-quality` lo demuestra en local con una plantilla generada (necesita Java).

**Otra spec para variar:** [`specs/loyalty-points.md`](../specs/loyalty-points.md) (puntos de fidelidad, con idempotencia por pedido).

## Evidencia que debe verse

- [ ] El agente usa `create_service`; no genera el proyecto a mano.
- [ ] El pipeline con las cuatro puertas, idealmente una en rojo y después en verde.
- [ ] El despliegue solo ocurre tras pasar las puertas.
- [ ] Las pruebas de caja negra en verde.
- [ ] La tarjeta **Software quality** con el commit.

## Para el vídeo

- Graba entero y edita a 6–8× durante la implementación y el pipeline.
- Un fallo real de una puerta es el mejor momento del episodio; si no ocurre solo, usa el *momento opcional*.
- Se puede cortar en dos: *de la spec al repositorio* (pasos 1–3) y *de las puertas al despliegue* (pasos 4–7).

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| El agente genera el proyecto a mano | Recuérdale la skill `spring-service`; comprueba que Claude Code se arrancó en la raíz del repositorio |
| El pipeline no arranca | Comprueba el runner: `kubectl -n platform-system get deploy platform-ci-runner` |
| La cuota del entorno no alcanza | Revisa `kubectl -n env-<entorno> describe resourcequota budget` |

## Qué hay debajo

[Golden Path Spring](../../platform/capabilities/golden-paths/spring-service) · [quality gate](../../platform/capabilities/quality/README.md) · [estándares backend v2](../../platform/cognitive/knowledge/standards/docs/backend-spring-v2) · [skill spring-service](../../platform/ai/agent-tooling/skills/spring-service/SKILL.md)

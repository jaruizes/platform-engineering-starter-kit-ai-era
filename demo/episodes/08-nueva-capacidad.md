# Episodio 8 · Una capacidad nueva: la define una persona, la construye un agente

> **Mensaje:** el equipo de plataforma describe *qué* necesita la plataforma; un agente lo construye; las comprobaciones lo demuestran; una persona decide. La definición es el contrato.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 10 min (grabación de 1–2 h, acelerada) | Equipos de plataforma, arquitectura | sofia, ana, Claude Code del equipo de plataforma | ✅ flujo · ⚠️ construcción en directo | Kyverno CLI y Crossplane CLI en el portátil; para las pruebas de aceptación, la plataforma en AWS |

**Límites:** PostgreSQL y Kafka se construyeron así, pero una capacidad nueva en directo es larga e imprevisible. **Grábala una vez de verdad y edítala**, y en una demo en vivo enseña el resultado de la grabación. Las pruebas de aceptación contra AWS necesitan `PLATFORM_MCP_URL` y `PLATFORM_ISSUER` con las URLs de `make info` (por defecto apuntan a `localhost`).

## La historia

El equipo de plataforma es siempre el cuello de botella: cada base de datos, caché o cola nueva es trabajo manual de semanas. Aquí una persona escribe la definición (para qué sirve, su interfaz, sus guardarraíles y sus criterios de aceptación), un agente genera todo lo demás y una matriz de trazabilidad demuestra que cada criterio se cumple. Una persona revisa la matriz, no miles de líneas de YAML.

```mermaid
flowchart LR
  def["1 · Definir<br/>ana rellena el formulario<br/>→ PR con capability.yaml"] --> build["2 · Construir<br/>Claude Code + skill<br/>build-platform-capability"]
  build --> check["3 · Comprobar<br/>make capability NAME=…<br/>→ TRACEABILITY.md"]
  check --> val["4 · Validar<br/>una persona revisa la matriz<br/>y fusiona"]
  val --> use["Disponible en portal, CLI y MCP<br/>con sus guardarraíles"]
```

## Preparación

- `make demo-reset` (deja el repositorio de la plataforma en Gitea sin propuestas).
- Portal con sesiones de **sofia** y **ana**.
- Kyverno CLI y Crossplane CLI en las versiones de [`versions.env`](../../bootstrap/versions.env), y Python con [`requirements.txt`](../../platform/capabilities/requirements.txt).
- Un clon del repositorio de la plataforma **en Gitea** (`https://<host>:3000/platform/platform-starter-kit`), con Git configurado para confiar en la CA (comando en `make info`).

## Guion

### Parte A · Una capacidad que ya existe (3 min, en directo)

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Catálogo → **PostgreSQL database** → TechDocs | «Esta capacidad la construyó un agente a partir de su definición» | Qué ofrece, guardarraíles, coste |
| 2 | Abre su [`capability.yaml`](../../platform/capabilities/infrastructure/postgres-database/capability.yaml) | «Propósito, interfaz, guardarraíles GR-1 a GR-3 y criterios AC-1 a AC-6. Esto es lo único que escribe una persona» | La definición |
| 3 | Abre su [`TRACEABILITY.md`](../../platform/capabilities/infrastructure/postgres-database/TRACEABILITY.md) | «Cada criterio y cada guardarraíl, la prueba que lo demuestra y su resultado» | La matriz |
| 4 | Como **sofia**: *Self Service → PostgreSQL database* en un entorno de payments | «Y ya está en el autoservicio, como cualquier otra» | Lista en un par de minutos, con un Secret para conectarse |

Si vienes del episodio 3, pide además con el agente de marta **«una base de datos large para probar la migración»**: GR-3 la manda a aprobación igual que el entorno grande.

### Parte B · Una capacidad nueva (7 min, grabada y acelerada)

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 5 | Como **sofia**: *Self Service → New platform capability* | «Solo el equipo de plataforma propone capacidades» | Denegado |
| 6 | Como **ana**: el mismo formulario con una caché Redis: parámetro `size`, un guardarraíl para todos (solo en `env-*`), uno para agentes (solo `small`), coste por tamaño y un criterio de aceptación | «Describo qué quiero, no cómo se construye. El formulario valida contra el esquema» | Pull request en el repositorio de la plataforma; en el catálogo, la capacidad con estado *proposed* |
| 7 | En el clon, cambia a la rama de la PR y pide a Claude Code: **«Construye la capacidad de esta pull request»** | «El agente tiene una skill para esto. Nunca toca la definición: si algo es ambiguo, pregunta» | Genera XRD, composición, políticas, tests de políticas, pruebas de aceptación, docs y una skill |
| 8 | El agente ejecuta `make capability NAME=redis-cache` hasta que pasa | «Valida la definición contra lo generado, renderiza los ejemplos, prueba las políticas y lanza las pruebas de aceptación como persona y como agente» | `TRACEABILITY.md` en verde |
| 9 | Revisión de **ana** en la PR | «Reviso la matriz, no el YAML. Si cumple, fusiono» | La PR con la matriz |

**Otra entrada a este flujo:** el agente *New Capabilities Proposer* (episodio 9) lee los repositorios de los equipos, encuentra patrones que montan a mano y abre él mismo propuestas de `capability.yaml`. La plataforma aprende de lo que hacen los equipos.

## Evidencia que debe verse

- [ ] La denegación a sofia y la PR abierta por ana.
- [ ] La capacidad *proposed* en el catálogo.
- [ ] El agente sin tocar `capability.yaml`.
- [ ] `TRACEABILITY.md` con cada GR y cada AC enlazado a su prueba.
- [ ] La revisión humana antes de fusionar.

## Para el vídeo

- La parte A funciona sola como vídeo de 3 minutos.
- En la parte B, acelera hasta 10–20× la generación y las comprobaciones; deja a velocidad normal la lectura de la matriz.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| La capacidad nueva no aparece en el portal | El portal lee las capacidades del clúster cada 15 segundos: `make capabilities` |
| `make capability` dice que no hay clúster | `kubectl` debe apuntar a la plataforma en AWS, o usa `--no-e2e` para la parte estática |
| Las pruebas de aceptación no conectan | Exporta `PLATFORM_MCP_URL=https://<host>:8081/mcp`, `PLATFORM_ISSUER=https://<host>:8180/realms/platform` y `SSL_CERT_FILE=bootstrap/aws/.state/ca.pem` |

## Qué hay debajo

[Capacidades](../../platform/capabilities/README.md) · [esquema de la definición](../../platform/capabilities/schema/capability-definition.schema.json) · [skill build-platform-capability](../../platform/ai/agent-tooling/skills/build-platform-capability/SKILL.md)

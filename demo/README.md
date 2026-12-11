# Demo

La demo está organizada como una **serie de episodios cortos**: cada uno cuenta una sola idea en 3–10 minutos, con los mismos personajes y la misma empresa ficticia. Cada episodio sirve por separado (por ejemplo, como vídeo) y se combinan en demos de distinta duración según el público.

Todo se ejecuta sobre la plataforma en AWS (`make up`, ver [`bootstrap/aws`](../bootstrap/aws/README.md)). En los guiones, `<host>` es la dirección del balanceador que imprime `make info`.

## Episodios

| # | Episodio | Mensaje | Duración | Estado |
|---|---|---|---|---|
| 0 | [La plataforma en 3 minutos](episodes/00-la-plataforma-en-3-minutos.md) | Una plataforma para personas **y** agentes, no otro portal | 3 min | ✅ |
| 1 | [Una persona pide lo que necesita](episodes/01-una-persona-pide-lo-que-necesita.md) | Golden Paths, no golden cages: dices *qué*, no *cómo* | 6 min | ✅ |
| 2 | [Conectar Claude Code](episodes/02-conectar-claude-code.md) | El agente actúa con la identidad de una persona, no con un token genérico | 5 min | ✅ |
| 3 | [Guardarraíles y aprobación humana](episodes/03-guardarrailes-y-aprobacion-humana.md) | Autonomía para los agentes, control para la organización | 7 min | ✅ |
| 4 | [Zero-UI y multicliente](episodes/04-zero-ui-y-multicliente.md) | El portal es un canal más; la plataforma es su API | 5 min | ✅ / ⚠️ |
| 5 | [SDD: de la spec al servicio desplegado](episodes/05-sdd-de-la-spec-al-servicio.md) | El agente no escribe código a su manera: la plataforma le da la forma y lo verifica | 10 min | ✅ |
| 6 | [De la spec a Zero-UI para negocio](episodes/06-de-la-spec-a-zero-ui.md) | Del requisito a una interfaz conversacional gobernada | 10 min | ✅ |
| 7 | [Estándares que conviven](episodes/07-estandares-que-conviven.md) | Cada servicio recibe las reglas de su arquitectura, también la heredada | 6 min | ✅ |
| 8 | [Una capacidad nueva: la define una persona, la construye un agente](episodes/08-nueva-capacidad.md) | Así se gobierna lo que construye un agente | 10 min | ✅ / ⚠️ |
| 9 | [Agentes de plataforma](episodes/09-agentes-de-plataforma.md) | Agentes que ejecuta la plataforma, con identidad propia, que acaban en una PR | 10 min | ✅ 🔑 |
| 10 | [Cadena de suministro](episodes/10-cadena-de-suministro.md) | «¿Quién usa esta librería?» en segundos, y el arreglo trazable | 8 min | ✅ 🔑 |
| 11 | [¿Qué se cae si falla X?](episodes/11-que-se-cae-si-falla.md) | El catálogo convertido en conocimiento operativo | 8 min | ✅ ⚠️ |
| 12 | [Los números](episodes/12-los-numeros.md) | ¿El trabajo de los agentes está gobernado y crea valor? | 4 min | ⚠️ |

✅ implementado · ⚠️ implementado con límites o sin ensayar en AWS (cada guion dice cuáles) · 🔑 necesita acceso a un modelo (`ANTHROPIC_API_KEY` o Amazon Bedrock).

```mermaid
flowchart LR
  e0["0 · Visión"] --> e1["1 · Persona"] --> e2["2 · Agente"] --> e3["3 · Guardarraíles"]
  e3 --> e4["4 · Zero-UI"]
  e3 --> e5["5 · SDD"] --> e6["6 · Zero-UI negocio"]
  e3 --> e7["7 · Estándares"]
  e3 --> e8["8 · Capacidad nueva"]
  e3 --> e9["9 · Agentes de plataforma"] --> e10["10 · Supply chain"]
  e1 --> e11["11 · Qué se cae"]
  e3 --> e12["12 · Números"]
```

Los episodios 1–3 son la base: casi todos los demás dan por hecho que el público ya ha visto a una persona y a un agente usar la plataforma.

## Versiones de la demo

| Versión | Público | Duración | Episodios |
|---|---|---|---|
| **Pitch** | Dirección, CTO | 15 min | 0 → 2 → 3 → 11 |
| **Developer Experience** | Equipos de desarrollo | 30 min | 1 → 2 → 5 → 7 |
| **Gobierno y seguridad** | CISO, arquitectura | 30 min | 3 → 4 → 9 → 10 |
| **Platform team** | Equipos de plataforma | 40 min | 1 → 2 → 8 → 4 |
| **Negocio y Zero-UI** | Producto, negocio | 15 min | 0 → 6 |
| **Taller** | Clientes en profundidad | Medio día | Todos; los asistentes conectan su propio Claude Code (episodio 2) |

## Personajes

| Persona | Equipo | Papel en la demo |
|---|---|---|
| **sofia** | payments | Desarrolladora que usa el portal (episodio 1) |
| **marta** | checkout | Trabaja con su agente (episodios 2, 3, 5, 9, 10, 11) |
| **carlos** | checkout | Aprobador: decide lo que el agente de Marta no puede hacer solo |
| **luis** | payments | Aprobador de otro equipo: sirve para enseñar el ámbito de equipo |
| **ana** | platform-team | Plataforma: propone capacidades y aprueba para todos (episodio 8) |
| **diego** y **elena** | retail | Retail Sales Insights (episodio 6) |

Todas las personas, sus roles y la matriz de pruebas de identidad: [usuarios y equipos](users-and-teams.md). La contraseña es aleatoria y la imprime `make info`.

## Preparación común

```bash
export AWS_ACCESS_KEY_ID=... AWS_SECRET_ACCESS_KEY=... AWS_REGION=eu-west-1
export ANTHROPIC_API_KEY=sk-ant-...   # episodios 9 y 10 y el asistente (o AGENTS_MODEL_PROVIDER=bedrock)
make up            # unos 30 minutos, mejor el día anterior
make info          # URLs, personas y contraseña, y cómo conectar Claude Code y platformctl
make demo-reset    # antes de cada demo o toma: estado limpio
```

1. **Confiar en la CA de la demo** una vez en el ordenador que graba (el comando lo da `make info`).
2. **Claude Code:** registra los servidores `platform` y `portal` con los comandos de `make info` y arráncalo con `NODE_EXTRA_CA_CERTS=bootstrap/aws/.state/ca.pem claude` desde la raíz del repositorio, para que lea las skills.
3. **platformctl:** ejecuta la línea `export PLATFORM_API_URL=…` de `make info` y `alias platformctl=platform/access/cli/platformctl.py` ([uso del CLI](platformctl.md)).
4. **Navegador:** una ventana privada por persona (sofia, marta, carlos) evita cerrar y abrir sesión en directo.
5. Lo específico de cada episodio está en su apartado *Preparación*.

Para grabar los episodios como vídeos: [guía de grabación](recording.md).

## Qué hay en cada carpeta

| Ruta | Contenido |
|---|---|
| [`episodes/`](episodes) | Un guion por episodio: historia, preparación, pasos, evidencia que debe verse y notas para el vídeo |
| [`recording.md`](recording.md) | Cómo grabar los episodios como activos reutilizables |
| [`users-and-teams.md`](users-and-teams.md) | Personas, equipos y roles, y la matriz de pruebas de identidad y aprobaciones |
| [`platformctl.md`](platformctl.md) | Uso del CLI `platformctl` con ejemplos |
| [`specs/`](specs) | Especificaciones de producto (SDD) que se dan al agente: `discount-service`, `loyalty-points`, Retail Sales Insights 01 y 02 |
| [`data/`](data) | Datos deterministas de Retail Sales Insights con los valores esperados |
| [`repositories/`](repositories) | Repositorios de ejemplo para los agentes de plataforma, publicados en Gitea por `make up` |
| [`shop/`](shop) | La tienda del episodio 11: 8 repositorios que `make shop-up` publica en Gitea |
| [`scripts/`](scripts) | `reset.sh` (`make demo-reset`), `quality-gated-spring-e2e.sh` (`make demo-spring-e2e`) y `shop.sh` (`make shop-*`) |
| [`manifests/`](manifests) | Lo que aplica `make demo-developer` con `kubectl` |
| [`tests/`](tests) | Comprobaciones de los datos de Retail y de las plantillas (parte de `make test`) |

## Qué se le da al agente

Solo la spec que toca y, si hace falta, sus datos. Los guiones son para quien presenta: lo que se quiere ver es cómo el agente descubre la plataforma (servidores MCP, catálogo, Golden Paths, estándares y skills) sin que nadie le diga paso a paso qué hacer.

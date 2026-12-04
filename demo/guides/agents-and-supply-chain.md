# Guía técnica del presentador — Agentes de plataforma y cadena de suministro

> **Este documento es un runbook del presentador.** Los prompts son ejemplos; lo interesante es ver cómo la persona, o su agente, pide el trabajo a la plataforma y cómo la plataforma lo ejecuta con su propia identidad, sus guardrails y una salida que decide una persona: una pull request o una revisión.

La demo enseña seis capacidades de IA de la plataforma sobre los repositorios de ejemplo que `make up` publica en Gitea:

| Acto | Qué se ve | Repositorio | Salida | Duración |
|---|---|---|---|---|
| 1 | Modernizar un servicio heredado (Java 11, Spring Boot 2.7 → Java 21, Spring Boot 3.5) | `legacy-orders-service` | Pull request | 10 min |
| 2 | Revisar esa pull request contra los estándares | `legacy-orders-service` | Revisión con comentarios | 5 min |
| 3 | Documentar las APIs REST y de eventos a partir del código, y la documentación del servicio en el portal | `shipments-service`, `notifications-service` | Pull requests y la pestaña Docs | 10 min |
| 4 | SBOM y vulnerabilidades: qué lleva cada servicio, quién usa una librería, remediación y revisión de seguridad (OWASP) | `notifications-service` | Evidencia, pull request y revisión | 15 min |
| 5 | La plataforma aprende de los equipos: un agente busca patrones repetidos en los repositorios y propone nuevas capacidades | Los tres repositorios de ejemplo | Pull request en el repositorio de la plataforma | 10 min |

Los actos son independientes: se pueden hacer en otro orden o solo algunos. El acto 4 es el que responde a lo que preguntan los clientes sobre SBOM, vulnerabilidades y OWASP.

## 0. Prerrequisitos y preparación

- Plataforma desplegada con acceso al modelo para los agentes:

  ~~~bash
  ANTHROPIC_API_KEY=sk-ant-... make up
  ~~~

  Si ya estaba desplegada sin clave:

  ~~~bash
  kubectl -n platform-agents create secret generic platform-agents-model \
    --from-literal=ANTHROPIC_API_KEY=sk-ant-...
  ~~~

  Para el asistente (`platformctl ask`/`chat`, acto 6 bis) la API necesita una copia en `platform-system`: `make up` la hace; a mano, el comando de [Model access](../../platform/capabilities/agents/README.md#model-access).

  En AWS, `AGENTS_MODEL_PROVIDER=bedrock make aws-up` usa Amazon Bedrock (ver [platform/capabilities/agents/README.md](../../platform/capabilities/agents/README.md)). Sin acceso al modelo los agentes aparecen igual, y cada tarea falla diciendo qué falta.
- **El runner de pipelines con Trivy.** La imagen del runner (`platform/capabilities/delivery/runner`) incluye ahora Trivy. Si la plataforma se desplegó antes de este cambio, hay que reconstruir la imagen del runner (`make up` lo hace).
- `make info` muestra las URLs, las personas con su contraseña y si los agentes tienen acceso al modelo.
- **Identidad:** la demo se ejecuta como **marta** (equipo `checkout`, contraseña `demo` en local), dueña de los tres repositorios de ejemplo. **carlos**, responsable técnico de checkout, es quien revisa y fusiona. **luis** (equipo `payments`) sirve para enseñar que no puede pedir agentes sobre repositorios de checkout. Todas las personas están en [usuarios y equipos](../users-and-teams.md).
- Iniciar sesión en el CLI y comprobar los agentes:

  ~~~bash
  platform/access/cli/platformctl.py login        # como marta
  platform/access/cli/platformctl.py whoami
  platform/access/cli/platformctl.py agents       # version-upgrade, api-docs, pr-review, vulnerability-fix
  ~~~

- **Pipelines de main ya ejecutados (importante para el acto 4).** Al publicar los repositorios de ejemplo, Gitea ejecuta su pipeline en main, que genera el SBOM, lo escanea y publica la evidencia en la rama `platform-supply-chain-evidence`. La primera ejecución de Trivy descarga su base de datos de vulnerabilidades (unos minutos); hacerlo **antes** de la demo. Comprobar en Gitea (`http://localhost:3000/platform/<repo>/actions`) y con:

  ~~~bash
  platform/access/cli/platformctl.py supply-chain notifications-service
  platform/access/cli/platformctl.py supply-chain legacy-orders-service
  ~~~

  Esperado: `legacy-orders-service` y `notifications-service` **en rojo** (vulnerabilidades críticas con arreglo disponible), `shipments-service` en verde o con hallazgos menores. Si dice «No supply chain evidence yet», el pipeline de main no ha terminado o falló: revisar su log.
- Si la demo ya se hizo antes, dejar los repositorios como al principio (ver [Limpieza](#7-limpieza)).
- Claude Code (u otro cliente) con el servidor MCP `platform`, con la sesión de marta, para las variantes con agente.

### Qué es un SBOM (para contarlo en una frase)

Un SBOM (*Software Bill of Materials*) es la lista de ingredientes de un servicio: cada librería que lleva, con su versión y su identificador (package URL). Con él se responde en segundos a «¿qué lleva este servicio?» y, cuando sale una vulnerabilidad nueva, a «¿qué servicios están afectados?». Lo piden cada vez más clientes y regulaciones (por ejemplo el Cyber Resilience Act europeo). El formato que usamos es **CycloneDX** (estándar de OWASP); el escáner es **Trivy**.

## 1. Acto 1 — Modernizar un servicio heredado

`legacy-orders-service` es un servicio de pedidos en Spring Boot 2.7.18 sobre Java 11, con lo típico de un servicio que nadie ha tocado en años: `javax.*`, `WebSecurityConfigurerAdapter`, springfox, JUnit 4 y librerías antiguas (`commons-lang3` 3.9, `guava` 28.2). Compila y pasa sus tests.

**Desde el portal** (como marta): *Self Service → AI agents for your repositories → Component Version Upgrader*, repositorio `legacy-orders-service`, objetivo vacío (los estándares: Java 21 y Spring Boot 3.5). El formulario espera a la tarea y enseña el enlace a la pull request.

**Desde el CLI:**

~~~bash
platform/access/cli/platformctl.py agent run version-upgrade repository=legacy-orders-service
platform/access/cli/platformctl.py agent status version-upgrade-<task>     # cada minuto
~~~

**Con su agente** (Claude Code, servidor `platform`):

> Pide al agente de actualización de versiones de la plataforma que actualice legacy-orders-service a los estándares actuales y dime cuando tenga la pull request.

**Qué observar:**

- La tarea corre como un Job en el namespace `platform-agents`, con la cuenta de Gitea `agent-version-upgrade`, no con la de marta: `kubectl -n platform-agents get jobs` y, en Gitea, el autor de la rama `agent/version-upgrade-<task>`.
- La pull request trae una tabla de versiones antes y después y los cambios de código agrupados por motivo (jakarta, Spring Security, springdoc, JUnit 5). El agente no puede hacer push a main ni fusionar.
- El **pipeline de la pull request** compila, pasa los tests y escanea el SBOM nuevo. En el log del paso *Supply chain gate* se ve la comparación con main: «fixes N, adds M»: la actualización elimina de paso la mayoría de vulnerabilidades del servicio. Es la prueba objetiva, sin fiarse del modelo.
- Coste y turnos en el pie de la pull request y en `agent status`.

**Precauciones:** una actualización mayor puede no compilar a la primera. Si el pipeline falla, enseñarlo como lo que es: la pull request es una propuesta y la persona decide; se puede pedir al agente otra pasada o corregir a mano. No fusionar en directo sin haberlo probado antes.

## 2. Acto 2 — Revisar la pull request

Sobre la pull request del acto 1 (normalmente la `#1`):

~~~bash
platform/access/cli/platformctl.py agent run pr-review repository=legacy-orders-service pullRequest=1
~~~

O en el portal: *Pull Request Reviewer*, o con el agente: *«Ahora pide al agente de revisión de la plataforma que revise esa pull request.»*

**Qué observar:**

- La revisión aparece en la pull request firmada por `agent-pr-review`, con comentarios en las líneas, marcados como `blocking` o `suggestion`, y un resumen para quien decide.
- El agente de revisión **nunca aprueba**: solo comenta o pide cambios (su cuenta ni siquiera puede escribir código). Quien aprueba y fusiona es carlos.
- Un agente revisa el trabajo de otro agente, y una persona decide sobre ambos.

## 3. Acto 3 — Documentar las APIs y el servicio

### 3.1. Contratos de API

`shipments-service` (Spring Boot 3.5) tiene una API REST de envíos y eventos Kafka (publica `shipments.shipment-created.v1` y `shipments.shipment-status-changed.v1`, consume `orders.order-paid.v1`), y ninguna documentación.

~~~bash
platform/access/cli/platformctl.py agent run api-docs repository=shipments-service
~~~

**Qué observar:**

- Pull request con `docs/api/openapi.yaml` (OpenAPI 3.1), `docs/api/asyncapi.yaml` (AsyncAPI 3.0), una guía (`docs/index.md`) y las entidades `API` en `catalog-info.yaml`. Al fusionarla, las APIs aparecen en el catálogo del portal.
- El agente no puede tocar el código, el build ni el pipeline: si ve algo incoherente, lo cuenta en el resumen en vez de cambiarlo.

### 3.2. La documentación del servicio en el portal

Abrir **Docs** en el portal: arriba, **Platform and standards** (los estándares de ingeniería y las capacidades, lo que aplica a todos los equipos); abajo, **Service documentation** (la de cada repositorio). `notifications-service` no aparece abajo, y en su ficha la pestaña Docs dice que no tiene documentación.

~~~bash
platform/access/cli/platformctl.py agent run service-docs repository=notifications-service
~~~

O desde Self Service, **Component Doc Writer**.

**Qué observar:**

- Pull request con `mkdocs.yml`, `docs/index.md`, `architecture.md`, `configuration.md`, `operations.md` y `dependencies.md`, y la anotación `backstage.io/techdocs-ref: dir:.` en `catalog-info.yaml`.
- El servicio no tenía la etiqueta de arquitectura (`platform.starterkit.dev/architecture`): el agente la deduce de cómo está organizado el código, la añade y dice en el resumen que es una deducción, para que el equipo la confirme.
- `architecture.md` **enlaza** a la arquitectura de los estándares en el portal en lugar de copiarla, y cuenta solo en qué se aparta este servicio. Ese es el criterio: lo transversal vive una vez, en Platform and standards; cada repositorio documenta lo suyo.
- El agente no puede tocar el código, el pipeline ni `docs/api/` (eso es del agente de APIs).
- Al fusionar la PR, en menos de un minuto el servicio aparece en **Service documentation** y su pestaña Docs muestra el sitio. El portal lo construye con MkDocs la primera vez que alguien lo abre (unos segundos).
- Los servicios nuevos ya nacen con esa documentación: los Golden Paths crean `mkdocs.yml`, `docs/` y la anotación.

## 4. Acto 4 — Cadena de suministro: SBOM, vulnerabilidades y OWASP

`notifications-service` es un servicio moderno (Spring Boot 3.5, Java 21) que envía emails y SMS a partir de plantillas que negocio edita por API. Tiene dos librerías fijadas hace tiempo y olvidadas en el `pom.xml`: `commons-text` 1.9 (**Text4Shell, CVE-2022-42889, crítica**) y `guava` 31.1-jre. Es el caso real más frecuente: el framework está al día, pero una propiedad de versión no.

### 4.1. Qué lleva el servicio y qué ha encontrado el pipeline

1. En el portal, la ficha de `notifications-service` tiene la tarjeta **Supply chain**: estado del gate (*Blocked*), número de vulnerabilidades por severidad, componentes del SBOM, commit y enlace para **descargar el SBOM** (CycloneDX JSON). Las críticas y altas, con su versión corregida.
2. En Gitea, el pipeline de main está en rojo en el paso *Supply chain gate*: la política bloquea vulnerabilidades críticas que tienen arreglo. La evidencia (SBOM y resultados) está en la rama `platform-supply-chain-evidence`, ligada al commit.
3. Lo mismo desde el CLI o el agente:

   ~~~bash
   platform/access/cli/platformctl.py supply-chain notifications-service
   ~~~

### 4.2. «¿Quién usa esta librería?»

La pregunta que se hace todo el mundo el día que sale una vulnerabilidad crítica:

~~~bash
platform/access/cli/platformctl.py component commons-text
platform/access/cli/platformctl.py component guava
~~~

Con el agente:

> ¿Qué servicios de mi equipo usan commons-text, en qué versión y con qué vulnerabilidades?

(herramienta `find_component`). La respuesta sale de los SBOM de todos los servicios del equipo, en segundos, y solo de los equipos de la persona: con luis (payments) no aparecen los servicios de checkout.

### 4.3. Remediación con el agente

~~~bash
platform/access/cli/platformctl.py agent run vulnerability-fix repository=notifications-service
~~~

En el portal: *Vulnerabilities Fixer*, severidad mínima `HIGH`. Con el agente:

> Pide al agente de remediación de vulnerabilidades de la plataforma que arregle las vulnerabilidades de notifications-service.

**Qué observar:**

- El agente trabaja **sobre la evidencia del pipeline** (commit, CVE, paquete, versión instalada y versión que lo arregla), no sobre lo que cree: el runner se la da al empezar.
- Pull request con una tabla **CVE → arreglo**: `commons-text` 1.9 → 1.10.0 o posterior, `guava` 31.1-jre → 32.x-jre o posterior (Trivy indica `32.0.0-android`; el agente debe elegir la variante `-jre`), y lo que no arregla y por qué.
- **Guardrail clave:** el agente no puede tocar el gate, su política, el pipeline ni un `.trivyignore`. Las vulnerabilidades se arreglan, no se esconden.
- El **pipeline de la pull request** vuelve a generar el SBOM y escanearlo; en el log del gate: «Fixed: CVE-2022-42889, CVE-2023-2976…» y el gate en verde. Esa es la prueba de que el arreglo funciona.

### 4.4. Revisión de seguridad (OWASP Top 10)

~~~bash
platform/access/cli/platformctl.py agent run pr-review repository=notifications-service pullRequest=1 focus=security
~~~

Con `focus=security`, el agente de revisión recorre el OWASP Top 10 sobre el código afectado, nombra la categoría en cada comentario y comprueba la pull request contra la evidencia del SBOM: que cada CVE de la tabla esté de verdad arreglado y que no se haya escondido nada.

**Lo interesante de este caso** (para contarlo si el agente lo señala, o como pregunta al público si no): subir `commons-text` quita las búsquedas `script`, `dns` y `url`, pero el servicio sigue interpolando con `StringSubstitutor` plantillas que **cualquiera puede cambiar** con `PUT /api/v1/templates/{id}` (sin autorización). Una plantilla con `${env:...}` o `${sys:...}` puede seguir exponiendo información en el *preview*. Es un hallazgo de **A03 Injection** y **A01 Broken access control** que ningún escáner de dependencias encuentra: por eso hay un escáner determinista **y** una revisión.

### Mensaje del acto

- **Determinista donde se puede:** SBOM y escaneo en cada commit, con evidencia y un gate que bloquea. Lo mismo para todos los servicios, sin depender del modelo.
- **Agentes donde aportan:** arreglar (con el cambio mínimo y una tabla trazable) y revisar con criterio (OWASP), siempre en una pull request.
- **Personas donde se decide:** carlos lee la tabla, la revisión y el pipeline, y fusiona.

## 5. Acto 5 — Proponer nuevas capacidades a partir de los repositorios

Se hace como **ana** (platform-team): el agente lee el código de varios equipos, así que solo lo lanza el equipo de plataforma. Como marta, la plataforma lo deniega y queda en la auditoría.

Desde Self Service, **Platform agents → New Capabilities Proposer**, eligiendo los tres repositorios de ejemplo, o:

~~~bash
platform/access/cli/platformctl.py agent run capability-proposer \
  repositories=legacy-orders-service,shipments-service,notifications-service \
  focus="Integraciones o infraestructura que varios servicios montan a mano"
~~~

**Qué observar:**

- La pull request va al **repositorio de la plataforma** (`platform-starter-kit`), no a los de los equipos. Cada propuesta es un `platform/capabilities/infrastructure/<nombre>/capability.yaml` con el mismo formato que el formulario *New platform capability*: problema, evidencia (repositorio y fichero de cada caso), interfaz, guardarraíles y criterios de aceptación.
- Al pie de la descripción, el resultado de validar cada definición contra el esquema.
- Mientras la PR está abierta, cada propuesta aparece en el catálogo como capacidad *proposed*.
- No puede escribir nada más: ni los repositorios que analiza (los lee en `.sources/`, fuera del commit), ni el código de la plataforma, ni una capacidad que ya existe. Si encuentra algo que la plataforma ya tiene planeado (las tarjetas *coming soon*), lo dice en el resumen en lugar de proponerlo otra vez.
- Si el equipo de plataforma acepta una, sigue el camino de siempre: un agente la construye en esa misma rama con la skill `build-platform-capability` y una persona la valida.

**Mensaje del acto:** la plataforma no solo sirve a los equipos; también aprende de lo que hacen a mano y lo convierte en capacidades, con una persona decidiendo.

## 6. Variante: todo desde el agente de la persona

Un único prompt en Claude Code, como marta:

> Dime qué vulnerabilidades críticas tienen los servicios de mi equipo. Para cada servicio afectado, pide a la plataforma que las arregle y, cuando tengas la pull request, pide una revisión de seguridad de esa pull request. Al final dame los enlaces y un resumen de lo que tengo que revisar.

Esperable: `get_supply_chain_status` o `find_component`, `run_platform_agent` (`vulnerability-fix`), `get_agent_task` hasta tener la pull request, `run_platform_agent` (`pr-review`, `focus: security`) y los enlaces. El agente de marta no fusiona ni aprueba: no puede.

**Control de identidad:** repetirlo como luis. La plataforma deniega cada petición sobre repositorios de checkout, y queda en la auditoría (`RequestDenied`).

## 6 bis. Variante: la plataforma en conversación, desde el terminal

Sin Claude Code ni portal: el asistente de la plataforma en `platformctl`, como marta. El modelo se ejecuta en la plataforma (el mismo acceso que los agentes); el terminal no tiene clave.

~~~bash
platformctl.py ask "¿qué se rompe si cae legacy-orders-service y de quién es cada cosa?"
platformctl.py chat
~~~

En el `chat`, por ejemplo:

> ¿Qué vulnerabilidades críticas tienen los servicios de mi equipo?
>
> Arregla las de notifications-service y, cuando tengas la PR, pide una revisión de seguridad.
>
> Necesito un entorno pequeño para probarlo, 4 horas.

**Qué observar:**

- En gris, las operaciones que consulta (`supply_chain_status`, `catalog`, `list_environments`…): las mismas del portal y del servidor MCP, con la identidad de marta.
- Antes de cada cambio se para y lo enseña tal cual (`? Run the agent vulnerability-fix: repository=notifications-service` · `Do it? [y/N]`). Responder `n` una vez para enseñar que no lo hace ni insiste.
- Lo confirmado queda en la auditoría a nombre de marta «via platform assistant» (portal, página AI Platform, o `platformctl overview`).
- La pregunta de «qué se rompe» sale del catálogo: `shipments-service` depende de `legacy-orders-service` y `notifications-service` de `shipments-service`.
- Al pie de cada respuesta, el modelo, los tokens y el coste estimado.

**Control de identidad:** como luis, `platformctl.py ask "lanza el agente de documentación sobre shipments-service"`: el asistente lo propone, luis dice que sí y la plataforma lo deniega por el equipo; el asistente explica por qué. Pedirle que apruebe algo: dice que eso lo decide una persona y da el comando.

## 7. Diagnóstico y límites actuales

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| La tarea falla con «no model access» | Falta el secreto `platform-agents-model` | Crearlo (sección 0) |
| `platformctl ask` dice «no model access for its assistant» | El secreto no está en `platform-system` (instalación anterior) | Copiarlo y reiniciar la API: [agents README, Model access](../../platform/capabilities/agents/README.md#model-access) |
| `vulnerability-fix` falla con «no supply chain evidence yet» | El pipeline de main no ha publicado su evidencia | Esperar o relanzar el pipeline de main; mirar su log |
| El paso de escaneo falla al descargar la base de datos | El runner no sale a internet (ghcr.io / mirror.gcr.io) | Revisar la red del runner; precalentar antes de la demo |
| `trivy: command not found` en el pipeline | Runner con la imagen anterior | Reconstruir la imagen del runner |
| La pull request de actualización no compila | Cambio mayor que necesita otra pasada | Enseñarlo como propuesta; pedir otra tarea o corregir a mano |
| La pestaña Docs de un servicio dice que no hay documentación o falla al construir | El repositorio no tiene la anotación o su `mkdocs.yml` no es válido; o la PR aún no está fusionada | Revisar `catalog-info.yaml` y `mkdocs.yml` en `main`; el error de MkDocs está en el log del portal |
| `platformctl component` no encuentra un servicio | Ese servicio aún no tiene evidencia (aparece en «Without SBOM yet») | Ejecutar su pipeline de main |

Límites que conviene decir si preguntan:

- El SBOM cubre las librerías Java del build. No cubre todavía los paquetes del sistema operativo de la imagen (`trivy image`), las aplicaciones Angular, la firma del SBOM ni las licencias.
- Los agentes no ejecutan el build: lo ejecuta el pipeline sobre su pull request.
- La primera ejecución real con modelo debe probarse antes de la demo: los tiempos y el coste por tarea (en el pie de cada pull request) son orientativos.

## 8. Limpieza

Deja los repositorios de ejemplo como al principio y borra las tareas de los agentes:

~~~bash
demo/scripts/reset.sh
# o solo los repositorios:
platform/capabilities/delivery/git-server/seed-sample-repos.sh --reset
~~~

Después, esperar a que los pipelines de main vuelvan a publicar la evidencia de la cadena de suministro antes de repetir el acto 4.

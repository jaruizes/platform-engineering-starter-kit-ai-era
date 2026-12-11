# Episodio 10 · Cadena de suministro

> **Mensaje:** determinista donde se puede (SBOM y escaneo en cada commit, con un gate que bloquea), agentes donde aportan (arreglar y revisar con criterio) y personas donde se decide.

| Duración | Público | Personas | Estado | Requisitos |
|---|---|---|---|---|
| 8 min | Seguridad, dirección, desarrollo | marta, luis, carlos | ✅ 🔑 (pasos 4 y 5) | Pipelines de `main` terminados con evidencia; acceso al modelo para remediar y revisar |

## La historia

Sale una vulnerabilidad crítica en una librería muy usada. La pregunta de todo el mundo es: **¿quién la usa?** Sin SBOM, se tarda días en responder. Aquí cada pipeline genera la lista de ingredientes de cada servicio (SBOM en formato CycloneDX), la escanea con Trivy y bloquea lo crítico que tiene arreglo, y la respuesta tarda segundos.

> Un SBOM es la lista de ingredientes de un servicio: cada librería, con su versión y su identificador. Lo piden cada vez más clientes y normativas, como la Cyber Resilience Act europea.

`notifications-service` es el caso real más frecuente: el framework está al día (Spring Boot 3.5, Java 21), pero dos librerías fijadas hace tiempo se quedaron olvidadas en el `pom.xml`: `commons-text` 1.9 (Text4Shell, CVE-2022-42889, crítica) y `guava` 31.1-jre.

```mermaid
flowchart LR
  commit["Commit en main"] --> sbom["SBOM CycloneDX"] --> trivy["Trivy"] --> gate{"¿Crítica con arreglo?"}
  gate -- sí --> block["Gate bloqueado<br/>evidencia ligada al commit"]
  gate -- no --> ok["Imagen y despliegue"]
  block --> fix["Agente vulnerability-fix<br/>PR con tabla CVE → arreglo"]
  fix --> review["Agente pr-review focus=security<br/>OWASP Top 10"]
  review --> carlos["Carlos decide"]
```

## Preparación

- Como en el [episodio 9](09-agentes-de-plataforma.md): `make demo-reset`, pipelines de `main` terminados y `platformctl login` como **marta**.
- Comprueba la evidencia antes de grabar:

  ```bash
  platformctl supply-chain notifications-service    # en rojo: críticas con arreglo
  platformctl supply-chain legacy-orders-service    # en rojo
  ```

  Si dice «No supply chain evidence yet», el pipeline de `main` no ha terminado o falló.

## Guion

| # | Qué haces | Qué dices | Qué se ve |
|---|---|---|---|
| 1 | Portal, ficha de `notifications-service` → tarjeta **Supply chain** | «Qué lleva el servicio, qué ha encontrado el pipeline y en qué commit» | Gate *Blocked*, vulnerabilidades por severidad, enlace para descargar el SBOM |
| 2 | En Gitea, el pipeline de `main` | «La política bloquea las críticas que tienen arreglo. La evidencia queda en una rama, ligada al commit» | Paso *Supply chain gate* en rojo; rama `platform-supply-chain-evidence` |
| 3 | `platformctl component commons-text`, o al agente: **«¿Qué servicios de mi equipo usan commons-text, en qué versión y con qué vulnerabilidades?»** | «La pregunta del día de la vulnerabilidad, en segundos. Y solo de mis equipos» | Servicios, versiones y CVE (`find_component`). Repetido como **luis**, no aparecen los de checkout |
| 4 | `platformctl agent run vulnerability-fix repository=notifications-service` | «El agente trabaja sobre la evidencia del pipeline, no sobre lo que cree. No puede tocar el gate, su política, el pipeline ni un `.trivyignore`: las vulnerabilidades se arreglan, no se esconden» | PR con tabla CVE → arreglo (`commons-text` 1.10.0 o posterior, `guava` 32.x-jre) y lo que no arregla y por qué |
| 5 | Pipeline de la PR | «La prueba de que el arreglo funciona no la da el modelo» | «Fixed: CVE-2022-42889, …» y el gate en verde |
| 6 | `platformctl agent run pr-review repository=notifications-service pullRequest=1 focus=security` | «Una revisión con criterio: OWASP Top 10 sobre el código afectado, contrastada con el SBOM» | Comentarios con la categoría OWASP de cada uno |

**El hallazgo que ningún escáner encuentra** (cuéntalo si el agente lo señala o plantéalo como pregunta al público): subir `commons-text` quita las búsquedas peligrosas, pero el servicio sigue interpolando con `StringSubstitutor` plantillas que cualquiera puede cambiar con `PUT /api/v1/templates/{id}`, sin autorización. Es **A03 Injection** y **A01 Broken access control**. Por eso hace falta un escáner determinista **y** una revisión.

**Variante todo en un prompt** (Claude Code, como marta):

> Dime qué vulnerabilidades críticas tienen los servicios de mi equipo. Para cada servicio afectado, pide a la plataforma que las arregle y, cuando tengas la pull request, pide una revisión de seguridad. Al final dame los enlaces y un resumen de lo que tengo que revisar.

## Evidencia que debe verse

- [ ] El gate en rojo en `main` y la tarjeta *Supply chain* con el commit.
- [ ] «¿Quién usa esta librería?» respondido en segundos, limitado a los equipos de la persona.
- [ ] La tabla CVE → arreglo y el gate en verde en la PR.
- [ ] Comentarios de la revisión con su categoría OWASP.
- [ ] Ninguna fusión hecha por un agente.

## Para el vídeo

- El paso 3 es el gancho: ponlo al principio del vídeo si es para un público de seguridad.
- Acelera la tarea del agente y los pipelines.

## Límites que conviene decir

- El SBOM cubre las librerías Java del build. No cubre todavía los paquetes del sistema operativo de la imagen, las aplicaciones Angular, la firma del SBOM ni las licencias.
- Los agentes no ejecutan el build: lo hace el pipeline sobre su PR.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| `vulnerability-fix` falla con «no supply chain evidence yet» | El pipeline de `main` no ha publicado su evidencia: espera o relánzalo |
| El escaneo falla al descargar la base de datos | El runner no sale a Internet (ghcr.io, mirror.gcr.io); precalienta antes de la demo |
| `platformctl component` no encuentra un servicio | Ese servicio aún no tiene evidencia: ejecuta su pipeline de `main` |

## Qué hay debajo

[Gate de la cadena de suministro](../../platform/capabilities/quality/supply-chain) · [agentes de plataforma](../../platform/capabilities/agents/README.md)

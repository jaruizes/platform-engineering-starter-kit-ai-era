# Developer portal

[Backstage](https://backstage.io) for humans and AI agents, on top of the same Golden Paths.

| Piece | What it does |
|---|---|
| [`catalog/`](catalog) | Sample organization, services on each of the coexisting architectures, the platform components, the two MCP servers as APIs, and AI resources |
| [Spring service Golden Path](../../capabilities/golden-paths/spring-service) | Backstage template, service skeleton, and Crossplane runtime resource/composition in one place |
| [Angular app Golden Path](../../capabilities/golden-paths/angular-app) | Backstage template, Angular skeleton, and Crossplane `App` runtime resource/composition |
| [`plugins/platform-backend`](plugins/platform-backend) | Brings environments, services and [platform capabilities](../../capabilities) from the cluster into the catalog (with a request form per capability, built from its XRD), builds the **New platform capability** form from the definition schema and opens the proposal as a pull request in the platform repository, sends every template (environments, services, capabilities, code Golden Paths, capability proposals) and the approvals to the [platform API](../../capabilities/api/README.md) with the signed-in person's token, and adds read-only context tools for agents (`get-team-usage`, `list-pending-approvals`, `list-engineering-standards`, `get-standards-for-entity`, `get-engineering-standard`, `search-engineering-standards`) |
| [`plugins/platform`](plugins/platform) | The platform identity (Keycloak sign-in, and the `platform-identity` form decorator that sends the person's token with every template), the **home page** (greeting with the person's teams, platform metrics, Golden Path shortcuts, approvals waiting for them, live activity of people and agents, how to connect an agent, their environments and cost per team), the **AI Platform** page (metrics and approvals of the person's teams, Approve only when the platform allows it) and the **Golden Path request** card on environments and services (requested by, on behalf of, approved by) |
| [`app-config.yaml`](app-config.yaml) | Configuration in the local cluster, including the MCP actions server for agents |
| [`modules/selfService`](packages/app/src/modules/selfService) | **Self Service** (the scaffolder, renamed in `app-config.yaml`): its categories (Infrastructure, Platform capability, Platform agents, AI for your applications, Applications and services, by `spec.type`), the header with the person's teams and role, and the cards tagged `coming-soon` highlighted (dashed border and badge). Every form lives with its capability in [`platform/capabilities`](../../capabilities/README.md#where-each-capability-lives); the image carries them under `capabilities/templates/` |
| [`modules/docs`](packages/app/src/modules/docs) | The **Docs** page in two parts: platform and standards (what applies to every team: engineering standards, capabilities, guides) and the documentation of each service. What counts as cross-cutting (kinds, `spec.type`, tags) and the texts are in `branding.yaml` (`app.branding.docs`) |
| [`branding/`](branding) | Title, organization name, logos, favicon, colors and font of the light and dark themes, sign-in illustration and texts of the sign-in (portal and Keycloak) and home pages. `BRANDING_DIR=<folder> make up` brands the portal for another company without changing code |
| [`deploy/`](deploy) | Identity, permissions and deployment in the cluster |

`make up` at the root of the repository builds it with the [`Dockerfile`](Dockerfile) and deploys it on port 7007 of the platform load balancer (`make info` prints the address). The image also carries the [engineering standards](../../cognitive/knowledge/standards) and the documentation of each capability, built as TechDocs, and the capability definition schema:

```bash
docker build --build-context standards=../../cognitive/knowledge/standards --build-context capabilities=../../platform/capabilities \
  --build-context spring-service=../../capabilities/golden-paths/spring-service \
  --build-context angular-app=../../capabilities/golden-paths/angular-app \
  --build-context branding=branding -t platform-starter-kit/portal:dev .
```

## Documentation (TechDocs)

Two kinds of documentation, built in two places:

- **Cross-cutting**: the engineering standards and the capabilities are built when the image is built and only served.
- **Each repository's own**: a repository in the Git server with `mkdocs.yml`, `docs/` and the annotation `backstage.io/techdocs-ref: dir:.` in its `catalog-info.yaml` is built by the portal (`techdocs.builder: local`, with the MkDocs of its image) the first time someone opens it, and again when it changes. [`plugins/platform-backend/src/techdocs.ts`](plugins/platform-backend/src/techdocs.ts) decides which is which: it builds the entities read from a URL (the Git server) and only serves those read from files of the image.

The Golden Paths create every repository with its documentation, and the [Component Doc Writer](../../capabilities/agents/service-docs) writes it for repositories that have none. Pages of a service link to the standards (`/docs/default/component/engineering-standards/...`) instead of copying them.

## People sign in with Keycloak

People sign in with the platform identity provider (Keycloak, realm `platform`, client `portal`; [`app-config.yaml`](app-config.yaml) `auth.providers.oidc`), and are resolved to their catalog user by the local part of their email (`marta@starterkit.local` → `user:default/marta`). The catalog's [`org.yaml`](catalog/org.yaml) and the realm come from the same [`organization.yaml`](../identity/organization.yaml); the demo people are in [users and teams](../../../demo/users-and-teams.md).

The portal decides nothing. Every template declares `formDecorators: [{id: platform-identity}]`: when the person submits it, the frontend gets their Keycloak access token and passes it as a task secret, and the actions call the platform API with it. The home and AI Platform pages send the same token (header `X-Platform-Token`) to read the overview and to approve or reject. The portal's own Kubernetes identity only reads; it has no token of its own for the platform API.

## Humans act through templates, agents through the platform MCP server

Agents get the portal as a read-only MCP server (`/api/mcp-actions/v1/context`): catalog, Kubernetes status, search, team usage, pending approvals and the engineering standards. The Software Templates are not exposed to agents on purpose, and the environment and service template actions refuse to run without a signed-in person. Agents act through the platform MCP server, with their own identity, so the agent guardrails always apply to them.

Agents can create a backend through `create_service` or an Angular frontend through `create_angular_app` in the platform MCP server. Both run the same Backstage templates humans use, record the agent as requester, and publish repositories to the local Git server. The catalog discovers repositories there (`catalog.providers.gitea`), so they survive portal restarts.

## Platform capabilities

Nothing in the portal is specific to a capability. Every XRD labelled `platform.starterkit.dev/capability` becomes a `Resource` of type `infrastructure` with its docs, and a template `request-<name>` whose form comes from the XRD parameters; what people and agents requested from it appears under it, with who asked. The `platform:capability:request` action sends it to the platform API with the signed-in person's token, so the same rules apply as for agents.

**Self Service → New platform capability** has one page per section of the [definition schema](../../capabilities/schema/capability-definition.schema.json). `platform:capability:propose` sends it to the platform API, which validates the definition against the schema and opens a pull request with `platform/capabilities/infrastructure/<name>/capability.yaml` in the platform repository (`platform.capabilities.repository`). Open pull requests show up in the catalog with lifecycle `proposed`.

## Developing

Requires Node.js 22 or 24.

```bash
yarn install
yarn tsc
yarn build:backend
```

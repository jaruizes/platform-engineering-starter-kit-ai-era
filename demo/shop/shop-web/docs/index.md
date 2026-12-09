# shop-web

The online shop. Buy products, follow your shipment and read your notices.

| | |
|---|---|
| Owner | group:default/checkout |
| Created from | The platform's Angular application Golden Path |
| Architecture | [Frontend Angular v1](/docs/default/component/engineering-standards/frontend-angular-v1/architecture/) |
| Backend | `shop-bff`, through relative `/api/` URLs |

## Build and test

```sh
npm install
npm start
npm run lint
npm test
npm run build
```

Delivery is blocked by lint, feature boundaries, unit tests, coverage,
Angular budgets and the SonarQube quality gate, as the
[quality governance](/docs/default/component/engineering-standards/common/quality-governance/) standard describes.

## Standards that apply

- [Frontend Angular v1 architecture rules](/docs/default/component/engineering-standards/frontend-angular-v1/architecture-rules/)
- [Technology policy](/docs/default/component/engineering-standards/common/technology-policy/)
- [Development rules](/docs/default/component/engineering-standards/common/development-rules/)
- [Testing](/docs/default/component/engineering-standards/common/testing/)

## What it does

The web of the demo shop, one lazy feature per business feature of the
catalog: **Comprar** (`/comprar`), **Seguir mi envío** (`/envio/<order>`) and
**Recibir avisos** (`/avisos?email=`). It calls only shop-bff, under `/api/`
(the App's `backendService`). When a call fails, the page shows the chain of
failing pieces that the BFF returns, root cause last, and the question to
ask the platform (`platformctl impact <piece>`).

## Where it departs from the standard

It is a demo, so it departs from these rules of frontend-angular-v1, until it
is used as more than a demo:

| Rule | Departure |
|---|---|
| FA-005 | The data-access services call the BFF with `HttpClient` by hand instead of a client generated from `contracts/openapi.yaml` of shop-bff. |
| FA-011 | Plain CSS with design tokens (`src/styles.css`) instead of Angular Material. |
| FA-012 | Texts are in Spanish and not marked for `@angular/localize`. |
| FA-013, FA-015 | No sign-in (the shop is anonymous), no OpenTelemetry and no Playwright journeys. |

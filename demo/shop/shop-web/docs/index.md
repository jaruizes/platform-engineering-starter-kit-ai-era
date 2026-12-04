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

## Where it departs from the standard

Nothing yet. When the team decides to depart from a rule, write here which
one, why and until when.

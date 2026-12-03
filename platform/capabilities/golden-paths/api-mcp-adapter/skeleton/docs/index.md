# ${{ values.name }}

${{ values.description }}

| | |
|---|---|
| Owner | ${{ values.owner }} |
| Created from | The platform's API-to-MCP Golden Path |
| Environment | `env-${{ values.environment }}` |
| Business API | `${{ values.backendService }}`, at `http://${{ values.backendService }}:80` inside the environment |
| MCP endpoint | Private Streamable HTTP service `${{ values.name }}` (ClusterIP, not public) |

## Tools

The MCP tools are the reviewed, read-only GET operations of
`operations.json`. Add an operation only after the API owners approve it.

## Standards that apply

- [Technology policy](/docs/default/component/engineering-standards/common/technology-policy/)
- [Development rules](/docs/default/component/engineering-standards/common/development-rules/)
- [Testing](/docs/default/component/engineering-standards/common/testing/)

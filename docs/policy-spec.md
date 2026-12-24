# MCPGate Policy Spec (v1)

A policy is a JSON object (or YAML with PyYAML installed).

## Top-level fields

| Field | Type | Required | Description |
|---|---|---:|---|
| `version` | string | no | Spec version. Current: `"1"` |
| `name` | string | no | Human-readable policy name |
| `default` | string | no | `allow`, `deny`, or `require_approval` (default: `deny`) |
| `rules` | array | no | Rules. The strictest match wins: deny, then require_approval, then allow. A deny for `*` without conditions is a fallback |

## Rule fields

| Field | Type | Required | Description |
|---|---|---:|---|
| `id` | string | no | Stable rule identifier |
| `tool` | string | no | Tool name glob (`*`, `read_*`, `shell`) |
| `action` | string | yes | `allow`, `deny`, or `require_approval` |
| `when` | object | no | Argument/context conditions (all must match) |
| `reason` | string | no | Human-readable reason returned in decision |

## `when` conditions

Keys are dotted paths into the evaluation payload:
- `tool`
- `args.<name>` (e.g. `args.path`, `args.command`)

Each condition is an object with one or more operators:

```json
{"args.path": {"starts_with": "/workspace/", "not_in": ["/workspace/.env"]}}
```

Operators:
- `equals`, `not_equals`
- `in`, `not_in`
- `starts_with`, `ends_with`, `contains`
- `matches` (glob)
- `exists` (boolean)

## Evaluation semantics

1. Evaluate rules in order.
2. If a rule's `tool` glob matches and all `when` conditions match, return that rule's action.
3. If no rule matches, return `default`.
4. Unknown/missing fields should be treated as non-matching (fail closed).

## Example

See `policies/examples/default-deny.json`.

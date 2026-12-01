# Preserve external model field names

## Context

The Python naming rule flags camelCase in API models and in models used to read and write quant data. For example, `holdingDays` in `StrategyParams` is used by tracked preset JSON, persisted custom strategies, and the browser-facing strategy response. Several DTOs exist specifically to describe their HTTP contract.

## Decision

Keep the published and persisted field names as the names of boundary model fields. Apply snake_case to genuinely internal domain state. Keep the existing Ruff exceptions scoped to the boundary files.

An alias is useful when a migration removes an actual coupling, such as letting a domain model evolve independently of two published formats. Applying aliases across all these fields would add a second vocabulary and require every serializer to select the correct output mode. The existing models already express the external names directly.

## Compatibility and verification

A strategy with `"holdingDays": 20` must continue to load and save using that key, and public response and OpenAPI names must remain stable. Browser simulation selects the tracked Balanced preset through the actual strategy API. Before any future internal rename, check old JSON load/save, HTTP request validation, response serialization, OpenAPI, and rollback readability in the same slice. Document any intended change to accepted keys separately.

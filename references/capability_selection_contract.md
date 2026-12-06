# Capability selection contract

This pure-policy contract chooses one bounded, safe, local capability for a
requested operation. It never starts a worker, loads a model, changes an MCP
server, or quietly falls back to a remote provider.

| Result | Meaning | Required next action |
| --- | --- | --- |
| `available_local_capability` | One verified local route is selected. | Perform the bounded operation under its existing lease. |
| `candidate_validation_needed` | A local candidate exists but lacks isolated proof. | Run the relevant candidate gate; do not execute it as production work. |
| `unavailable_route` | A safe local capability exists but cannot currently be reached. | Repair or restore that local route; do not substitute remote work. |
| `no_safe_local_capability` | No eligible local route is declared. | Report the exact gap; do not invent a fallback. |

## Non-blocking Send rule

`send_enabled` is derived from the independently verified conversation Send
surface. An optional plugin/MCP integration failure cannot set `send_enabled`
to false when the Send route is healthy.

## Cost and fanout rule

Spark is retired. The resolver returns `max_parallel_workers=1`; higher-cost
or multi-worker work requires explicit dispatch authority and a separate
capacity decision.

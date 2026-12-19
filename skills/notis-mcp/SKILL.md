---
name: notis-mcp
description: Use when an agent accesses Notis through the hosted generic MCP server and needs the discovery, validation, execution, connection, and skill-backed guide workflow.
mcp_resource: true
mcp_skill: true
mcp_tool_patterns: []
---

# Notis MCP

## Workflow

- `notis_list_toolkits` shows connected and connectable integrations; `notis_search_tools` finds a missing capability. Reuse returned names, schemas and guides while current; `notis_describe_tools` gives the full schema when a result is ambiguous.
- When a result has `required_resource_uri`, read that resource (or `notis_fetch` it) before building the call.
- Check complex, bulk or destructive writes with `notis_validate_calls` first. Execute through the lane the server assigns: `notis_execute_read` or `notis_execute_write`; never infer read-only from a name.
- Give each write its own `idempotency_key`; reuse it only to retry the same mutation.
- `notis_connect_toolkit` returns an authorization URL for a missing cloud toolkit; give it to the user and retry once they finish.

## Long-running work

Use `notis_ask` for a persistent Notis conversation or a capability beyond this client. Clients with the `io.modelcontextprotocol/tasks` extension get a task handle: poll `tasks/get`, answer `input_required` with `tasks/update`, stop with `tasks/cancel`. Others get the conversation details and check it with `LOCAL_NOTIS_CONTROL_THREADS`. Each Space also serves its API functions at `/spaces/{space_id}`.

## Guides

`notis://docs/*` resources come from the Notis skills; prefer the URI returned with a tool. Main ones: `notis://docs/notis-query` (databases), `notis://docs/notis-automation` (reminders, automations), `notis://docs/notis-spaces` (Spaces, sharing, Store), `notis://docs/notis-work-in-comment` (Space comments) and `notis://docs/notis-cli` (the CLI equivalent). Clients with the `io.modelcontextprotocol/skills` extension also receive the hosted Notis playbooks natively through `skills/list`, `skills/get`, and `resources/read` (`skill://*`).

## Make a Space

1. Create it with `LOCAL_NOTIS_MANAGE_SPACE` (`operation: "create"`).
2. In the same turn, have Notis build the views with `LOCAL_NOTIS_CONTROL_THREADS` (`action: "create"`, agent Notis, medium intelligence unless the user says otherwise). Its instructions carry the Space ID and URL and every date, place and choice from your conversation, which Notis cannot read.
3. Reply with the Space link and say Notis is building the views. Do not wait or report them done; check with `action: "request"` and the `request_id` only when asked.

Never stop at an empty Space or say Notis cannot fill Spaces from here.

## Boundaries

- Never invent tool names or arguments; treat cursors and IDs as opaque. Keep secrets out of queries and arguments unless the tool requires them.
- Local builds, files, shell, desktop controls, Local MCP and credentials are not reachable here; Local MCP is set up in Notis Desktop (every plan, including Free).

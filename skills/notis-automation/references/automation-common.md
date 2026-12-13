## Automations (trigger -> business logic)

An automation runs its `prompt` as a real agent turn when its trigger fires. Tools:

| Tool | Purpose |
|---|---|
| `LOCAL_NOTIS_INSERT_AUTOMATION` | Create an automation |
| `LOCAL_NOTIS_UPDATE_AUTOMATION` | Change fields (not `trigger_type`) |
| `LOCAL_NOTIS_LIST_AUTOMATIONS` | Browse/search existing automations |
| `LOCAL_NOTIS_GET_AUTOMATION` | Read one automation in full |
| `LOCAL_NOTIS_RUN_AUTOMATION` | Fire it now (manual / test run) |
| `LOCAL_NOTIS_LIST_AUTOMATION_RUNS` | See past runs and whether delivery happened |
| `LOCAL_NOTIS_GET_AUTOMATION_RUN` | Inspect one run |
| `LOCAL_NOTIS_DELETE_AUTOMATION` | Remove it |
| `LOCAL_NOTIS_LIST_INTEGRATION_TRIGGERS` | Discover available integration triggers + config schemas (call before building an `integration` automation) |

Common `LOCAL_NOTIS_INSERT_AUTOMATION` fields:

- `prompt` (required) — the instruction the agent runs when the trigger fires (max 5000 chars). Keep it thin, present-tense, single-run; cite a skill for real logic. Follow the two prompt rules above: **no delivery destination, no recurrence wording.** When the run saves its work (rows, a note, files, drafts), do not ask for a full report in the thread: the run replies with a short summary and links by default.
- `trigger_type` (required) — one of `schedule`, `one_time`, `webhook`, `integration`, `database`. Cannot be changed later.
- `name` (optional) — short label.
- `channel` / `channel_account_id` (optional) — **where the result is delivered**; defaults to the current channel. This is the one and only place delivery is set.
- `keep_context` (optional, default true) — `true` reuses a single pinned thread across runs; `false` starts a fresh thread each run. Leave it out: pass `false` only when the user said runs should not remember earlier ones, never by your own judgment.
- `thread_id` (optional) — leave it out: a Manager automation that keeps context joins the conversation you create it from, so its runs and replies land there. Pass another of the user's conversation ids (same channel) to use that one, or `"none"` when the user wants its runs in a conversation of their own. On `LOCAL_NOTIS_UPDATE_AUTOMATION`, a conversation id attaches an existing automation to it from the next run on, and `"none"` detaches it.
- `intelligence_mode` (optional) — `auto` (default), `low`, `medium`, or `high`.

`LOCAL_NOTIS_INSERT_AUTOMATION` returns `automation_id`, the portal URLs, and — for webhooks — the `webhook_url`. Surface those to the user.

### Running, verifying, updating

- `LOCAL_NOTIS_RUN_AUTOMATION` fires immediately and returns a `run_id`. Use it only when the actual effects of a run are authorized. For a configuration change, verify the saved trigger and settings from the receipt or the exact automation.
- `LOCAL_NOTIS_LIST_AUTOMATION_RUNS` shows whether each run produced a delivered message (`delivery_detected`) — use it to confirm an automation actually works.
- `LOCAL_NOTIS_UPDATE_AUTOMATION` changes any field except `trigger_type`; set `status` to `paused`/`active` to disable/enable. Automations synced from a team template (`automation_template_id` present) lock `name`, `prompt`, `allowed_agents`, `intelligence_mode` and `keep_context`, which follow the template; tell the user to duplicate it to edit them.
- `links` lists the automation in Spaces the user edits: `LOCAL_NOTIS_INSERT_AUTOMATION` takes `links.add` (the automation is created in the first Space's tree), `LOCAL_NOTIS_UPDATE_AUTOMATION` takes `add` and/or `remove` with a stable `request_id`, alone or with other fields (links change first; the result says exactly what changed). A move is one add plus one remove. `LOCAL_NOTIS_GET_AUTOMATION` returns the current `links` with each `binding_id`/`binding_revision`; removing the last available link keeps it as the user's own automation, paused if it was active.
- An Editor of a Space that lists an automation can change its prompt, name, schedule, status and run preferences without owning it. Only the person who set it up can change its connection (`channel`, `channel_account`, integration or database trigger); the automation keeps running as its owner.

---

---
name: notis-automation
description: Use when the user wants to schedule, automate, trigger, or be reminded of anything — "remind me…", "every morning…", "in two hours…", "when a new Gmail arrives", "when this record changes", "post a weekly summary". Decides between a reminder, an automation, and a skill, and builds the correct payloads.
mcp_resource: true
mcp_skill: true
mcp_tool_patterns: ["LOCAL_NOTIS_*REMINDER*", "LOCAL_NOTIS_*AUTOMATION*", "LOCAL_NOTIS_LIST_INTEGRATION_TRIGGERS"]
mcp_references: ["references/reminders.md", "references/automation-common.md", "references/schedule.md", "references/one-time.md", "references/webhook.md", "references/integration.md", "references/database.md", "references/skill-business-logic.md"]
---

# Notis Automation Skill

Three building blocks:

```
trigger  ->  automation  ->  business logic (often a skill)
time     ->  reminder     ->  static message
```

- A **reminder** delivers fixed text at a time or on a schedule. No agent run, no tools, no computed content.
- An **automation** binds a trigger (`schedule`, `one_time`, `webhook`, `integration`, `database`) to a `prompt` the Notis agent runs as a full turn.
- A **skill** holds reusable, non-trivial procedure. The automation prompt cites it (`/skill-name`) and states the outcome; it does not carry the procedure itself.

Tools: the `LOCAL_NOTIS_*REMINDER*` and `LOCAL_NOTIS_*AUTOMATION*` families, `LOCAL_NOTIS_LIST_INTEGRATION_TRIGGERS`, `LOCAL_NOTIS_CREATE_SKILL` / `LOCAL_NOTIS_UPDATE_SKILL`, and `LOCAL_NOTIS_DATABASE_GET_DATABASE` for database triggers.

## Choosing

- Anything that needs thinking, tools, data or computed text is an **automation**. Fixed text is a **reminder**.
- "Later" alone does not mean reminder: a future task with work is a `one_time` automation; a future fixed message is a `one_time` reminder.
- If an automation prompt is turning into a long procedure, move it into a skill and cite it.

## Rules

- **Delivery is the `channel` (and `channel_account_id`), never the prompt.** Keep "send me", "post to Slack", "email me", "reply in this thread" out of the prompt.
- **Timing is the trigger, never the prompt.** A prompt saying "every morning" or "set up a daily…" can make the run create another automation. Write one present-tense action for this run: "Compile a digest of emails received since yesterday." with `cron_expression: "0 8 * * *"`.
- **Quiet runs are the default.** A run with nothing the user needs to see ends without a message (Test runs always answer). Do not write "send nothing if nothing new" or invent markers such as "NO_REPLY". Only when the user wants a message every run, end the prompt with a plain sentence saying so.
- **Identifiers come from discovery.** Integration providers, `triggerName`s, `connectedAccountId`s, channel accounts, `database_id`s and `property_id`s come from the list/get tools, not memory. One match: use it; several: ask which; none: ask or defer.
- **Resolve timing.** A schedule needs a concrete cron; a one-time item needs a future ISO 8601 timestamp with timezone.
- **Avoid duplicates.** If the user may already have a similar item, check the list tool once; the reminder insert result already returns `active_reminders`, so check those rather than listing again.
- **Confirm in plain words, then create.** Recap trigger and action in one line (no tool names or JSON), create it, then give the portal URL (and webhook URL, if any).

## Task guides

Read reminders alone for a fixed message, or automation-common plus one trigger guide. Hosted MCP: `notis://docs/notis-automation/references/<file>.md`.

- [Reminders](references/reminders.md)
- [Automations: fields, runs, updates](references/automation-common.md)
- [Trigger: schedule](references/schedule.md)
- [Trigger: one_time](references/one-time.md)
- [Trigger: webhook](references/webhook.md)
- [Trigger: integration](references/integration.md)
- [Trigger: database](references/database.md)
- [Skill as business logic](references/skill-business-logic.md)

## Automations (trigger -> business logic)

`LOCAL_NOTIS_INSERT_AUTOMATION` fields:

- `prompt` (required, max 5000 chars): the work for one run, citing a skill for real logic. When the run saves its work (rows, a note, files, drafts), do not ask for a full report in the thread: the run replies with a short summary and links by default.
- `trigger_type` (required): `schedule`, `one_time`, `webhook`, `integration` or `database`. Cannot be changed later.
- `channel` / `channel_account_id`: where results are delivered; defaults to the current channel.
- `keep_context` (default true, one pinned thread across runs): pass `false` only when the user said runs should not remember earlier ones.
- `thread_id`: omit it so a Notis Bot, Inbox, Slack or Email automation keeping context joins the matching conversation it was created from; pass another same-channel conversation id, or `"none"` for its own. On update, an id attaches from the next run and `"none"` detaches.
- `name`, `intelligence_mode` (`auto` default, `low`, `medium`, `high`).
- `untrusted_input` (default `false`): set `true` when the automation faces Lethal Trifecta (prompt-injection) risk from content outside the user's trust circle — emails, WhatsApp/SMS/DMs from outsiders, support tickets, user bug reports, external/user-submitted webhooks, or public web scraping / browsing external sites. Leave `false` for internal tools, the user's/team's own data, or self-contained scheduled jobs.

### Running, updating, linking

- `LOCAL_NOTIS_RUN_AUTOMATION` fires a real run now; use it only when its effects are authorized. `LOCAL_NOTIS_LIST_AUTOMATION_RUNS` shows `delivery_detected` per run.
- `LOCAL_NOTIS_UPDATE_AUTOMATION` changes anything but `trigger_type`; `status` `paused`/`active` disables/enables. Automations from a team template (`automation_template_id`) lock `name`, `prompt`, `allowed_agents`, `intelligence_mode`, `keep_context`, `event_filter`, `autonomy_policy` and `untrusted_input`; the user duplicates it to edit them.
- `links` lists the automation in Spaces: insert takes `links.add` (created in the first Space's tree); update takes `add`/`remove` with a stable `request_id`. `LOCAL_NOTIS_GET_AUTOMATION` returns current links with `binding_id`/`binding_revision`. Removing the last link keeps it as its owner's automation, paused if it was active.
- Only the person who set an automation up changes, runs or deletes it. A Space Editor reads it and can duplicate it: read it with `LOCAL_NOTIS_GET_AUTOMATION`, then create their copy with `LOCAL_NOTIS_INSERT_AUTOMATION`, keeping `event_filter`, `autonomy_policy` and `untrusted_input`, with their own channel and connections. Anything else returns `automation_read_only`: offer the copy.

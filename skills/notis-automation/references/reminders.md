## Reminders (fixed message delivery)

A reminder sends a static `message` (max 5000 chars) verbatim, with no agent run. Computed content means an automation instead.

- `trigger_type`: `schedule` (with `cron_expression`, 5 fields, at most hourly) or `one_time` (with `expires_at`, future ISO 8601 with timezone). Cannot be changed later.
- `channel`: `manager`, `whatsapp`, `slack`, `telegram`, `imessage`, `sms` or `email`; defaults to the current one. `channel_account` / `channel_account_id` when the user has several accounts there.

```json
{"trigger_type": "schedule", "message": "Stand up and stretch.", "cron_expression": "0 14 * * 1-5", "channel": "whatsapp"}
```

The insert returns `reminder_id` and the user's `active_reminders`: if one duplicates the new reminder, delete the duplicate. Update can change `message`, `channel`, `status` (`active`/`paused`) and the timing field of its type (never `expires_at` on a schedule reminder). Delete is a soft delete.

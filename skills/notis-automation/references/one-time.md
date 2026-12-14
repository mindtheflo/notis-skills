### Trigger type: one_time (work in the future)

One future run that does real work; `expires_at` is a future ISO 8601 timestamp with timezone. A fixed message is a one-time reminder instead.

```json
{"trigger_type": "one_time", "name": "Draft launch recap", "expires_at": "2026-06-20T18:00:00-07:00",
 "prompt": "Draft the launch recap from today's notes."}
```

### Trigger type: one_time (reminders and future work)

One future run, whether a simple reminder or real work; `expires_at` is a future ISO 8601 timestamp with timezone. For a simple reminder, set `keep_context: true`, `autonomy_policy: "autonomous"`, and phrase `prompt` clearly as a reminder (e.g. `"Remind the user: Call Sarah."`).

```json
{"trigger_type": "one_time", "name": "Draft launch recap", "expires_at": "2026-06-20T18:00:00-07:00",
 "prompt": "Draft the launch recap from today's notes."}
```

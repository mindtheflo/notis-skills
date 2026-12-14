### Trigger type: schedule (recurring)

5-field cron, at most hourly. No `expires_at` (one-time only); stop it by pausing or deleting.

```json
{"trigger_type": "schedule", "name": "Weekly deal recap", "cron_expression": "0 9 * * 1",
 "prompt": "Run /weekly-deal-recap for last week and produce the summary.", "channel": "slack"}
```

`0 * * * *` hourly · `0 9 * * *` daily 09:00 · `0 9 * * 1-5` weekdays 09:00.

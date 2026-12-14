### Trigger type: webhook (inbound HTTP)

No trigger config. The insert returns a `webhook_url` to POST to; give it to the user.

```json
{"trigger_type": "webhook", "name": "Lead intake",
 "prompt": "A new lead was posted to this webhook. Enrich it with /lead-intake and add a row to the CRM database."}
```

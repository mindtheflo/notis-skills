### Trigger type: integration (connected app events)

`LOCAL_NOTIS_LIST_INTEGRATION_TRIGGERS` is the authoritative catalogue: it returns providers, toolkits, valid `triggerName`s, each `config_schema` and the user's `connectedAccountId`s. Use its exact values, ask which account when there are several, then call `LOCAL_NOTIS_INSERT_AUTOMATION` directly. PostForMe events are provider webhooks, not Composio actions, so no `COMPOSIO_SEARCH_TOOLS` step is needed. PostForMe offers post created, updated, deleted, publish-result-created and account-updated (not account-created).

```json
{
  "trigger_type": "integration",
  "name": "Auto-file new emails",
  "prompt": "A new email arrived. Classify it with /email-triage and file the action items.",
  "integration_trigger_config": {
    "provider": "composio",
    "toolkit": "GMAIL",
    "triggers": [{"provider": "composio", "toolkit": "GMAIL", "triggerName": "GMAIL_NEW_GMAIL_MESSAGE",
                  "config": {"label": "inbox"}, "connectedAccountId": "ca_xxx"}]
  }
}
```

PostForMe uses the same shape with `"provider": "postforme"`, a toolkit such as `LINKEDIN`, a `triggerName` such as `social.post.created`, an `spc_…` account id and `"config": {}`.

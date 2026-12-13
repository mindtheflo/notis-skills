## The skill-as-business-logic pattern

Use an existing skill when it covers the outcome. For new or changed reusable
logic, follow `notis-skill-creator` to preserve the exact identity and bundle.
Keep the trigger and delivery channel in automation settings. Put meaningful
success criteria, permissions and recovery limits in the skill. If the run
encounters a missing input, denied access or unusable result, report the
specific problem. A private `report_run_problem` receipt, when available,
does not replace telling the user about unresolved work.

Worked example — "Every Monday, summarize last week's closed deals and post to Slack":

1. **Logic → skill.** If no skill covers it, author one by following `notis-skill-creator` and saving it through the authorized writer. The skill `SKILL.md` holds the real procedure: which database to query, how to filter to last week's closed deals, and the summary format.
2. **Trigger + delivery → automation.** Create a `schedule` automation whose `prompt` cites the skill, and set the delivery channel on the `channel` field — not in the prompt:

   ```json
   {
     "trigger_type": "schedule",
     "name": "Weekly deal recap",
     "cron_expression": "0 9 * * 1",
     "prompt": "Run /weekly-deal-recap for last week and produce the summary.",
     "channel": "slack",
     "channel_account_id": "channel_slack:acme#T123"
   }
   ```

   The cron carries the "every Monday"; the channel carries "to Slack". The prompt carries neither.
3. **When the trigger fires**, Notis injects the cited skill's full `SKILL.md` as the workflow and executes it, then delivers the output to the configured channel. The automation stayed thin; the logic stayed reusable.

Use the same pattern for webhook, integration, and database automations: the trigger differs, but the `prompt` should still hand off to a skill for any non-trivial work. Reach for an inline prompt only when the action is a single, self-evident instruction.

---

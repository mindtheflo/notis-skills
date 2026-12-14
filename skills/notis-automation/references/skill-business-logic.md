## The skill-as-business-logic pattern

The trigger and delivery channel live on the automation; the reusable procedure (which data, which filters, which format, success criteria, permissions, recovery limits) lives in a skill. Use an existing skill when it covers the outcome; author or change one by following `notis-skill-creator`.

"Every Monday, summarize last week's closed deals and post to Slack" becomes a `/weekly-deal-recap` skill plus a schedule automation with `cron_expression: "0 9 * * 1"`, `channel: "slack"` and the prompt "Run /weekly-deal-recap for last week and produce the summary." When it fires, Notis loads the cited skill and delivers the output to the channel.

The same applies to every trigger type. Keep an inline prompt only for a single self-evident instruction. When a run hits a missing input, denied access or an unusable result, it tells the user the specific problem; a private `report_run_problem` receipt does not replace that.

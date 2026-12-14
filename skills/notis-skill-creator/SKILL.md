---
name: notis-skill-creator
description: Use when creating, updating, testing or packaging a reusable Notis skill.
---

# Notis Skill Creator

Turn a recurring request into a skill other runs recognize and complete. Work from the user's examples and existing work; ask only for decisions that change the result, authority or destination.

## Writing the skill

`SKILL.md` starts with YAML frontmatter: a kebab-case `name` and a short `description` that says when to use it and sets it apart from nearby skills.

```markdown
---
name: weekly-deal-recap
description: Use for a summary of closed deals over a specified period.
---

Summarize closed deals in the requested period for the sales lead: count, total
by currency and links to the records. Keep unknown amounts separate; label totals
partial if a page of deals was unavailable.
```

- State the outcome, who needs it, the essential inputs and what proves it is done. Fix an order only for real dependencies (approval before sending, data integrity) and say why.
- Leave method to the agent: no boosters, forced self-reviews or step scripts.
- Prefer general tools. Deterministic work goes in `scripts/`, on-demand detail in `references/`, templates in `assets/`.
- Keep approvals, read-only modes and limits. For unattended work, report environment problems with `report_run_problem` when available.

## State and intelligence

Account skills may run on a backend with no persistent files: keep history, progress and approvals in a Notis database (`notis-query`), deliverables in documents or views, and scratch files outside the skill folder, which sync uploads. Do generation and research with the current agent; direct model API scripts need the user's explicit authorization. When a level matters, request `low`, `medium` or `high` and resolve it through `LOCAL_NOTIS_GET_INTELLIGENCE_POLICY` (see `notis-cli`).

## Saving

Resolve the exact Skill ID or Space binding (`notis skills list` or `LOCAL_NOTIS_LIST_SKILLS`; names repeat). A linked skill changes in every Space that links it; curated skills are read-only.

```bash
notis skills read <skill-id> --files   # or --target '{"space_id":"<space>","binding_id":"<binding>"}'
notis skills update ./edit.json --request-id <key>
notis skills create ./new.json --request-id <key>
```

An update carries the read's `target` and `version` plus `skill_md` (only `SKILL.md`) or `files` (full bundle, base64 by path); a create carries `name`, `description`, `skill_md` or `files`, and optionally a `destination`. Repeat the same request and key after an uncertain reply; on a conflict, re-read, merge and use a new key. Never switch owner or duplicate a skill to get past a denied edit.

## Evidence

Check frontmatter, referenced files, and a request that should trigger the skill beside one that should not; compare outcomes on the same inputs when changing a workflow. Give the user the skill link.

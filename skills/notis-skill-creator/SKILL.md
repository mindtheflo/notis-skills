---
name: notis-skill-creator
description: Use when creating, updating, testing or packaging a reusable Notis skill.
---

# Notis Skill Creator

Turn a recurring request into a skill that other runs can recognize and complete.
Use the user's examples and existing work. Ask only for missing decisions that
change the result, authority or destination.

## What belongs in the skill

`SKILL.md` starts with YAML frontmatter. Give it a kebab-case name and a short,
specific trigger that distinguishes it from nearby skills.

```markdown
---
name: weekly-deal-recap
description: Use for a summary of closed deals over a specified period.
---

Summarize closed deals in the requested period for the sales lead. Include
the count, total by currency and links to the source records. Preserve unknown
amounts separately. If a page of deals was unavailable, label the totals partial.
```

- State the outcome, who needs it, essential inputs and what proves completion.
  Prescribe order only for dependencies such as authorization before sending,
  data integrity, or a checklist whose coverage matters. Explain those constraints.
- Let the agent adapt to current evidence and the surrounding project. Ask for
  decisions and supporting facts. Omit private reasoning exercises, emphatic
  effort instructions and routine intermediate reviews.
- Prefer existing general tools. Keep specialized operations that enforce
  permissions, preserve state or measurably improve results. Use `scripts/`
  for deterministic work, `references/` for detail needed on demand and
  `assets/` for templates. Reference files by their relative paths.
- Keep related work together. Delegate when a different capability, isolated
  context or genuine independence helps and the user allows it. Share relevant
  results. Avoid repeating a lookup or assigning a team by default.
- Say when speed or thorough coverage matters. Use actual limits provided by
  the runtime. Continue authorized work past a plan or partial result. Respect
  approvals, read-only modes, cancellation and enforced limits.
- Check the finished outcome. Reuse receipts that already establish it. On a
  mismatch, return the specific failure and expected result, limit recovery
  attempts and reconcile uncertain writes before repeating them. For unattended
  work, record environment problems privately when `report_run_problem` is
  available. Surface unresolved issues in the outcome.

## Durable state and effort

Account skills can run on a backend without persistent local files. Keep history,
progress and approvals in a suitable Notis database. Use `notis-query` to select
the authorized schema and writer. For a new database, define the record key,
fields, Space link and main view. Save user deliverables to accessible documents
or views. Scripts use temporary scratch outside the skill directory because sync
uploads that directory.

Use the current agent for generation, research and classification. Direct model
API scripts require the user's explicit authorization. For a job needing a
specific level, use the live `LOCAL_NOTIS_GET_INTELLIGENCE_POLICY` contract
and the actual harness. Resolve model and effort together. Honor explicit
invocation overrides without changing account defaults. For shallow results
try a supported higher effort within budget before adding process instructions.
A fixed harness can inherit and disclose a mismatch. A launcher that needs an
exact selection stops before side effects if the mapping is unavailable.
Keep media engine selection with the discovered capability. Record the actual
model from its receipt when provenance is required.

## Save the intended resource

Use the current exact Skill ID or Space binding. When unknown, resolve identity,
editability, owner and links through `notis skills list` or `LOCAL_NOTIS_LIST_SKILLS`.
Names can repeat. A linked skill changes in every Space that links it. Preserve
assignments, settings, links and unrelated files. Curated content is read-only
here. Maintainers edit product sources in `server/skills/` or project skills in
`.agents/skills/`, following the repository's ownership and release guidance.

With the CLI, read the current bundle for an edit. Choose the matching selector.

```bash
notis skills read <skill-id> --files
notis skills read --target '{"space_id":"<space>","binding_id":"<binding>"}' --files
```

- **Update** with a JSON file containing the exact `target` and `version` from
  that read. Use `skill_md` to replace only `SKILL.md`, preserving other files,
  or `files` with the complete bundle as base64 by path including `SKILL.md`.
- **Create** only for a new skill. Include `name`, `description` and either
  `skill_md` or `files`. Use the standalone default or an authorized
  `destination` with `space_id`, `alias` and current `revision`.

Validate first with `notis skills update ./edit.json --request-id <key> --dry-run`
or `notis skills create ./new.json --request-id <key> --dry-run`. Save with the
same input and key without `--dry-run`. Reuse the exact request on an uncertain
reply. On a conflict, read the current version and merge intentionally before
submitting a revised request with a new key. In native tool environments follow
the available create or update schema for the same resource. Never switch owner
or create a duplicate to get past a denied edit.

## Evidence

Check frontmatter, referenced files and an example that should trigger the
skill alongside a nearby request that should not. Compare representative
outcomes and measured cost on the same inputs when changing an existing
workflow. Use fixtures for consequential actions. Report unmeasured costs as
unknown. Use the returned identity and revision to verify the saved result.
Read the bundle when the receipt cannot establish file preservation. Give the
user the skill link. Verify discovery separately if local availability matters
because Desktop sync is optional. Export a zip only when requested.

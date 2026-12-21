# Skills Sync

This is the canonical reference for Notis skill sync mechanics.

Use this doc when the work is about:

- publishing repo-maintained skills from `server/skills` to OpenAI and `curated_skills`
- understanding channel-specific curated skill metadata for beta and production
- debugging CLI-owned sync between Portal-managed skills and local agent folders
- changing how local skills are pushed, pulled, written, deleted, or symlinked

For product lifecycle decisions such as whether a skill is custom, curated, community, or synced, start with [Notis Skills Lifecycle](./notis-skills-lifecycle.md).

The isolated Spaces migration uses the same native Skill identity/content writer
for direct and Space edits (`notis skills read|create|update`). Moving or removing
a resource link is not permission to replace that Skill's local files or reset
personal enabled/agent-target settings. Shared authoring discovery and automatic
agent execution/sync inventories are distinct authority surfaces: listing a
Space-only Skill must not implicitly auto-mount it into every local agent.

## Two Sync Paths

Notis has two separate skill sync systems:

- Curated skill publishing sync: `server/skills/sync_notis_skills.py` packages repo-maintained and selected upstream skills, creates or versions OpenAI skills, and updates channel fields in `curated_skills`.
- CLI local-agent sync: the npm CLI owns the engine that mirrors a signed-in user's Portal skills into local folders and maintains agent-specific symlinks for Notis, Claude Code, Cursor, and Codex. Electron bundles that same engine and acts only as its long-running scheduler.

Do not mix these paths:

- Curated publishing sync is an operator/deployment workflow for shared catalog skills.
- CLI local-agent sync is the end-user workflow for installed skills on one authenticated local account.

Public distribution is a third, read-only output rather than another runtime
sync path. `.github/workflows/sync-public-repositories.yml` mirrors every
tracked `server/skills/<name>/` folder to
[`mindtheflo/notis-skills`](https://github.com/mindtheflo/notis-skills) after a
push to `nightly`. The monorepo stays canonical; the public repository is replaced
from generated tracked-file snapshots and must not be edited directly. This
layout exposes every skill as `skills/<name>/SKILL.md` for skills.sh indexing.
The generated public repository CI validates the full collection and performs
an ephemeral all-skills install after each push. skills.sh uses that install
telemetry to refresh its cached repository index, so newly mirrored skills do
not require a manual indexing task.

## Curated Publishing Sync

Repo-maintained product skills live in `server/skills/<name>/` with `SKILL.md` at the skill root.

The publishing CLI is:

```bash
python3 server/skills/sync_notis_skills.py sync [skill ...] --channel beta|production
python3 server/skills/sync_notis_skills.py recorded --channel beta|production --json
```

Required environment:

- `OPENAI_API_KEY` (for `sync`)
- `SUPABASE_SUBDOMAIN` and `SUPABASE_SERVICE_KEY`, unless `--skill-ids` is used

`recorded` only reads: it prints the commit each published skill was last published from on that channel, and needs just the two Supabase values. The release uses it to work out which skills changed ([Automated Sync](#automated-sync)).

Important flags:

- `--channel beta|production` chooses which channel-specific fields are updated. A run only ever writes the fields for the one channel you pass (production also mirrors the legacy base fields, see [Channel Fields](#channel-fields)). There is no dev channel: the local dev stack reads beta's skills.
- `--bootstrap` creates missing OpenAI skills and inserts or updates `curated_skills` rows when `openai_skill_id` is missing. **Required for the first publish of a brand-new skill** (which has no `curated_skills` row yet); after that, plain `sync` versions the existing skill. Bootstrap works on either channel: the insert seeds the `NOT NULL` base `skill_md`, so a first publish can go straight to `beta` without touching production. **The release never bootstraps** (see [Automated Sync](#automated-sync)).
- `--from claude` includes the upstream document skills from `anthropics/skills`: `docx`, `pdf`, `pptx`, and `xlsx`. Where git is missing (a Render job), they come from a pinned tarball of that repository (`ANTHROPICS_TARBALL_SHA` in the script) instead of a clone. The release does not publish them.
- `--skip-unchanged` skips a skill whose folder is unchanged since the commit recorded for the channel. It needs git and a work tree, so it refuses to run without them; the release never passes it and publishes the exact list CI computed instead.
- `--skill-ids name:skill_id,...` syncs against explicit OpenAI skill ids without querying Supabase.
- `--source-sha <sha>` records the source commit alongside the channel sync metadata.
- `--dry-run` builds the intended sync plan without writing to OpenAI or Supabase.

The script discovers repo-maintained skills dynamically: **every `server/skills/<name>/` folder that contains a `SKILL.md`** (`discover_repo_skills`). Adding a new skill folder makes it syncable with no script edit. A subset — `DEFAULT_OUR_SKILLS` in the script — is marked `is_default = true` on bootstrap, which auto-installs it for eligible users; experimental/opt-in skills are intentionally left out of that set.

`notis-spaces` is in that default subset, so it is auto-installed for every user. It also owns the report and saved-HTML guidance in [`references/reports.md`](../server/skills/notis-spaces/references/reports.md); there is no separate `notis-reports` skill. `notis-feedback` is not in the default auto-install subset; it is an opt-in entrypoint to the [shared feedback reference](../server/skills/notis-spaces/references/context.md).

### Access metadata

A curated skill can declare independent visibility and billing requirements in
its `SKILL.md` frontmatter:

- `feature_flag: <key>` syncs to `required_feature_flag` and hides the skill
  unless the flag is on for the user.
- `required_entitlements: [...]` syncs to `required_entitlements`. Omission is
  `[]`, and legacy `skills` entries are dropped because Skills ship on every
  tier. Missing access to a declared additional capability keeps the catalog
  entry locked and excludes the skill from install, sync pull, and runtime
  injection.

The baseline `skills` entitlement applies to the complete per-user sync pull,
including custom, community, local, and curated installs. Since the 2026-08
pricing re-cut that baseline is satisfied on **every tier, including FREE**, so
sync is always allowed for a signed-in user; the resolution path and its
failure modes below are unchanged and still load-bearing for outages.
Per-curated-skill requirements are additional constraints; they do not replace
the baseline.

The sync validates both fields against canonical metadata before publishing a
new OpenAI version. See [Notis Skills Lifecycle → Gate a curated skill on a
feature flag](./notis-skills-lifecycle.md#gate-a-curated-skill-on-a-feature-flag)
for the full mechanism and deploy ordering.

### Channel Fields

Curated skill content is channel-scoped through `server/lib/curated_skill_channels.py`.

The sync script writes these fields on `curated_skills`:

- `skill_md_<channel>`
- `openai_skill_version_<channel>`
- `openai_skill_source_sha_<channel>`
- `openai_skill_synced_at_<channel>`

Production sync also mirrors the legacy base fields:

- `skill_md`
- `openai_skill_version`

Runtime resolution (`resolve_curated_skill_channel`) picks the channel:

- `beta` when the server is running in a development environment (the local dev stack has no channel of its own)
- `beta` for nightly users (`users.release_channel = 'nightly'`, read by `server/lib/release_channels.py::is_nightly_user`; Labs switches do not pick the channel). The content channel keeps its historical name `beta`, as do the `skill_md_beta` columns.
- `production` otherwise

Then `hydrate_curated_skill_row` uses that channel's field **if set**, otherwise falls back to the base `skill_md` / `openai_skill_version`. Two consequences worth internalizing:

- The base `skill_md` column is `NOT NULL`, so every curated skill always has base content that production users fall back to. Bootstrap seeds it on every channel; production sync also mirrors it.
- **Channels scope *content*, not *access*.** A channel never hides a skill from a cohort — visibility is controlled by the feature flag (`required_feature_flag`) and `is_default`, not by which channel fields are populated. "Release to beta only" in the access sense means gating on a beta-scoped flag, not syncing only the beta channel.

### Publishing Rules

When syncing an existing curated skill, the script:

1. Packages the skill folder as a zip rooted at the skill name.
2. Creates a new OpenAI skill version.
3. Sets the OpenAI default version only for the `production` channel.
4. Updates the channel-specific `curated_skills` fields.

When bootstrapping a missing curated skill, the script:

1. Creates the OpenAI skill.
2. Stores the returned `openai_skill_id`.
3. Writes the channel-specific `skill_md` and version fields, plus the base
   `skill_md` (so the `NOT NULL` constraint is satisfied on any channel),
   `required_feature_flag`, `required_entitlements`, `category`, `is_default`,
   and `sort_order`.

For upstream `skill-creator`, the sync script renames it to `notis-skill-creator` and adapts the upstream packaging instructions to the Notis create-skill flow.

### Automated Sync

Curated skills publish after each release, never on a push of their own. Once `.github/workflows/temporal-release.yml` has made a merged commit live on `beta` or `production` (only while that environment's release flag is on), its `post-release` job runs `scripts/render_post_release_jobs.py`, which starts Render one-off jobs on that environment's Temporal worker. A job runs the worker's latest build with the keys Render already holds, so CI keeps only the Render key:

1. A `read` job runs `recorded` for the channel.
2. CI compares each recorded commit with the released one in git (Render builds carry no history) and keeps the skills whose `server/skills/<name>/` folder changed. An unknown or unreachable recorded commit counts as changed, and a skill a newer release already published is never taken back to an older version.
3. A `publish` job checks it runs the released commit (`RENDER_GIT_COMMIT`), runs `sync <names> --channel <environment> --source-sha <commit>`, then syncs the voice prompts. When a newer merge already replaced the build, the job skips and that merge's own run publishes.

The release run shows one line for skills and one for voice: published, unchanged, skipped or failed. A failure turns its own line red while the release stays green, and the next release (or a catch-up) publishes what it missed, because the comparison always starts from what the channel last recorded.

The release only versions skills that already have a `curated_skills` row. It never passes `--bootstrap` (bootstrap a brand-new skill by hand once, see the flags above) or `--skip-unchanged`, and it does not publish the upstream `anthropics/skills` skills.

`.github/workflows/post-release-catch-up.yml` ("catch up now") is the one manual run that publishes: it does the same for the commit an environment serves right now, and refuses a release that is still deploying or a worker build newer than the live release. `.github/workflows/sync-curated-skills.yml` is only a read-only preview: it validates the selected skills at an exact commit, holds no credentials and contacts neither OpenAI nor Supabase. See [Releases](ci.md#releases) for when the release publishes.

Frontmatter validation imports the server entitlement catalog, which pulls in the billing stack, so the sync needs the full server requirements; the Temporal worker build installs them. From August to October 2026 the CI sync job installed only three packages, the script crashed on that import, and the default shell hid the crash, so runs passed while syncing nothing. After a long gap, compare `curated_skills.openai_skill_version_<channel>` with the release history instead of trusting a green run.

Channel is determined by trigger:

| Trigger | Channel | Source content |
| --- | --- | --- |
| Release of a merge to `nightly` | `beta` | the released commit |
| Release of a merge to `stable` | `production` | the released commit |
| Catch up now, `environment: beta` or `production` | that channel | the commit that environment serves |
| Preview (`sync-curated-skills.yml`) | none, read only | a branch head or an exact commit |

So the normal promotion path is: check the change with `--dry-run` or the preview, merge to `nightly` (its release publishes the beta channel), then merge to `stable` (its release publishes the production channel).

### Publishing Verification

Focused test coverage lives in:

```bash
python3 -m unittest server/tests/test_sync_notis_skills.py
python3 -m unittest server/tests/test_curated_skill_channels.py
```

For broader Notis test selection and smoke workflows, use the installed Coding Skill `notis-tests`.

## Local-Agent Sync

The CLI owns local-agent sync. `notis skills sync` works without Desktop and a
manual run always reconciles account skills. Electron runs the same CLI-owned
engine with repeat semantics at startup, after authentication, after
resume/unlock, and every five minutes while it is running. Only those repeating
runs honor the account's `sync_enabled` preference. On the cloud computer Notis
publishes the account's skills itself, so `notis skills sync` skips account sync
there and only removes agent links left dangling by a replaced skill folder.

The preference defaults to `false` when no settings row exists. After the user
explicitly enables it, repeating Desktop runs refresh account skills. When it
is off, the repeating invocation exits before pulling, gathering, deleting,
writing, or relinking skills for the current account. A linking run still
removes Notis-managed agent links that point into a different account's mirror,
so a change of CLI default cannot expose the previous account's skills. Neither
account's mirror is changed. Manual CLI sync remains available.

#### Agent folders follow the CLI default

Only the CLI default's account (the active profile, `notis profile use`) links
skills into the agent folders. Every other account runs mirror-only
(`linkAgentFolders: false`): it pulls, pushes and writes its own mirror under
`~/.notis/skills/users/<notisUserId>/` but never gathers from, links into or
unlinks from the agent folders, and skips the deliberate-deletion check and the
base-skill reconcile. Desktop links only when its open account owns the CLI
default's profile (or the default has no credential), so a Desktop account
switch never changes the agent folders. `notis skills sync --profile <name>`
naming a non-default profile is mirror-only, and so is the LaunchAgent when its
bound profile is no longer the default. `notis profile use <name>` starts a
detached `notis skills sync --profile <name>` so the new default's skills are
linked straight away (production and Beta endpoints only). A linking run clears
the other accounts' `verifiedAgentLinks` in their `.notis-sync.json`, so their
next linking run relinks instead of reading the removed links as deliberate
per-agent deletions.

Desktop signs the CLI in for each saved account, one profile per account, and
signing an account out of Desktop reverses that on this computer: Desktop
pushes the account's unsynced edits through a mirror-only run, removes the
profile it made, revokes the computer's grant unless another local profile uses
it, unlinks the account's skills and deletes its mirror. If the push fails or
sync is off, the mirror stays. Profiles made with `notis login` are left alone.

### Desktop-independent automatic sync on macOS

A successful CLI command on the current personal OAuth profile enrolls the
`ai.notis.skills-sync` user LaunchAgent when the server says `sync_enabled=true`.
An explicit `notis --profile <name> skills sync` also installs or upgrades it.
This job runs every 60 seconds, exits between runs, and survives Desktop sign-out,
Desktop exit, terminal exit, npm cache cleanup, and a Mac login. Other platforms
retain Desktop scheduling and manual CLI sync.

One explicitly bound profile/account/API owns the global agent folders. Ordinary
commands never replace an existing binding; use an explicit manual sync to switch
it. Dev-worktree and hosted credentials cannot enroll it. The worker resolves the
stored OAuth profile afresh, verifies its account and API against the binding,
refreshes its own OAuth grant, and checks the server preference before acquiring
the shared sync lock. A disabled preference causes no account-file cleanup or
mutation. Logging out of the CLI stops authenticated refresh. Signing an
account out of Desktop revokes only a profile Desktop made for it, never one
made with `notis login`. The worker runs mirror-only while its bound profile is
not the CLI default.

The installed job uses an absolute Node executable and a content-addressed,
self-contained package bundle under `~/.notis/skills/service/runtime/`. No token,
PATH-resolved executable, npm download, or worktree path is put in the job.
`~/.notis/skills/service/status.json` stores the latest result or classified error;
there is no unbounded logfile. Each network request has a 90-second deadline and
a worker has a four-minute total bound. Inspect the job with
`launchctl print gui/$(id -u)/ai.notis.skills-sync`. Re-run manual sync to repair
its registration or update its installed runtime.

The Portal exposes the automatic preference in both browser and Desktop.
Assignments are saved intent, not local-delivery acknowledgement. On a Mac that
has not yet enrolled the job, run the authenticated CLI once after enabling it.
Manual `skills sync` refreshes OAuth before its first settings request too.

Successful wire-content fingerprints are saved separately from folder hashes,
which have historically differed between server producers. An unchanged payload
and unchanged local folder do not rewrite skills. Bundled asset changes invalidate
the fingerprint; failed writes are never cached.

The CLI also owns four base skills: `notis-spaces`, `notis-query`, `notis-cli`,
and `notis-work-in-comment`. The npm package and the Desktop build both ship
them, and every CLI launch and Desktop refresh reconciles their canonical copies
under `~/.notis/skills/base/` and links all four into the supported agent roots.
The newest copy wins: each shipped folder carries `.notis-base-skill.json`, whose
`stamp` is the commit time of the newest commit that changed that skill (merges
included, so a promotion counts). A shipped copy replaces the installed one only
when it is newer, when the installed copy has no stamp, or when both are the
same version and the installed files changed since. A source checkout has no
stamps and replaces the installed copy whenever their files differ. Stamping
reads the whole git history, so a shallow clone fails the build rather than
stamping a wrong time; every build checkout fetches full history. Base skills do
not participate in account sync, feature-flag filtering, target selection, cloud
deletion, or the automatic-sync preference.

Base and account reconciliation share one atomic filesystem lock under
`~/.notis/skills/`. It serializes Desktop refreshes with manual CLI syncs,
including across processes. Owner leases are written atomically; an unchanged
stale lock is atomically moved to a retained content-addressed quarantine
instead of deleted at the shared pathname. This
prevents transient link/state writes from being misread as user deletions.

Key files:

- `packages/cli/src/runtime/base-skills.js` - base-skill installation, updates, backups, and links
- `packages/cli/src/runtime/skill-sync/index.ts` - end-to-end account-sync orchestration
- `packages/cli/src/runtime/skill-sync/cloud-client.ts` - Portal sync API client
- `packages/cli/src/runtime/skill-sync/local-scanner.ts` - top-level local skill gather, dedupe, hashing, bundle creation, scoped writes, and sync state
- `packages/cli/src/runtime/skill-sync/symlink-manager.ts` - Notis, Claude Code, Cursor, and Codex account-skill link reconciliation
- `packages/cli/scripts/build-scaffolds.js` - copies canonical base skills from `server/skills`, bundles the TypeScript sync engine, and builds the immutable coding-agent hook runtime for npm
- `electron/src/cli-skill-sync.ts` - Desktop invocation of the webpack-bundled CLI-owned sync engine; Forge also packages the four canonical base-skill folders as read-only resources

Server endpoints live in `server/routers/portal_skills/_1_code/entry.py`:

- `POST /portal_skills/sync-settings`
- `POST /portal_skills/sync-pull`
- `POST /portal_skills/sync-push`
- `PATCH /portal_skills/agent-targets`

### Local Scope

#### Native Skill cutover contract

Native standalone Skills use sync protocol 2, exact Notis identity, current access
revision and content version. The local provenance sidecar is never uploaded as
Skill content. Renaming a local folder does not create another cloud Skill.
Failed or unreadable local scans are not permission to replace existing native
files. Local/cloud conflicts preserve the local files and accepted version; only
verified current content is advertised through managed agent links.

The one exception is a legacy folder (no provenance sidecar, legacy sync state)
that the cloud now serves as a native Skill. When the folder is unchanged since
the last sync, it upgrades in place: files the cloud provides take the native
version and local-only files are kept. Until that write succeeds, the folder
keeps its agent links and its legacy sync state, so a failed upgrade retries on
the next sync instead of unlinking a Skill that was already in use.

Personal enablement and agent targets have a separate native settings revision.
They do not edit shared instructions or disable use through another Space.
For a Skill linked in a Space, each Editor keeps their own settings in
`native_skill_member_settings` (defaults until they change one); the owner of a
standalone Skill keeps using its own columns. `sync-pull` sends a Space Skill to
local agents only when the caller can still reach it through a Space link and
their own settings enable Claude Code, Cursor or Codex; losing the link removes
it from the next pull. Space Skills keep the same `native-<skill_id>` identity
and bundle verification as standalone ones, and a local edit of a Space Skill is
not pushed back (edit it with `notis skills update` or the Portal instead).
Management/sync can still inspect a personally disabled Skill; execution checks
the current enabled state and the selected agent target, even for a freshly
prepared reference. A settings change advances direct-access freshness without
changing the shared content version. Disabled files remain on disk but are not
advertised to the local Notis shell. Native link-removal updates use settings CAS
and refresh the current access pin; they never call the legacy row writer.

Older clients can still update identified legacy rows, but must upgrade before
creating an unlinked row. They cannot distinguish a new folder from a renamed
native mirror. Accounts with native direct ownership or retained transition
history require protocol 2 for all sync. Roll out the updated client before
enabling standalone transitions; this branch still keeps the public transition
entrypoint disabled pending complete consumer and Desktop acceptance.

Development sessions return an environment/account-scoped namespace. Their
mirrors and agent links stay under `~/.notis/skills/environments/<namespace>/`,
without gathering global personal folders or adopting earlier account state.
Electron's isolated-development automatic-sync disablement remains in force.
Development materialization does not establish live Desktop acceptance.

#### Confined development IPC verification (macOS)

The normal worktree Desktop keeps global Skill sync disabled. A reviewed,
one-attempt fixture can exercise its existing trusted main-frame `skills:sync`
IPC through a separately supervised **bundled-Node** filesystem worker. This is
not a shell route, automatic-sync enrollment, global preference change, or a
replacement for actual renderer/preload/IPC acceptance. Do not sandbox another
whole Electron GUI: Chromium helper sandbox initialization is a separate
constraint, and neither Chromium sandbox may be disabled to pass this proof.

Only a worktree development launch admits a fixture: an unpackaged dev launch, or
the renamed Electron copy `dev.sh` builds under `electron/.dev-dist/` (Electron
reports that copy as packaged). A release app never does, whatever its environment.

The coordinator owns `.context/desktop-skill-sync-fixture.json` (regular file,
current uid, mode `0600`) in the running worktree. Never put a bearer in it. Its
`ConfinedSyncContract` schema is defined in `electron/src/confined-skill-sync.ts`:
it binds the canonical worktree, current runtime API/primary/dev session/bridge/
worker build, compiled main and bundled executable SHA-256, issuance/expiry
(at most 15 minutes), development sync namespace/scope and **two exact native
references**. The private directory must already exist at
`/private/tmp/notis-skill-sync-<fixtureId>`, owned by the current uid, mode `0700`.
It must not contain a prior `home`, `tmp`, attempt, or result. An interrupted
attempt is evidence, never permission to delete its marker and retry.

Presence of this file holds ordinary Desktop account sync and local-shell
materialization, including queued/timer callbacks. Consumed, expired, malformed
and symlink contracts keep that hold until explicit coordinator cleanup. The
manual IPC joins previously admitted refreshes before starting the fixture
worker; do not count overlapping pre-existing refreshes as part of a clean
host-mirror proof window. Outside this fixture, existing behavior is unchanged.
Only the Skills page's **Sync Now** action marks an IPC request as `manual`.
Realtime/editor follow-ups, preference-toggle syncs and legacy unmarked callers
remain disabled during the fixture and cannot consume its attempt. Explicit
logout or account transition cancels the worker before auth teardown and
invalidates a waiting request; same-user token rotation does not start another
attempt. Current main-owned identity is checked again before accepting success.

The worker receives the session bearer only through its private stdin. Its
environment is rebuilt, not inherited; HOME/config/agent roots and the CLI's
base, lock, account, scanner, backup and link paths all use the private home.
The macOS policy denies writes outside the fixture, protects host-home data,
denies subprocess creation and restricts network to the exact loopback API
port. Each API request may take up to 90 seconds (live pulls measured 32 to 45
seconds) inside a 240-second worker deadline. Before using the bearer, the worker checks direct and symlink outside-
write denial against a disposable canary. It runs the actual CLI sync engine,
reads authenticated protocol-2 settings and pulls only the two contract-bound
native references into the fixture. Unexpected cloud pushes or assignment writes
refuse; the proof expects a fresh pull, two
downloads and six namespace-scoped Claude/Cursor/Codex links. No global
`sync_enabled` mutation is performed.

After offline tests and independent review, the finite integration procedure is:

1. Start the **same reviewed worktree's** canonical `./dev.sh --with-electron`
   stack, after any exclusive restore work. Keep dev global-sync disablement
   and hosted/local execution fences intact. Use neither installed Beta nor a
   second copied GUI, generic shell route or CDP bypass.
2. Register one fresh standalone and one fresh Space-linked native Skill under
   the exact authorized test identity. Verify current native references, binary
   files and Claude/Cursor/Codex assignments through the canonical native APIs.
   Use the current authenticated settings namespace/scope, not a guessed value.
3. Bind the fresh runtime and exact compiled main/executable hashes in the
   private contract. Quiesce previous refreshes, record protected mirror
   metadata, and keep the contract present throughout the proof. The normal
   Skills-page manual action is the only trigger; the renderer supplies no path,
   principal, fixture, command, API or grant override.
4. Record the actual renderer → preload → main → confined-worker result and
   unchanged compiled renderer/preload/main identity. Independently read back
   both native versions, exact file hashes, binary bytes, namespace, six links,
   zero failed pushes/links and unchanged protected mirrors/global preference.
   The private attempt/result receipts bind the contract hash. Process failure,
   expiry or changed contract/runtime is not completion and is never auto-retried.
   Verify the touched Skills page in EN/FR at 390px and 1440px before any PR;
   this transport-only change adds no copy or layout but does not waive that gate.
5. Join the worker, preserve receipts, reconcile any unknown state, remove only
   the exact registered native fixtures and private directory/canary artifacts,
   then remove the contract to release the background hold. Verify both native
   and local cleanup. Offline tests, standalone Node canaries and worker-only
   execution cannot substitute for step 4.

#### Account mirror scope

The CLI derives the active sync scope from `user_id` in the authenticated
`sync-settings` response. That server-returned Notis id is canonical because a
Desktop Supabase session and a purpose-scoped CLI OAuth token can use different
`sub` values for the same account. JWT `sub` remains only an older-server
fallback during rollout. The Portal endpoints accept both bearer types.

Notis-managed skill mirrors and sync metadata are stored under:

```text
~/.notis/skills/users/<notisUserId>/skills
~/.notis/skills/users/<notisUserId>/.notis-sync.json
~/.notis/skills/users/<notisUserId>/.notis-gathered-skills.json
```

Before each account scan, the CLI gathers direct child skill folders or symlinks with a `SKILL.md` from these top-level local agent roots:

```text
~/.agents/skills
~/.codex/skills
~/.cursor/skills
~/.claude/skills
```

Real top-level skill folders are moved into the active user's Notis-managed mirror. Top-level symlinks are treated as valid skills when their target has a `SKILL.md`; the mirror entry is created as a symlink, preserving the chain back to the original target.

Gathering is continuous, not a one-time first-sync migration. This lets Notis adopt newly created top-level local skills on later desktop syncs and push them to the cloud as normal local skills.

Duplicate same-name skills collapse to one canonical scoped copy with this deterministic priority:

1. Existing Notis-managed scoped mirror
2. `~/.agents/skills`
3. `~/.codex/skills`
4. `~/.cursor/skills`
5. `~/.claude/skills`

Duplicate real folders that are not chosen as canonical are moved to:

```text
~/.notis/skills/skill-dedupe-backups/<timestamp>/
```

Local folders whose names match installed cloud curated skills are backed up instead of pushed as duplicate user-owned skills.

Plugin, cache, builtin, marketplace, temp, worktree, and backup roots are intentionally out of scope for this gather step. For example, nested Codex `.system` skills and plugin cache skills remain owned by their agent or plugin manager.

### Agent Targets

Each synced skill has a boolean `agent_targets` map keyed by `notis` and the
harness IDs in `server.lib.agent_runtime.engines.HARNESS_IDS`. Missing targets
default to `true`. For personal legacy Skills where the inventory RPC omits
the map, the inventory loads saved assignments in batches scoped to the owner.

The Portal shows Notis and the active harness of each connected, enabled
provider. The list, reader and full editor show **Auto** when every visible
target is selected. Partial assignments show only connected targets. These
labels describe saved assignments. A computer may still be syncing.

The reader stages changes until Save. The full editor saves each toggle.
**Assign agents** in the selection bar updates only the checkboxes the user
changed. The Agents filter matches any selected visible target alongside the
search, source and Space filters. Disconnecting an account preserves its
assignment.

`LOCAL_NOTIS_LIST_SKILLS` includes normalized `agent_targets` for installed
skills. `LOCAL_NOTIS_UPDATE_SKILL` accepts a non-empty partial map of boolean
targets. It shares ownership-scoped, revision-checked merge logic with
`PATCH /portal_skills/agent-targets`. Unspecified keys and global `status`
remain unchanged. Reactivation requires an explicit `status: "active"`, which
the native tool can include with an assignment update. Assignment-only edits
leave skill content and its version unchanged.

The endpoint also accepts `expected_updated_at` for sync-originated writes.
It compares the exact observed revision during the database update and returns
409 on conflict. Explicit edits retry a bounded merge against the latest row;
conditional sync edits never overwrite newer user choices. Successful edits
advance `updated_at`, including explicit reactivation of an already-true target.
Sync-push content/metadata changes and global status changes also advance it;
no-op pushes preserve it.
`sync-settings.agent_targets_conditional_updates` advertises this capability;
new clients repair links rather than infer deletions against older servers.

Notis uses its account-scoped mirror directly; external-agent links live in:

```text
~/.codex/skills
~/.claude/skills
~/.cursor/skills
```

`~/.agents/skills` contains the CLI-owned base skills; legacy account links there
are cleaned up rather than recreated.

Only Notis-managed account-skill links are rewritten or removed. CLI-owned base links are preserved. If a non-symlink entry blocks an account skill, the CLI leaves it in place and skips that link.

A link carries the skill's folder name, except for a native skill: its mirror
folder stays `native-<skill_id>` (the identity file and push/pull checks depend
on it), but its link in these three folders carries the `name` of its on-disk
SKILL.md (then the pulled SKILL.md, then `display_name`), because Claude Code
lists a skill by folder name and Cursor requires the folder to match `name`
(Codex reads only `name`). The link keeps `native-<skill_id>` when that name is
not a valid skill name (lowercase words joined by hyphens, at most 64
characters), when another skill desired in the same agent folder uses it (a
skill linked under its folder name, or a second native skill with the same
name, in which case both keep their id), or when an entry the sync does not manage holds it. A native
skill's old link (`native-<skill_id>` or a previous readable name) is removed
only after its new link exists, so a pass that stops half-way leaves the skill
linked. A relink pass (`removeUndesired: false`) plans names only among the
relinked skills; the next full pass settles a name it could not see collide. `removeAllSymlinksForSkill` removes every link
to the skill's exact folder, whatever its name, and leaves a link of the same
name that points at another existing skill folder of the mirror (a native
skill's readable link). A native skill never takes the name of a base skill
(`notis-spaces`, `notis-query`, `notis-cli`, `notis-work-in-comment`).

The Cloud Computer names links by the same rule, through a Python copy of
`readableNativeLinkName` and `planAgentLinkNames` in
`server/lib/sandbox_skill_links.py` (the link pass the backend runs there; its
docstring says why it cannot run the CLI's code). It reads only the on-disk
SKILL.md `name`: there is no pulled copy or `display_name` on the machine.
The Cloud Computer keeps no per-agent deletion evidence, so a move is never read
as a removal there. Both copies are tested against
`packages/cli/test/fixtures/native-skill-link-names.json`: change the rule in
both and add its case to that file.

Per-agent deletion detection runs **before gathering** can move local folders.
It only treats a missing external link as deactivation when the previous scoped
state has matching cloud identity, matching `cloudUpdatedAt`, an active target,
and `verifiedAgentLinks[agent]` evidence. This evidence is recorded only for a
readable managed link, separately from requested `agentTargets`: `true` for a
link under the folder name, or the link name for a native skill linked under its
readable name. Detection looks for the link under that recorded name, so `true`
evidence an older client wrote for a `native-<skill_id>` link finds that link
while the sync moves it, and is never read as a deletion. A missing recorded
link is a deletion only when no other link in that agent folder points at the
skill's folder, so an older client moving the link back is not one. An agent
folder that cannot be read is never a deletion. Older clients act only
on `true`, so they never read a renamed link as missing. Old state
without evidence is repaired first; global disable/re-enable, failed downloads,
blockers, renamed/recreated skills, and newer cloud edits are not user deletions.
Missing whole agent directories are repaired rather than mass-deactivated.
Fresh cloud reads and conditional writes preserve concurrent edits before local
reconciliation. Download and link failures are returned in `failedLinks`, shown
alongside `failedPushes` in the Portal, and reported in CLI output.
Bundle normalization replaces the entire top-level YAML name/description value,
including multiline continuations, while preserving nested metadata and the
instruction body. Orphaned continuation lines beneath a quoted description are
invalid YAML and can make a readable file invisible to an agent's skill parser.

### CLI Account-Sync Flow

`runSkillSync(serverUrl, jwt, dependencies, options)` performs this sequence:

1. Fetch sync settings from `POST /portal_skills/sync-settings`.
2. Use its server-verified `user_id` as the canonical local scope, falling back to JWT `sub` only for an older server that does not return it.
3. Remove Notis-managed agent links that point into another account's mirror, and clear the other accounts' verified agent links (linking runs only). For an Electron repeating invocation with `sync_enabled` false, stop here without changing either account mirror or current-account links.
4. Pull Portal skills from `POST /portal_skills/sync-pull` and exclude the four CLI-owned base names.
5. Detect deliberate per-agent deletions from matching verified-link evidence before any gather; refresh and conditionally save those removals. When the verified id differs from JWT `sub`, gather the former auth-sub mirror into the canonical mirror and reuse matching prior sync state, backing up conflicts.
6. Gather top-level local skills into the scoped mirror and dedupe conflicts, while treating the base root as externally managed.
7. Scan scoped local skills, excluding base skills, and compute folder hashes.
8. Push changed local non-curated skills through `POST /portal_skills/sync-push`.
9. Pull again after a push so local state matches the server.
10. Delete account skills that were previously synced but no longer exist in the cloud response. Base skills are never deletion candidates.
11. Download or write account skills whose server hash differs from unchanged local state.
12. Reconcile account-skill links from `agent_targets` without removing base links. A mirror-only run skips the deletion check in step 5, the agent-folder gather in step 6 and this step.
13. Persist account-only `.notis-sync.json` state.

Curated skills can be pulled and linked locally when they are installed for the user, but local changes to curated skill folders are not pushed back to the server. The push planner skips local folders whose names match cloud curated skills and only updates non-curated user skills.

### Pull Semantics

Local-shell pull-only refresh shares the account mirror but does not acknowledge
uploads: it advances content checkpoints only for successful cloud writes and
retains cloud-missing entries until two-way sync reconciles deletions. Pending
local edits therefore remain upload candidates, even across disabled-sync periods.

`sync-pull` returns the user's `skills` rows except:

- rows with `status: "deleted"`
- curated installs whose `curated_skill_id` is no longer visible after feature-flag filtering

The baseline Skills entitlement is still resolved before any user skill rows are
returned. No current tier is denied, but the fail-closed resolver remains
load-bearing for access-system failures.

- A forced definitive denial returns HTTP `403`; it is not a successful empty
  pull and does not authorize the CLI to remove mirrors or links. The CLI
  also rejects the legacy successful-empty denial envelope without changing
  local state.
- An unavailable entitlement check returns retryable HTTP `503`
  `entitlement_check_unavailable`. The CLI makes no local changes and retries
  later. Neither denial nor outage is interpreted as a successful sync.

For curated installs, the backend resolves live content from `curated_skills` at request time. That keeps installed curated skills pointed at the shared template and channel-specific content.

For bundle-backed skills, the backend hydrates bundle files from storage when possible and sends them as `bundle_files`. If bundle hydration fails, the response marks `bundle_hydration_failed` and the CLI keeps the local folder rather than overwrite it with `SKILL.md` alone.

A pulled Skill is written only from what the pull carries (`bundle_files`, else `skill_md`), and the pull always sends `skill_source_url` empty: that column is provenance, never a download (SKL-058, SKL-059).

The sync-pull branch runs its synchronous entitlement/database reads, bundle
downloads, ZIP processing, and timestamp writes in a worker thread. None of
that work may run on the API event loop: slow storage otherwise stalls unrelated
Manager, integrations, and app-view responses. The request still awaits the
complete pull and preserves the same filtering, failure, and temporary-file
cleanup behavior.

### Push Semantics

`sync-push` accepts local non-curated skills and stores them as user-owned `skills` rows with `source: "local"`.

For each local skill, the backend:

1. Normalizes the bundle or builds one from `SKILL.md`.
2. Creates or versions the OpenAI skill.
3. Uploads the skill bundle to storage.
4. Writes `skill_md`, `skill_folder_hash`, `skill_bundle_storage_path`, and metadata to `skills`.
5. Sets the OpenAI default version after updating an existing skill.

Existing local skills with unchanged folder hashes are not re-versioned. The backend may still backfill missing bundle storage or refresh metadata.

### Safe Local Writes

The CLI writes cloud skills atomically:

- the Skill's files are written into a temporary directory first
- existing skill directories are moved aside as backups during replacement
- backups are restored if promotion fails
- bundle file paths are validated to prevent writes outside the skill directory

Skill names are sanitized before being used as local path segments.

## Debug Checklist

When a skill does not appear locally:

1. For automatic Desktop refresh, confirm `sync_enabled` through `POST /portal_skills/sync-settings`. For a manual CLI run, this setting is intentionally ignored.
2. Confirm the user has a visible active `skills` row.
3. Confirm `agent_targets` includes the expected local agent.
4. Confirm `sync-settings.user_id` names the expected Notis account; compare bearer `sub` only when diagnosing the older-server fallback.
5. Check the scoped mirror under `~/.notis/skills/users/<notisUserId>/skills`.
6. Check `.notis-sync.json` and `.notis-gathered-skills.json` in the same user scope.
7. Check whether a non-symlink entry blocks the desired path in `~/.codex/skills`, `~/.claude/skills`, or `~/.cursor/skills`.
8. Check `~/.notis/skills/skill-dedupe-backups/` if a same-name local folder was not selected as canonical.

For one of the four base skills, skip the cloud-row and target checks: verify
the current CLI package contains `dist/base-skills/<name>/SKILL.md`, then inspect
`~/.notis/skills/base/<name>` and the agent-root link.

When curated content looks stale:

1. Confirm the relevant channel fields in `curated_skills`.
2. Confirm `resolve_curated_skill_channel` chooses the expected channel for the environment and user.
3. For production, confirm the OpenAI default version was updated.
4. Re-run the focused sync tests before changing channel-resolution behavior.

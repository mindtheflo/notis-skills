# Notis Spaces Platform

This is the canonical reference for the Notis Spaces platform: what a Space is, how
Spaces are shared, published as Sites and installed from the Store, how their views,
source, Skills, actions and data work, and the architectural rules that matter when
building, debugging or documenting them. It also keeps the repository development notes
Space work relies on; [Development workflow](development-workflow.md) owns repository
setup, environment files and the dev stack.

Use this together with [server/skills/notis-spaces/SKILL.md](../server/skills/notis-spaces/SKILL.md):
- this document explains the platform model and contracts
- the skill explains the execution workflow with the CLI

Spaces replaced Notis Apps. A Space converted from an App keeps the App's id, and an old
App link (`/apps/<id>[/<page>]`) opens that Space
([SPC-001](../.agents/skills/tools/notis-specs/specs/spc.md)). There is no App runtime,
App Store, `notis apps` command group or `notis:apps` permission any more; a sign-in that
still asks for `notis:apps` gets it dropped
([SPC-002](../.agents/skills/tools/notis-specs/specs/spc.md)).

### Space intelligence release order

Ship after the Spaces any-tool-pipe dependency. Keep beta verification distinct
from local seeded-branch evidence. The on-demand acceptance cases live under
`scripts/testing/notis-tests/tests/spaces/space-intelligence-*.md`.

Release the matching backend, Portal, CLI and SDK before publishing account-owned
Tasks/Journal sources that use `period`, conditional filters (`when`) or `questions`. Their source belongs to
the owning Space, not this repository. Standard declarations alone do not prove
that an installed view's controls and reads implement those settings.

History restores immutable view source as another publication, under current
Editor authority and revision checks. Native records, linked Skills, sharing
and credentials remain current. An agent must retain its before-version to
undo its own last change; it must not guess from another Editor's latest entry.
History lists published versions only: a candidate `notis spaces preview` sealed
and nobody promoted (still `ready`, or abandoned) is not a version, even after
newer publications; promoting it publishes that revision and lists it. A listed
version is `restorable` only when a published release holds its saved source.

Store Update hands the exact install to an agent. A sent request is only
**started**, not an applied update or restored customization. Preserve local
source and customization intent before adopting upstream; verify the resulting
installed source, not just the Store update receipt. Store publication stays
separately authorized.

### Tool boundaries

| Action | CLI | Portal |
|---|---|---|
| Pull a Space's source, build, verify and publish a new revision | Yes (`notis spaces pull`, `build`, `verify`, `deploy`) | No |
| Seal a preview, then publish or close it | Yes (`notis spaces preview`, `promote`, `abandon`) | No |
| Publish a Space to the Store, install, update or unpublish a listing | Yes (`notis spaces store ...`) | Publish to Store from a Space's sidebar menu; install from the Store page |
| Share a Space, manage its Editors, publish it as a Site, move it to the bin | Through the Space tools (`notis tools exec`) | Yes |

Agents have no App tools: in-app agents, the CLI and MCP clients work through the Space
tools (`LOCAL_NOTIS_LIST_SPACES`, `LOCAL_NOTIS_GET_SPACE`, `LOCAL_NOTIS_SPACE_SHARING` for
the Share menu, `LOCAL_NOTIS_MANAGE_SPACE` with
its `create`, `rename`, `move`, `trash`, `restore`, `list_bin`, `duplicate`, `list_store`
and `install` operations, `LOCAL_NOTIS_READ_SPACE_SOURCE`,
`LOCAL_NOTIS_WRITE_SPACE_SOURCE`, `LOCAL_NOTIS_BUILD_SPACE_SNAPSHOT` and
`LOCAL_NOTIS_VERIFY_SPACE_SNAPSHOT`).

---

## Table of Contents

1. [What A Space Is](#what-a-space-is)
2. [Core Platform Model](#core-platform-model)
3. [Architecture](#architecture)
4. [Repository Development Workflow](#repository-development-workflow)
5. [Creating and sharing Spaces](#creating-and-sharing-spaces)
6. [The Space Store](#the-space-store)
7. [Main Components](#main-components)
8. [Runtime Bridge](#runtime-bridge)
9. [Data Model](#data-model)
10. [Rendering Model](#rendering-model)
11. [SDK Reference](#sdk-reference)
12. [CLI Command Reference](#cli-command-reference)
13. [Space delivery](#space-delivery)
14. [Design Guidelines](#design-guidelines)
15. [Non-Negotiable Invariants](#non-negotiable-invariants)
16. [Testing](#testing)
17. [Where To Look In The Repo](#where-to-look-in-the-repo)
18. [Agent Guidance](#agent-guidance)
19. [Instant-view lifecycle and cache ownership](#instant-view-lifecycle-and-cache-ownership)
20. [Independently authored reports and passive feedback](#independently-authored-reports-and-passive-feedback)
21. [Embedded SDK build ownership](#embedded-sdk-build-ownership)

---
## What A Space Is

A **Space** is a place with Editors, pages (views), sub-Spaces and the resources it links
(see the [product glossary](product-glossary.md#spaces)). Sharing a Space shares its whole
subtree.

- A **view** is a Space with an interactive presentation. Its source is a Vite + React
  project using `@notis/sdk`: a workspace index declared with `defineSpaces` and one
  `defineSpace` definition per Space (`@notis/sdk/config`), built into a frozen source and
  artifact snapshot by `notis spaces build`.
- Databases, Skills and automations are **linked** to Spaces by reference, never copied.
  Every database is linked to at least one Space and has one main view (see
  [View links, main views and agent discovery](#view-links-main-views-and-agent-discovery)).
  A Skill is linked under an alias (see
  [Source, links, Skill folders and the lock file](#source-links-skill-folders-and-the-lock-file-r5-decision-10));
  every former App Skill became a native Skill with the same id, linked to its converted
  Spaces.
- A Space's source changes reach people only as a published revision (see
  [Space delivery](#space-delivery)).

---

## Core Platform Model

### Subscription entitlement

Building Spaces is available on every tier. Entitlements resolve from the tier map in
`server/lib/plan_entitlements.py`, not from `prices.*` booleans (see
`server/lib/subscription_utils.py`). The builder entitlement keeps its historical key,
`apps_builder`, granted on every tier including FREE; `apps_external_development` is
collapsed into it and is no longer read.

What is still tiered is the compute and the resources a Space carries. Letting **Notis**
write and deploy the code for you needs the Cloud Computer (PRO and above). Automations
still need PRO+.

Reviewed native Space and database tools carry no feature flag and no plan entitlement.
Once their surface allows them, they execute without a second gate. Skills, automations,
and Cloud Computer work invoked during a Space workflow still enforce their own central
entitlements.

Spaces, native databases, reports, their Manager mentions, database automations, the
Store, Sites and sharing reach every account: no feature flag gates them. A curated skill
row or a local `FEATURE_FLAG_FORCE_ON` that still names the retired `spaces` or `store`
keys is ignored. An active team relationship scopes Team Store listings.

| Action / Notis tool | Minimum plan | Denied response |
| --- | --- | --- |
| Browse the Store and inspect listings | Signed-in user | No billing gate |
| Reviewed native Space/database tools | No plan entitlement | Hidden unless the surface allows them |
| CLI Space source, build and publish commands | FREE | No billing gate |
| Six native skill-management tools | FREE | Skills are an all-tier entitlement |
| Nine native automation-management tools | PRO+ (an Editor reading a linked automation: none) | Canonical `automations` entitlement response |
| Cloud Computer shell/files | PRO | Canonical `cloud_computer` entitlement response |
| Notis-builds-it-for-you (sandbox authoring chat) | PRO | Canonical `cloud_computer` entitlement response |

Trials mirror the selected plan. After a downgrade, Spaces and their data stay available
and the CLI keeps working; only the resources that carry their own entitlement
(automations, cloud sandbox) lock. Never delete Space data as a subscription side effect.

Sharing a Space (inviting, opening it to the team or to sub-Spaces, handing it over) is
subject only to the Space permission checks, and so are own domains for Sites
([Sites hosting](sites-hosting.md#rollout)).

---

## Architecture

```text
Space source (local workspace or Cloud Computer)
  -> defineSpaces index + defineSpace definitions + views + @notis/sdk
  -> notis spaces pull / build / verify / deploy (or preview, then promote)
  -> frozen source and artifact snapshot (one app.js ES module + app.css)

Platform
  -> /portal_spaces/source-publish (or source-stage, then source-promote)
  -> immutable Space source revision
  -> /portal_spaces/open and /portal_spaces/presentation (runtime descriptor, signed bundle URLs)
  -> Portal dynamically imports the bundle
  -> Renders as React component with the NotisRuntime from portal/src/lib/spaceRuntimeBridge.ts
  -> /portal_spaces/action, /portal_spaces/viewer-read and record reads for data
```

The two halves of the bundle travel by different transports, which matters in the
desktop app: `app.js` is fetched and executed from a blob URL, while `app.css` is a
`<link rel="stylesheet">` injected into the view's shadow root. Nothing from the Portal's
own stylesheet crosses that shadow boundary, so if the link fails the view renders as raw
unstyled HTML and keeps working; see `electron/src/contentSecurityPolicy.ts`.

Space source is built with the Notis CLI, locally in a workspace or inside a Vercel
Sandbox. The contract is the same wherever the CLI runs: the agent edits files in the
workspace, then builds, verifies and publishes through `notis spaces` commands.

---

## Repository Development Workflow

This section covers local repo setup, environment files, dev-stack discovery, and branch/release policy.

### Canonical setup

1. Run `./setup.sh`.
   This links the available `server/.env`, `portal/.env`, and `website/.env` files independently from the main checkout or another local worktree. Missing env files produce warnings without blocking setup, which is expected in Cloud Agent VMs. It then creates the Python virtual environment, installs server pip dependencies, and runs `npm install` in `portal`, `server/node-server`, `electron`, `website`, and `packages/cli`.
2. Create `.env` files.
3. Run `./dev.sh`.
   This starts the Python backend (dev crons are opt-in with `--with-crons`). Add `--with-portal` for browser app testing or `--with-electron` for desktop integration; see [stack tiers](development-workflow.md#stack-tiers).

The full live terminal stream is written to `.context/terminal.txt`. The file is cleared on every `dev.sh` launch and deleted by `./archive.sh`.

`dev.sh` stops itself after 30 minutes without activity. App development that parks the stack without traffic should run `./dev.sh --no-idle-timeout` or keep a `touch .context/dev-activity` keepalive; see the Idle Shutdown section in `docs/development-workflow.md`.

### Environment files

`.env` files are not committed. In Cloud Agent VMs, generate them from injected environment variables.

Conductor stages uploaded environment files outside every checkout and applies
them under a kernel-released advisory lock. Its repository/workspace scripts
resolve the Conductor Space first and address its databases by exact id;
a same-slug database owned by another Space is never a fallback write target.

Required secrets:

- `SUPABASE_SUBDOMAIN`
- `SUPABASE_SERVICE_KEY`
- `SUPABASE_ANON_KEY`
- `OPENAI_API_KEY`
- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `STRIPE_SECRET_KEY`
- `NOTIS_STRIPE_TEST_API_KEY`

Stripe key convention:

- `ENV=dev` uses `NOTIS_STRIPE_TEST_API_KEY`, falling back to `STRIPE_SECRET_KEY` if unset.
- `ENV=beta`, `ENV=prod`, or unset uses `STRIPE_SECRET_KEY`.
- `server/lib/user_creation.py:_get_stripe_api_key()` is the canonical implementation.

`server/.env` must include:

- `ENV=dev`
- `PORT=3001`
- `DOMAIN_WEB_SERVER` pointing to the server origin on port 3001
- `DOMAIN_PORTAL` pointing to the portal origin on port 3000

The backend reaches Cloud Computers through the in-process [boat bridge](operations/boat-sandbox-migration.md#shape). It ignores `VERCEL_SANDBOX_BRIDGE_URL`.

`portal/.env` must include:

- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `NEXT_PUBLIC_SERVER_URL`
- `NEXT_PUBLIC_APP_URL`
- `STRIPE_SECRET_KEY`
- `SUPABASE_SERVICE_KEY`

If running `server/node-server` manually, its `.env` needs `ENV=dev`, `NODE_PORT=8080`, and standard Supabase envs inherited from `server/.env`.

### Dev stack

For off-machine mobile testing, see [Mobile testing with ngrok](development-workflow.md#mobile-testing-with-ngrok).

See [Development Workflow: Stack Tiers](development-workflow.md#stack-tiers) for service selection, dependencies and resource usage. Use `--with-portal` for app browser tests and `--with-electron` for desktop tests. Cloud Computer operations use the Python stack.

### Dynamic ports and auth links

Ports are dynamic inside Conductor. `dev.sh` prints active URLs at startup and writes them to `.context/terminal.txt`.

Expected startup lines include:

```text
Portal:  http://localhost:<portal_port>
Backend: http://localhost:<backend_port>
Node server: http://localhost:<node_server_port>
Electron webpack: http://localhost:<electron_webpack_port>
Electron logger:  http://localhost:<electron_logger_port>
Portal entry link:
parisetflorian+dev@gmail.com:
http://localhost:<portal_port>/auth/confirm?redirect=%2Fmanage&token_hash=<DEV_MAGIC_LINK_TOKEN_HASH>&type=email
<optional secondary email when DEV_PERSONAL_USER_ID and DEV_PERSONAL_USER_EMAIL are set>:
http://localhost:<portal_port>/auth/confirm?redirect=%2Fmanage&token_hash=<SECONDARY_MAGIC_LINK_TOKEN_HASH>&type=email
```

Use `.context/terminal.txt` as the canonical source for:

- current portal URL
- current backend URL
- current node-server URL
- current sandbox bridge URL
- live server tail while debugging startup failures, backend exceptions, frontend build issues, or runtime errors

Auth-link files:

- `.context/portal-entry-link.txt` - latest scanner-safe Portal token-hash link for `parisetflorian+dev@gmail.com`.
- `.context/electron-dev-login-url.txt` - latest pre-consumed `/auth/confirm` session URL for Electron. Its auth redirect always targets the worktree's local Portal origin, even when the browser entry link uses ngrok or a public Conductor route. By default this uses `parisetflorian+dev@gmail.com`; `./dev.sh --with-electron --electron-user-id <id> --electron-user-email <email>` can select another Electron login user.
- `.context/dev-portal-auth.json` - structured dev-user payload with both URLs and metadata.

When `DEV_PERSONAL_USER_ID` and `DEV_PERSONAL_USER_EMAIL` are set, `dev.sh` also prints a second browser magic link in the terminal log.

The auth-link helper does not start the app. Start the local UI stack with `./dev.sh --with-portal` first.

Useful commands:

```bash
grep -m1 '^Portal:' .context/terminal.txt
grep -m1 '^Backend:' .context/terminal.txt
grep -m1 '^Node server:' .context/terminal.txt
grep -m1 '^Electron webpack:' .context/terminal.txt
grep -m1 '^Electron logger:' .context/terminal.txt
grep -m1 '^Sandbox bridge:' .context/terminal.txt
cat .context/portal-entry-link.txt
cat .context/electron-dev-login-url.txt
cat .context/dev-portal-auth.json
./dev.sh --refresh-portal-entry-link
./dev.sh --with-electron --electron-user-id <id> --electron-user-email <email>
./dev.sh --restart-running-dev-session
tail -n 200 .context/terminal.txt
```

`./dev.sh --refresh-portal-entry-link` only refreshes the one-time link. It does not boot the app.

`DEV_PERSONAL_USER_ID=<id> DEV_PERSONAL_USER_EMAIL=<email> ./dev.sh --refresh-portal-entry-link` prints an optional second browser magic link without hardcoding a personal account in the repo.

`./dev.sh --with-electron --electron-user-id <id> --electron-user-email <email>` starts the Electron app logged in as that user.

`./dev.sh --restart-running-dev-session` stops the tracked workspace dev session and restarts the stack in place with the same startup flags. The command becomes the new long-lived dev session.

Port derivation fallback:

- If `CONDUCTOR_PORT` is set: portal = `CONDUCTOR_PORT`, backend = `CONDUCTOR_PORT + 1`.
- Otherwise: portal = 3000, backend = 3001.
- Node server defaults to `PORTAL_PORT + 4`.

Use `CONDUCTOR_PORT` only as a fallback when `.context/terminal.txt` is unavailable.

### Branch and release policy

Stable hotfixes:

```text
stable -> hotfix/... -> stable
```

Backports:

```text
stable hotfix commit(s) -> cherry-pick onto nightly
```

Normal releases:

```text
nightly -> stable PR
```

Rules:

- Branch urgent production fixes from `stable`, never from `nightly`.
- Merge and deploy the hotfix to `stable` first.
- Backport the merged stable hotfix commit or commits into `nightly`, usually with `git cherry-pick`.
- If `nightly` has refactored the touched area, prefer a small manual re-apply on a `nightly` branch instead of forcing a messy cherry-pick.
- Keep normal release promotion as a reviewed `nightly -> stable` pull request.
- Do not use `nightly` as the source branch for production hotfixes.

---

## Creating and sharing Spaces

A Space's source changes reach people only through a published revision; see
[Space delivery](#space-delivery). The engineering `dev.sh` stack, CLI worktree profiles
and coding-agent bridges stay independent of Space delivery.

### Editor and owner rollout evidence

Existing grant/account creation timestamps are not reliable proof of when an
effective Editor joined a Space. The isolated ownership rollout records the
existing cohort as history-unknown, then observes future committed membership
transitions. A sole baseline survivor predates later admissions; multiple
unknown survivors require explicit historical reconciliation before automatic
owner succession. Do not invent an order from account dates or UUIDs.

Membership chronology is evidence, never another permission source. Current
access still comes from the member graph. Owner succession uses it through
`choose_notis_space_owner_successor`; native preservation must succeed before
irreversible account cleanup (below).

### Sharing, Sites, departures, the bin and account deletion

Everyone with access to a Space is an Editor. Invitations are bound to the
recipient's email and accepted by that account; Team access makes every current
Team member an Editor while they stay in the Team. The owner is the creator,
cannot be removed, and changes only through `owner-transfer` to a current Editor
or through succession at account deletion. Sites are anonymous links to one
Space or page: their actor key is `site:<link_id>`, they reach only declared
actions under a saved grant whose issuer pays, never an agent, Skill or
automation, and turning a Site off revokes it at once.

- **Include sub-Spaces** (`spaces.share_include_children`, `space_sites.include_children`, both
  default true; `server/lib/space_sub_spaces.py`): an Editor turns sharing's switch off per Space with
  `space-share-children` (`set_notis_space_share_children`). Shares and Team shares on that Space then
  stop below it, while `resolve_notis_space_access` keeps walking up, so access granted on a higher
  Space still counts and a direct share always does. A whole-Space Site with `include_children` off
  reaches its own Space and the child Spaces its records own (`notis_site_space_reach`); page and
  record Sites ignore the setting. Both are evaluated live, so children created later follow them.
  A sub-Space an enabled Site above already reaches has no Site of its own to offer:
  `publishing_site` walks up parent Spaces and, for a record-owned Space, the collection Spaces
  showing its record's database, to the top like `notis_site_space_reach`, and `GET /portal_spaces/sites`
  returns it as `published_with` (address, whether the caller can manage it, and the Space's id and name
  only for someone who can open that Space).
- **Hide from this site** (`spaces.site_hidden`, default false; `space-site-hidden`,
  `set_notis_space_site_hidden`, Editors of that Space): Notion's restricted sub-page. A hidden Space and
  every Space below it leave every Site of a Space above it: `resolve_notis_space_access` refuses them to
  that Site's credential and `notis_site_space_reach` leaves them out of its nav, sitemap and counts. The
  Sites of the hidden Space itself still publish it, and sharing is unchanged. `published_with.hidden` names
  the Site a Restore puts it back on (`notis_site_space_reach`'s `p_unhide uuid[]` reads every hidden Space on
  the way up as shown, in one pass), and `hidden_space_id` / `hidden_space_name` the nearest hidden Space on the
  way up that keeps that Site off it (it, or one between it and that Site) whose Restore that is, so with several each Restore names the
  next; a Space the caller can't open stays unnamed and has no Restore there, and while hidden someone who can't open
  the Site's Space gets no `address` either.
- **Departures** (`member-remove`, `leave`; `server/lib/space_departures.py`):
  "Keep a copy" defaults on and gives the departing person copies of the pages,
  databases and Skills they lose, with copied automations paused. A resource of
  theirs the Space uses stays usable: the Space switches to a copy
  (`notis_space_switch_to_copy`).
  Resources the departing person still reaches through another Space remain links in their copy, with the
  original identities and main selection. A copied view that no longer holds a database's effective main
  projects its old `create` declaration to an existing portable resource key; it never claims a new main
  or reapplies starter rows. The original source archive remains byte-for-byte intact.
  Packages carry each database's **effective** main view separately from immutable source flags. A copy remaps
  that selection to its own Spaces and bindings; if the original default is outside the selected subtree, export
  chooses an included reachable record view (name then ID). With none, a Keep a copy follows the bin rule
  (`notis_space_bin_keep_mains`): the copied database gets an auto-promoted pending main (`pending: true` in
  `main_views`) in the copy's Space that keeps it (the one holding its main, else its origin, else name then ID),
  under its current main's param (else `main`); no copied view claims it, and the copy's next publish declaring a
  main adopts it. This is how a member keeps another Editor's database that the lost Spaces link but never show.
  Any other export (a Store listing) still fails before creating anything, so its publisher adds a view first.
  The departure dialog names every refusal in EN and FR (`portal/src/lib/spaceDepartures.ts`). Fixed record-context
  bindings exist before copied mains are claimed. Rebound external views receive new immutable binding snapshots;
  incompatible grants are removed, never reused against another database. Store updates track main selection as
  a separate three-way conflict and preserve an installer's default (including an outside view) until resolved.
  Structural copy transactions capture an operation-scoped source job with immutable origin object hashes and
  target revision/ownership. The backend copies original source archives and compiled assets byte-for-byte,
  rebuilds only the target artifact manifest, verifies each target object by readback, and atomically publishes a
  new target revision plus its own source-release journal. Source/owner/binding/schema/main/grant changes fail the
  final CAS; a newer authored revision wins. Missing legacy source remains explicitly pending, never an alias to
  another Space's private source. Retry the same copy request to reconcile an interrupted upload, not a new install.
  A failed source follow-up reports `copy_saved`, `departure_saved`, the saved departure/copy IDs and the original
  request key; it is not a completed copy. Portal retains these top-level error details, locks the committed copy
  choice and retries that same receipt without refreshing away the removed member.
  Account erasure waits for surviving copied-source jobs (including its earlier interrupted copies) to finish.
  This step never restores publisher grants or borrows a recipient's provider identity; provider/custom actions
  still need that person's authorization. First-party native record UI and executable shown lists use the current
  Editor's own native binding authority.

  Pull keeps the archived source bytes and lineage intact, then applies an authoring projection of the current
  effective `params.main` values and copied resource keys to the selected definition using the CLI's static AST
  editor. Imported helpers/sibling views and unrelated files remain untouched. Database structure refresh and
  authoring projection are planned together before any file is written; ambiguous/dynamic definitions fail
  closed. The source read rechecks current main selection after archive I/O, not only when the copy was created.
  A structural SQL receipt alone is not copied-page render proof; the target journal and actual Portal render are
  separate required acceptance evidence.
- **Bin** (`trash`, `restore`, `bin`, `bin-remove`; `server/lib/space_lifecycle.py`):
  a Space moves to the bin with its whole subtree for 30 days and keeps its links
  so a restore is exact; automations created only inside it pause. A record's
  child Space belongs to the record, not to one presentation (A13): binning a
  Space that presents the record's database takes the child only when no live
  Space outside that bin entry presents the same database. Otherwise the child
  stays under its record, reachable through the other presentation, and restoring
  or deleting that entry leaves it alone (`notis_space_bin_tree`). Removal, by
  `clean_database` account maintenance or "Delete now", deletes the Spaces and
  their pages. A database with no other Space link follows the Space into the
  bin, returns on restore, and is deleted when that bin entry is purged. Other
  linked Spaces retain their database. Skills and automations retain the separate
  standalone-preservation policy for the person who binned them.
  Storage objects are removed with receipts.
  Native-source cleanup freezes a versioned exact-object plan before source journals
  are deleted, including unpublished releases. Fully verified objects owned by those
  native releases are eligible in `space-source`/`space-code`; historical App-backed
  archives remain lineage, never deletion authority inferred from a path. Verified
  native releases retained by another copy get a private ownership claim before
  their source rows disappear. Exact historical consumers link that claim to their
  later bin entry. Cleanup rechecks every Space, pending copy and Store reference,
  retires the native namespace, then verifies bytes and absence against that same
  claim. Old unclassified receipts cannot be retroactively converted into claims.
  Surviving
  revisions, Store snapshots and pending copied-source jobs retain their originals.
  Unverified/in-flight declarations stay explicitly blocked with their frozen object
  and verification journals. Purge retires their exact server-owned release namespace
  against late uploads/references, but this fence grants no guessed deletion authority.
  Same-name byte/version/metadata replacements are fenced; access-time-only updates
  remain harmless. Cleanup verifies bytes before deletion, physical absence afterward
  and the exact database receipt. Old path-only receipts require ownership audit;
  they prove neither deletion nor permission to purge a persistent archive.

- **Account deletion** (`server/routers/portal_user_delete`): the handler calls
  `prepare_notis_space_account_deletion` (owned Spaces go to the successor or to
  the bin, the account's resources used by Spaces are transferred or copied,
  departures and revocations run, grants the account issued are disabled with
  `issuer_account_deleted`) and requires `read_notis_space_account_preservation`
  to report the data preserved before the Team preflight; any failure returns
  409 `space_account_preservation_required` before anything irreversible.
  `purge_notis_account_spaces` runs before the account rows are removed.
  Once the public account is absent, `scan_notis_account_storage_cleanup`
  binds the ready recovery job to its linked Auth identity. Surviving resource
  references retain their files under service ownership; the backend removes
  remaining owned files through the Storage API, rechecks the inventory, and
  only then deletes the login. The same cleanup runs during recovery. Never
  delete Storage metadata directly: that leaves the underlying bytes behind.
  The scan cannot finish in one API statement for a large account, so each
  service-only call stops after about 3 seconds of reading surviving rows and
  returns a cursor the backend passes back; it releases files for removal only
  after the whole scan, and rescans for files added after the scan began.

- **Space Store** (`server/lib/space_store.py`, `store-*` operations,
  `notis spaces store ...`): any current Editor publishes a Space with its
  sub-Spaces and the databases, Skills and automations they list as the next
  version of a listing (a child Space can have its own listing). Team listings
  publish at once for that team; public ones wait for a reviewer (never the
  publisher) and store the package and its diff only, with no external registry
  call. An install is an independent copy through the package engine (structure
  plus explicit starter rows, installer-owned, never the publisher's grants; the
  installer's own grants: `server/lib/space_copy_grants.py`, SPC-826).
  An update is three-way
  per package key: what the publisher left unchanged keeps the installer's
  version, publisher-only changes apply, and both-changed keys become conflicts
  that keep local content until `keep_mine` or `take_theirs`. Where a sub-Space
  sits is its own key (`tree:`), three-way on its parent: a publisher move carries
  (through `move_notis_space`) when the installer left the Space where it was, an
  installer's move stays, and both moving it elsewhere is a conflict (the same place
  is not). A move into a Space the copy no longer has stays put and is reported; one
  that would put a Space inside itself becomes a conflict. Each conflict carries the
  name of the installer's copy of the item (`conflict_items`). Unpublishing stops
  new installs and leaves copies untouched. In the Portal, the sidebar Store
  (`/store`) is the Space Store (your team and everyone, with install, update and
  unpublish). The Spaces home lists only installed copies with an update or a
  conflict to settle.

Rollout: the SQL lives in `migration/pending-production/20260926_spaces_*.sql`
and `20260927_spaces_*.sql` and is installed only on the isolated Spaces project
until the migration plan's acceptance gates pass. Account-deletion tests use
disposable accounts only.

#### Site origin

A Site runs its author's code, so it never runs where a Notis session lives: the Portal origin keeps
the session in localStorage, and a script-readable Home Screen cookie for `notis.ai` carries a
refresh token. Every Site has a host of its own: `https://<name>.notis.space` (a random name until
someone renames it), the account's own domain once it points at that Site, and
`http://<name>.localhost:<SITES_PORT>` in local development. The API builds every address from the
Sites apex `DOMAIN_SITES` and decides which origins are Site origins: `server/lib/space_site_origin.py`
owns that rule (including why a sibling host is not enough and which apexes it refuses), and
`server/lib/space_site_hosts.py` owns names and what each host serves. Hosting, the Worker, own
domains and the rollout are in [Sites hosting](sites-hosting.md).

Without a usable `DOMAIN_SITES` (unset, malformed, an IP address, or sharing a site with a Portal or
API host) Sites are not available: `GET /portal_spaces/sites` answers `available: false`, and turning
a Site on, for a Space or a record, is refused with `409 sites_not_available` before anything is read
or written (`set_space_site` in `server/lib/space_membership.py`). Turning an existing Site off keeps
working, and every Site still on stays visible with a way to turn it off. The share panel (the Space view's top bar Share) has Share and
Publish tabs; Publish (`SpacePublishTab` in `portal/src/components/spaces/SitePublishPanel.tsx`) then
says Sites aren't available yet instead of Publish, and keeps Unpublish for a Site still on. It
publishes the view's own Site, the Space's or its page's (`siteFor` in `portal/src/lib/spaceSharing.ts`).
A view a Space opens straight onto (`landingParents` in `portal/src/lib/spaceLanding.ts`) publishes
the outermost such Space instead (`PublishWhole` from `SpaceTopBarShare`), and lists its own Site only
while it is on. With `published_with` set and no Site of its own on, the tab shows "Published with"
and the link on that Site's address instead of Publish, with Hide from this site; hidden, it shows
"Hidden from the <Space> site" with Restore above its own Publish.
A record page the view shows with `DocumentPage` `share` on adds its record-param Site (`record_key`
set), with a page picker when there is more than one: while it shows, the page registers in the view's
`RecordShareSlot` (`portal/src/lib/spaceRecordShareSlot.ts`) and drops its toolbar Share, so the view
keeps one Share. The tab reads that Site with `recordSiteFor` and turns it on or off through `site()`
in `portal/src/lib/spaceRecordClient.ts`; the view's own page has one Site, so it replaces the view's,
and the top bar globe and the tab's dot show while any of these Sites is on. When more than one Site
matches a page (`recordSites`: its record-param Sites under the param that opens it, plus an older
Site of its own view), Publish and Unpublish are disabled under the `siteRecordAmbiguous` note, and
`site()` refuses with the client-only `409 site_record_ambiguous` (the server's
`site_record_param_required` covers other refusals and keeps the generic Site error); when one of them
is an older Site of the view, the view's own Site stays in the picker so it can still be turned off.
A Space that opens straight onto the view
(`landingParents` in `portal/src/lib/spaceLanding.ts`: its chosen page, else its default child, as
`readSpaceLanding` follows them) never shows its own view, so for each one the person edits the panel
starts with a "Share all of {space}" row that turns it to that Space's sharing, with a way back. The
panel's adoption and caught-error measurement contract lives in `portal/src/lib/spaceShareAnalytics.ts`;
those terminal UI attempts are distinct from the committed, receipt-deduplicated outcomes in
`server/lib/space_analytics.py`. New panel series begin at their verified production cutover; earlier
use is unknown, not reconstructed from backend changes. Any other record-param Site (a
`ShareControl`, or a page shown in another Space's view) is managed from that record's Share popover.

The parts:

- **Site host**: the Portal codebase built with `NOTIS_PORTAL_TARGET=site` (`npm run dev:site` on
  `.next-site-dev`; `npm run build:site`, a static export in `portal/.next-site`). Only `*.site.tsx`
  routes exist there: one page, `portal/src/app/page.site.tsx` (`portal/src/site/SpaceSiteHost.tsx`
  under the root layout `portal/src/app/layout.site.tsx`), which every path of every Site address
  serves. It has no Portal API routes, middleware, rewrites, analytics, third-party tags or Desktop
  code, and its Supabase client never stores a session. It opens the Site with `site-open`, which
  takes no token: the API knows the Site from the page's origin and answers with the Space, the
  Site's token (kept in memory only, never in the address or in storage), its title and whether it
  shows the Made with Notis badge. Views live in the query (`/?space=&record=&selection=`, any path),
  so an open view's address can be copied and shared. A renamed Site answers `site_moved`, and the
  page moves to the new address with the same path and query (`portal/src/site/siteLocation.ts`); an
  unpublished one says it isn't published. It refuses to run on, or beside, a Notis app or API host
  (`siteHostAllowed` in `portal/src/lib/siteOrigin.ts`, the API's rule from the browser side). It
  calls the API that its document names in `<meta name="notis-api">`, which the Worker writes, else
  `NEXT_PUBLIC_SERVER_URL` (`next dev`), so one export serves beta and production. Its security
  headers (`portal/site-security-headers.json`, among them `frame-ancestors 'none'` and
  `worker-src blob:`, so no Service Worker can sit in front of a Site) come from `next dev` locally
  and from the Worker otherwise. Site bundles get React as frozen copies on non-writable `window`
  properties (`portal/src/site/SiteHostGlobals.tsx`, `portal/src/site/frozenGlobals.ts`), loaded
  bundles stay in a module-scoped cache instead of `window.__appBundleCache`, and the Portal's mutable
  bundle source preload global is ignored (`portal/src/lib/appAssetCache.ts`, `portal/src/lib/appBundleLoader.ts`;
  Site hosts accept only the head-locked one-shot closures defined by `portal/src/site/siteOpening.ts` before
  any author bundle runs, verified against the expected SHA-256 digest).
- **notis.space Worker** (`sites-worker/`): serves that export on every Site host. It asks the API
  what a host is (`POST /portal_spaces/site-head`, server to server, reused for a minute) and answers
  with a redirect, the document with that Site's head tags, its robots.txt and sitemap, or a file of
  the export ([Sites hosting](sites-hosting.md#the-worker)).
- **API**: `SiteOriginMiddleware` (`server/lib/space_site_origin.py`) runs before every other
  middleware (`server/main.py` registers it last; `server/tests/test_space_site_origin.py` checks the
  real app). A request whose Origin is a Site host reaches only the anonymous Site routes, as `POST`,
  with CORS for that origin, no credentials, and Authorization and Cookie removed before any other
  middleware sees them. Anything else from it is `403 site_origin_forbidden`, and every WebSocket
  handshake from it is refused (close code 1008).
- **Local development**: a `dev.sh` stack started with `--with-sites` (or `--full`, or a
  `PORTAL_MODE=prod` Portal) starts the Site host and gives the backend `DOMAIN_SITES=http://localhost:<SITES_PORT>`, so its Sites open at
  `http://<name>.localhost:<SITES_PORT>` (the port: [development workflow](development-workflow.md)).
  `PORTAL_MODE=prod` serves the export through the Worker (`wrangler dev --env dev`) instead of
  `next dev`. Any other stack (headless, or a dev-mode Portal without `--with-sites`) starts no Site
  host and gives the backend an empty `DOMAIN_SITES`, so it issues no Site addresses. `*.localhost` Site hosts pair with the `localhost` Portal only in
  development (`ENV=dev`).

Remaining risk: until `notis.space` is in the Public Suffix List's private section
([Sites hosting](sites-hosting.md#public-suffix-list)), every `<name>.notis.space` Site shares one
registrable domain with the others. A Site page can set a cookie for `notis.space` that every other
Site's requests carry, and Sites are same-site for each other (SameSite cookies, Fetch Metadata). No
Site session or token lives in a cookie, so that reaches nothing; keep it that way. Each Site keeps
its own origin-scoped storage (localStorage, IndexedDB, Cache Storage, Service Workers), and a
connected domain is a site of its own.

### Selected Space source verification during the cutover

Spaces and SDK reports use the canonical SDK Shadow presentation. The
selected-Space verifier renders through that same component with a synthetic
runtime; no iframe SDK host or postMessage transport remains. Space bundles must
export `SpaceView` exactly. Shadow DOM provides style isolation only, not isolation
from same-origin JavaScript or credentials. Current backend access, declared
actions, record context and receipts remain enforced on the supported API path.

Built CSS is self-contained: the CLI and backend refuse residual top-level CSS
imports before verification or publication, including imports in older saved
builds. Local and Tailwind imports in editable source remain supported when the
bundler resolves them into the output. The guard reads CSS tokens so comments,
quoted examples and declaration data keep their ordinary behavior. Built stylesheets
must use UTF-8. A UTF-8 BOM is accepted and takes precedence over an encoding
declaration; without it, a leading charset declaration must name UTF-8. Invalid
bytes or a different declared encoding require a fresh UTF-8 build. Validation
preserves accepted artifact bytes unchanged.

The host separates presentation selection, authenticated session and transport
credential lifetime. Selection or a token refresh within the same login preserves
drafts; a changed account, record, release or access scope retires the old
transport. Source-visible descriptors are separate from the transport's private
authority snapshot. Exact pinned obsolete SDK files are removed during embedded
SDK refresh; modified/additional files are retained for explicit reconciliation.
These implementation boundaries still require source rebuilds and live
Portal/Desktop acceptance before declaring a migrated account ready.

Each database binding in the source-visible descriptor may name a generic
`operations` entry per operation, the adapter that `useNativeDocuments`,
`useNativeCount` and `useNativeMutation` call. It is always one declared, currently granted action:
the only one for that binding and operation, or, when a binding declares several,
the single one whose request is the unconstrained native transport (an open
`{type: "object"}` request or exactly the generic tool's request schema). Narrower
actions on the same binding, such as a one-record body read or a body-only update,
stay callable by their own action ID only. When no single action qualifies (two
unconstrained actions, or only differently constrained ones), the binding exposes
no generic operation and the view calls its actions by ID. Every action keeps its
own grant, input schema and read-only classification; the generic mapping never
merges, guesses or widens them (`server/lib/space_descriptors.py`).

The Spaces protocol is feature-gated independently of the legacy app commands.
Use an exact source key and destination Space when authoring an existing Space:

```bash
notis spaces pull <space-id> ./space-source
notis spaces build . --space overview
notis spaces verify . --space overview --space-id <space-id>
notis spaces deploy . --space overview --space-id <space-id> --request-id <stable-release-key>
```

By default, verification checks authorization for actions outside the reuse map and publication
authorizes actions not supplied by `--reuse-grants`. For a permission-preserving
source update, add `--reuse-grants-only` to verify, preview or deploy and provide the
complete action-key → existing-grant-ID map with `--reuse-grants`. The typed source
request pins `authorization_mode: "reuse_only"` in verification and the immutable
release plan; changing the mode requires a new request ID. Omitted actions retain
their complete declarations but have no grant or runtime capability. No action is
authorized implicitly, including during preview. This mode requires already-bound
databases: prospective database creations/additions are refused because ordinary
promotion would authorize their native actions. Skill/link/version/source CAS and
the final grant, issuer, binding and provider checks still apply.

#### Source, links, Skill folders and the lock file (R5, decision 10)

`notis spaces pull` writes three things next to the source: the Space's links as
`resources.json` (`[{kind, id, alias}]` for databases, Skills and automations;
document links are record links and stay out of the list), every editable linked
Skill as a full bundle under `skills/<alias>/`, and a local lock in
`.notis/space-lock.json` recording the pulled list and, per Skill, its ID,
binding, binding revision, content version and folder hash. The lock is
local-only state like `space-source.json` (`.notis/` is git-ignored by the
scaffold and excluded from every archive); `resources.json` and `skills/` are
not part of the portable definition either: they are regenerated from the
server on pull and never travel in the source archive. A Skill listed without an
editable folder (unreachable link, curated install) is reported and skipped.
If an earlier source snapshot contains an editable linked Skill folder, pull
projects that Skill's verified current head over only the exact downloaded folder.
It checks the local snapshot before atomic replacement, retains unrelated source,
and refuses changed or unsafe local files. Archived Skill bytes never become a
second authoritative head or an implicit Skill edit on the next deployment.

`notis spaces deploy` and `notis spaces preview` compare the working tree with
the lock and send only what changed since the pull: an edited folder becomes a
Skill edit expected at the pulled content version, a new folder under `skills/`
becomes a new Skill linked to the Space under the folder name, a deleted tracked
folder or a removed list entry becomes a link removal (decision 9 when it was the
last reachable link), and a new list entry becomes a link addition with R3
authority. Unchanged folders and entries are skipped, so edits and links made
elsewhere since the pull are kept. The server checks every item against the
live Space before any upload: an item that changed on the server and locally is
named (`space_source_conflict`), the reply points to `notis spaces pull`, and
nothing is changed. A folder cannot rename a Skill (use `notis skills update`),
a list entry cannot rename an alias, and a resource the definition declares
cannot be unlisted by the same release.

Deleting a Skill through the legacy path (`skills.status = 'deleted'`) removes
its Space links in the same transaction (trigger
`skills_remove_deleted_space_links`; while the Spaces structure lock is busy it
skips with a warning rather than failing the delete). Restoring the Skill does
not restore its links. A link left by an earlier delete has no native Skill
identity, so every release that touched it failed; remove it by binding like any
other link: `notis spaces links list <space-id>` names the binding and its
revision, then `notis spaces links remove <space-id> <binding-id> --revision <n>
--request-id <stable-key>` (`portal_spaces/space-link-remove`) applies the
resource's own link change. For a missing or deleted Skill only a removal is
accepted, by an Editor of that Space; adding a link to it is refused.

Keep the Space reachability helpers (`notis_space_parent_contexts`,
`notis_space_ancestors`, `notis_space_access_path_visible`,
`notis_current_space_editors`, `notis_space_tree_roots`,
`notis_space_record_parent`) in PL/pgSQL. As SQL functions with `SET
search_path` they are never inlined and are planned again at every nested call,
so one source release checking five links ran past the 8 s statement timeout
(57014). PL/pgSQL keeps their plans for the session: the same five links take
about 0.6 s instead of 2 s on a seeded branch.

`notis_space_assets_seeded(uuid[])` repeats the seed rule of
`notis_resource_link_reachability` (the resource's owner is a current Editor of
the link's Space, directly or through the owner's Team, or a Space-owned
resource's link shares a tree root with its origin), so
`notis_space_asset_reachable` and `read_notis_view_catalogue_v2` run the full
graph only for the links it does not return. Change both rules together: every
link it returns must be reachable in the graph. It runs once per check rather
than once per Space, so it stays SQL (a PL/pgSQL copy saved about 0.2 ms a call).

An added existing database may be consumed by the same source under its new
alias. Verification checks the publishing Editor's R3 authority on that database
before reading its current native schema, then pins a prospective binding identity
to the Space, actor, base revision, alias and database. It does not attach a link
or create a grant. Sealing preserves those exact pins; native actions that use a
pending binding remain unavailable until promotion, so preview rendering uses
the declared verification fixtures. The existing database's schema is never
rewritten by linking it. An alias collision, lost Editor access or schema change
requires fresh verification, not an implicit retarget or pre-link workaround.

The release plan carries the pending changes and journals each Skill bundle as
a release object (`skill:<alias>`), verified like the source. A sealed candidate
(preview) applies none of them. Promotion, and therefore `deploy`, commits them
in one transaction through the existing writers (`begin/commit_notis_space_skill_edit`,
`begin/commit_notis_native_skill_creation`, `change_notis_resource_links_v2`) right
after the candidate assertion and before the live pointer moves, then records
the outcome in `space_source_releases.applied`. New databases and their bindings
are prepared before the link writers; starter rows and exact native grants are
materialized only after all links exist. A new database's starter relation can
therefore reference an existing database added in the same release. The ordinary
six-argument link writer remains the empty-pin route; pinned binding identities
participate in replay matching. A failure anywhere leaves the
previous release, every Skill and every link unchanged, and a replay by request
ID returns the same `applied` result only for the original actor while they remain
a current Space Editor. The CLI then
rewrites the lock and `resources.json` from the applied result, so the next
deploy diffs against the new baseline; `notis spaces promote <release-id> [dir]`
does the same for a promoted preview.

Verification and deployment render the selected frozen build with **synthetic
fixtures only**. They do not execute native/provider actions to discover what a
view needs. Declare a source-relative `verificationFixtures` JSON file in the
Space definition when its initial rendering invokes actions:

```json
{
  "actions": {
    "load": [{ "inputs": {}, "result": { "rows": [] } }]
  }
}
```

A view that opens on other tabs or pages from its params (each with its own `ViewSkeleton` region) lists
them in the fixtures as `context.skeletonParams`, for example `[{ "tab": "timeline" }]` (at most four flat
string objects): verification measures each one's loading skeleton too and adds its regions beside the
opening view's, so a visitor who lands on that tab sees its own shape. The view reads the param from its
runtime context (`context.params`), and the regions keep their own `skeletonKey`.

One loading skeleton is stored per release and shown to everyone who opens the Space, Site visitors included.
Verification renders the view as an Editor, but when the Space marks parts of its view `editorsOnly` (lists,
actions, params or columns) the skeleton is measured from the view as the public sees it (View as the public), so
visitors never see the outline of the editors' page. A view that is wholly editor-only keeps the editors' skeleton.
`spaces verify` reports `skeleton.audience` (`editor` or `public`) and says so in its summary.

Fixture inputs must exactly match a declared action's input schema and one case;
unknown actions, absent cases and broad tool/request transports fail verification.
Use fictional populated/empty cases, never exported account content or credentials.
The diagnostic records exact source/artifact/fixture/renderer identities; it is
not a reusable approval stamp. Initial deployment verifies its captured bytes.
After an uncertain publication reply, retain the source bytes and request ID so
the original concurrency check and release intent can be reconciled. Containers
report rendering as not applicable rather than a UI pass. Store publication remains
a separate operation and approval boundary.

For a presentation that initially opens a Markdown body, the same fixtures file
may declare `documentBodies: [{ request, result }]`. The request is an exact
`{ operation: "read", binding, recordKey, readAction }`; the result contains
`record_key`, `title`, `revision`, `schema_revision`, and `content_markdown`.
Use fictional record keys and content. The harness checks the declared canonical
native QUERY action and its input schema; it never contacts the API or provides
body Save during offline verification. Exercise saving separately on the isolated
stack, including first-save bootstrap, exact receipt retry and grant revocation.
Record component fixtures (`recordViews`, including the HTML an `HtmlFrame`
shows in previews) follow the shape in
`server/skills/notis-spaces/references/sdk.md#offline-fixtures`.

Fixture `images` map an https URL the fixture rows hold (a files or URL property,
a cover) to an image file relative to the fixtures (`.png`, `.jpg`, `.webp`,
`.gif` or `.avif`, in the fixture file's folder or below it, at most 32 of 2 MB
each and 16 MB in all, under the renderer's 32 MB asset budget). The build adds
those files to the frozen source, so they publish with it; the offline renderer
allows only those URLs' paths in its image policy and serves their bytes through the fixture broker's `asset` read
(`createSpaceFixtureEngine` in `packages/cli/src/runtime/space-test-server.js`).
An image a fixture render cannot load fails verification with its URL named.

#### Provider actions: one sealed issuer grant

A declared action can target any final tool available to its issuer through the
CLI: native tools, Composio integrations, remote `CUSTOM_*` MCP tools and desktop
MCP. Generic bridge, shell, run and agent-control tools are excluded. Spaces keep
`callTool`, raw `request` and `listTools` disabled; source uses `useAction` or
`useActionQuery` and sends only the action ID, typed inputs and source revision.

The template fixes the tool, account selectors and non-input arguments. A literal
`arguments.account` selects a Composio account exactly as the CLI does; without
one, the issuer must have exactly one active account for that toolkit. Registered
Custom MCP servers with `NO_AUTH` instead pin the owned server row and explicitly
select no account; declarations cannot add an account selector to that binding.
Browser inputs cannot select a different tool, account or fixed target. Publishing pins
the grant and template digest; changing either requires new authorization.

The sealed pipe (`server/lib/space_tool_pipe.py`) pins the tool family, schema,
version, connection identity and read-only decision. Each call rechecks current
Space authority, issuer permissions and the issuer's active connection, rebuilds
the arguments and dispatches as the issuer. The viewer remains the receipt actor;
provider access, credit caps and usage billing belong to the issuer. Composio and
Custom MCP use grant-scoped sessions restricted to the grant's toolkit and account
(for a saved MCP server, the account it signs in with now).
Nested generic dispatch remains unavailable inside a Space action.

Native query/insert/update/delete transactions keep their existing authorization
path. No database has a writer tool of its own: rows are written with
`LOCAL_NOTIS_DATABASE_UPSERT_ROW` or the native insert and update actions.

Declared writes are available to viewers who can invoke the action. Read-only
renderers and isolated stacks admit only sealed reads; Record Sites keep their
separate native-record action scope. Background renders still refuse paid or
unknown-cost reads. Receipt replay and settlement retain the same exact-request
and current-authority checks without repeating the accepted tool effect.
An accepted paid write retains its result and usage for settlement even if access
is revoked during the provider response; the final projection still withholds it.

Desktop schema discovery on an isolated stack is limited to the exact owned
connection being authorized. Its READ call additionally requires the durable
receipt and grant. The authenticated API-to-broker request carries that authority
bound to one computer and exact request; generic Desktop discovery, calls and
shell commands remain fenced. Use a harmless run-owned stdio fixture for local
acceptance, never an unrelated Desktop server copied into the test database.

Tool-specific read rules preserve the following narrower contracts; they do not
limit the pipe's general final-tool support:

- **PostForMe:** `LOCAL_POSTFORME_GET_POSTS` and `LOCAL_POSTFORME_GET_POST` fix
  `platform` and `account_label` and pin one current issuer account. Lists fix a
  limit from 1–50 and unique statuses (`draft`, `scheduled`, `processing`,
  `processed`); only an integer offset in 0–10000 varies. One-post reads allow
  only a required bounded ID matching `^[A-Za-z0-9_-]+$`. Results are checked
  against the pinned account before projection. Every PostForMe call goes through
  a small per-key limiter in `server/lib/postforme.py`; a rate-limited GET, PUT or
  DELETE waits (Retry-After, else 1/2/4 s) within 12 s per tool call, a create is
  never repeated, and what is still rate limited fails with `error_code: rate_limited`.
- **Better Stack:** legacy `BETTER_STACK_LIST_MONITORS` (`{page:1,per_page:50}`)
  and `BETTER_STACK_LIST_HEARTBEATS` (`{page:1}`) grants preserve their fixed page,
  connection identity/version and monitoring-field projection, excluding
  heartbeat ping URLs and authentication fields. Other declared tools use the
  generic schema/effect rules.
- **GitHub GraphQL:** the read rule admits one canonical `query` operation with
  `repository` root fields, typed variables and the bounded subset enforced by
  `server/lib/space_github_reads.py`. Compile with
  `compile_github_graphql_template` before packaging; comments/whitespace are
  normalized and the exact document participates in all digests. Mutations,
  fragments, directives, introspection and unsupported literal/type forms do
  not qualify as reads. Results expose only selected fields; provider errors
  alongside data are marked `partial`.
- **Reminders:** existing `LOCAL_NOTIS_LIST_REMINDERS` grants keep their fixed
  `page_size` and no runtime inputs. The native call reads the issuer's reminders,
  with the canonical pagination semantics.

Legacy templates, digests and grant IDs stay fixed. The pipe maps saved provider values to
families and retains the pinned tool version and, except for saved MCP servers, the
pinned account; remote MCP grants resolve through their saved Custom MCP binding.
A changed or revoked identity never falls back to the viewer or a replacement
connection. Remote transport migration and credential cleanup, including the
deployment gate for previously working typed reads, are documented in
[Composio Custom MCP](composio-custom-mcp.md#rollout).

**Connection changes.** A saved MCP server's grant is authorized by which server the
issuer saved, not by the row or the Composio account it signs in with. Its identity
(`notis_space_mcp_record_identity`) covers the owner, address, transport, execution
location, Runs on computer, auth type, static header names and the stdio command,
arguments and variable names. It ignores the row ID and name, header and variable
values, the tool restriction, Test results, sign-in state and tokens, OAuth client
settings, label, description, the Composio binding columns and any later column, so
a Test, a Reconnect, a key rotation, a rename and the nightly refresh keep the grant,
and each call runs with the server's current account and toolkit. The pin's account
identity (`identity`, `identity_parts`) is followed too, for the same account as for
a Reconnect's new one: the nightly refresh rewrites that account in place (its client,
scope string or tenant fields), and comparing it exactly refused every read of the
Space until it was published again (a desktop
server's grant keeps its pinned row and upstream tool, so its action name does not
change with the server's name). A pin issued with
a sign-in never runs accountless and a `NO_AUTH` pin never gains one; a lost sign-in
refuses calls until the issuer reconnects. Deleting the server leaves its grants
dormant: calls are refused until the issuer saves the same server again, then
`notis_space_mcp_pinned_connection` resolves the pin to the one row saved after the
newest grant pinned to the deleted row (`read_notis_space_grant_pin_issued_at`). A
copy that already existed is never followed, two new copies refuse until one goes,
and a pinned row that still exists is never replaced by a match. The followed row
must sign in with its own Composio account; it never borrows another one. Changing which server a row is disables legacy `mcp` grants pinned or
re-anchored to it for good (`notis_space_mcp_connection_changed`); sealed pipe
grants are refused while their pinned server identity differs. A Composio toolkit
grant (no saved server) keeps its pinned account; while that account still exists
but has lapsed (expired or revoked), calls are refused. Once it is deleted (a
disconnect or a reconnect), the grant follows only an active account the issuer
connected after the newest grant pinned to the deleted account: the only such account, or the one the
template's account selector names (a selector naming the deleted account's ID
refuses); two candidates refuse, and an account that existed before the grant is
never followed. A PostForMe grant pins one account: a status other than
active refuses calls until that account is active again, while a different account,
a cleared account, a renamed label, changed permissions or a deleted row disables the grant
(`notis_space_postforme_connection_changed`). A disabled grant never comes back;
the Space needs a new authorization.

A refused read tells the caller what clears it. The Portal shows "reconnect the
integration in Integrations, or publish the Space again" for a
`connection_unavailable` result, and a render answers `render_read_unavailable`
(409) with the read's `action_id` and its `reason` code
(`view_render_access.refused_read_error`), never `render_access_changed`.

#### Viewer reads: explorer Spaces see what the viewer can open

A Space page normally reaches only the resources its Space links, through
declared actions that run with the saved issuer grant. An explorer page (a
database catalogue, a Skill graph) instead declares **viewer reads**: it shows
each signed-in viewer everything that viewer can already open, with that
viewer's own authority. There is no grant, issuer or billing, and no write.

```ts
export default defineSpace({ name: 'Catalog', entry: './view.tsx', viewerReads: ['databases'] });
```

- Families: `databases` allows `list_databases`, `get_database` (schema) and
  `query_database` (rows, count, aggregate or search through the native query
  normalizer); `skills` allows `list_skills` (optionally `include_content`,
  paginated by `after`/`limit`) and `get_skill` (content); `usage` allows
  reading the viewer's own usage summary. (The "Your bug reports" Space instead
  calls the Tickets Space's `access: ['signed_in']` remote API via `apis.tickets`,
  `server/lib/bug_tickets/tickets_space.py`, with SQL fallback in
  `server/lib/bug_tickets/tickets.py`.) Skill content is read
  with one snapshot per Skill, eight at a time; the SDK's `useViewerSkills`
  starts the next content page from a quick read without content (its cursor),
  at most two content pages and one cursor read at a time so a large inventory
  never takes every API worker, and drops a page whose cursor no longer
  matches. A Space bundles the SDK when it is built; Spaces built with an earlier
  SDK read one page after another, so the Portal's viewer-read bridge reads ahead
  (`spaceSkillPagesAhead.ts`) for lists read to the end: the SDK's own Skill
  pages (every SDK version reads all pages, `limit` 100 with an explicit
  `include_disabled`), and any other list once the Space asked for one of its
  later pages. With such a content page it sends the same page without content
  (the cursor) and starts the next content page from it, hands that page over
  when the Space asks for exactly that cursor within 30 seconds, sends identical
  reads in flight once, and holds at most one page ahead per list. A read started
  before a change the view is told about (its query cache invalidated, by the
  view, its host or a live signal) is never shared with or handed to a read asked
  after it. Each request is an ordinary viewer read with the same checks. A list
  that fits one page costs one extra quick read; a Space that reads only a first
  page of a longer list of its own costs nothing more, while an SDK Skill read
  of a longer list starts its next content page at once. The built manifest
  carries `viewer_reads` sorted; it is absent when none, containers cannot
  declare it, and `spaces verify` returns it as `capabilities.viewerReads` and
  names it in its summary so the reviewer sees it before publishing. It travels
  in Store packages with the manifest.
- Server path: `POST /portal_spaces/viewer-read` with `{space_id, revision,
  operation, input, document_id?, preview_release_id?}`
  (`server/lib/space_viewer_reads.py`). It is not a Site operation: any link
  credential is refused (`site_operation_unavailable`), an anonymous caller gets
  `sign_in_required`. The same `resolve_space_execution` as actions resolves the
  exact live revision or an Editor-gated preview, the viewer must be a current
  Editor (`editor_required`), and the executable revision must declare the
  family (`viewer_read_undeclared`). Unknown or write operations fail with
  `viewer_read_unsupported`; inputs are closed per read (`invalid_viewer_read`).
- Scope: resources come only from the viewer's own inventories
  (`list_notis_database_inventory` and `list_notis_skill_inventory` with
  `p_actor` = viewer): their standalone resources plus those linked in Spaces
  they can open. Links that are not available (R10) are never returned or
  followed; a database or Skill reachable only through them, or belonging to
  someone else, answers `database_unavailable` or `skill_unavailable` (404).
  Schema and rows then go through `describe_native_database` and
  `execute_native_data(operation='query')` as the viewer, so the native resolver
  rechecks access in SQL. Skill content comes from `with_skill_content`: present
  for Skills the viewer can edit, `null` for curated installs and legacy Skills.
- Catalog facts: each `list_databases` entry also carries `updated_at`,
  `documents_count` (stored count, else active documents) and
  `owner_space_id`/`owner_space_name`, the root Space the database came from
  (a converted App), named only when the viewer reaches it through that root or
  owns it; otherwise the root of its first available link, or `null`. These are
  presentation only and come back `null` when they cannot be read. The list
  always rebuilds the inventory; `get_database` and `query_database` reuse the
  viewer's inventory for up to 60 seconds (one rebuild before refusing an ID it
  does not hold), because the resolver rechecks access on every read.
- Runtime: the descriptor lists `viewerReads` only for a signed-in viewer
  (never on a Site). In source, gate on `useViewerReadAvailable(family)` and
  read with `useViewerDatabases()`, `useViewerSkills({ includeContent })` or
  `useViewerRead(operation, input)`; the SDK guard refuses undeclared families.
  Results are cached per viewer through the Space cache scope.
- Offline verification serves them from fixtures:
  `"viewerReads": { "list_databases": [{ "input": {}, "result": { "databases": [] } }] }`,
  only for declared families, with fictional data. To check the live answer as
  yourself, run `notis spaces viewer-read <space-id> <operation> --revision <n>
  [--input '<json>']`.

#### Cloud computer in Spaces (`cloudComputer`)

A Space page can run one command or write one file on each viewer's own cloud computer once
that viewer allows it; that is how Conductor's Check dev, Sync, Archive, Connect GitHub and
environment file upload run without a conversation. The power comes from one reviewable
declaration and nothing else (`server/lib/space_cloud_computer.py`); a page without it is
refused with `cloud_computer_undeclared`:

```ts
export default defineSpace({ name: 'Workspaces', entry: './view.tsx', cloudComputer: 'shell' });
// With long-running services (approved with the revision, like the level):
export default defineSpace({ name: 'Video', entry: './view.tsx', cloudComputer: {
  access: 'shell',
  services: [{ id: 'editor', command: 'npm run serve -- --port $PORT', cwd: { space: 'source' }, ready: '/health' }],
} });
```

- **Declaration.** `read` returns the sanitized facts of `useCloudComputer()`; `shell` adds
  `run` (one non-interactive command), `upload` (one file written from the browser's bytes: at
  most 1 MiB inline, any size into the Space folder through a direct transfer, see Transfers) and
  `importUrl` (the machine downloads a public URL itself). The manifest carries `cloud_computer`; containers cannot
  declare it; `spaces verify` names it in its summary. Source calls it through
  `useCloudComputerShell()` (`level`, `status`, `requestApproval` for either level; `run` and
  `upload` when `available`, that is `shell`) and `useCloudComputer()` (facts, plus
  `requestApproval()`); once the viewer allows it, every mounted facts read runs again. No
  registry tool is reachable by name, and `env`, `diagnostics`, file listing and download are
  not offered (a `cat` through `run` reads what the view needs).
- **Files through actions.** A Space that runs on its own machine keeps the files its page saves there, for
  every collaborator. A declared action with a Cloud Computer file tool (list, download, upload, or a file path
  given to an integration upload) opens that same machine; a download that finds nothing there then asks the main
  computer of the person who authorized the action (`space_action_sandbox_session`, SPC-5280).
- **Whose computer.** The Space's own machine, billed to its owner, by default
  (`effective_cloud_computer_scope`). With `scope: 'viewer'`, or where Space machines are not configured:
  always the signed-in viewer's own cloud computer, as that viewer, with
  the tool's own `cloud_computer` entitlement, sandbox path and credit checks; never the Space
  owner's or a grant issuer's. Sites, link bearers, CLI-scoped tokens
  (`cloud_computer_portal_only`), agent renders and verification harnesses never get it; the
  viewer must be a current Editor. Dispatch runs in `server/lib/space_cloud_computer.py`: a shell
  call first copies only the Space's own Skills to `space-skills/<space id>/` (Conductor runs
  `workspaces-shared` scripts), never the viewer's personal Skills, and skips the copy while a
  fingerprint shows the same Skills and versions; a file write never starts a stopped cloud computer. Out of credits answers `credit_cap_reached`
  (402); a credit check that cannot be read never refuses the run (billing outages fail open,
  #2494). A run whose charge could not be recorded is audited as `billing_failed_after_run` and
  answers `cloud_computer_usage_unrecorded` (502, never run again for that request).
- **Approval.** The viewer approves it for their own cloud computer in a Portal prompt
  (`SpaceCloudComputerApproval`) that names the Space and the level, says who released the code
  it asks for (you, including your agents and the CLI; another person by first name or email;
  copied in from another Space or the Store; or not recorded) and whether it is an unreleased
  preview. The status read carries these facts as `release` (`preview`, `released_by`,
  `copied`) while it is not approved; they inform the person and never decide anything. The
  view can open the prompt with `requestApproval()` but never answer it: the `approve` call lives
  only in host code and runs on a trusted click, the prompt ignores clicks for its first 600 ms
  and focuses "Not now", and a retained Space that is not on screen cannot open it (its request
  answers not approved, and an open prompt closes when the Space leaves the screen). It is saved as a
  Space grant (`space_tool_grants`, issuer = viewer, tool `NOTIS_SPACE_CLOUD_COMPUTER`, template
  `{level, revision, revision_digest}`, a fresh random token per approval), so it is listed with
  `GET grants`, withdrawn with `grant-revoke`, and disabled with the viewer's other grants when
  they lose access or delete their account; allowing the same code again after a withdrawal
  creates a new grant. No Space action can reference it. A refused approval is said in the
  prompt; only lost access (`space_unavailable`, `sign_in_required`, `editor_required`) ends the
  page.
- **Pinned to the code.** An approval is valid only for the exact revision digest the viewer
  approved. Nothing carries it over to other code: not a teammate's release, not the viewer's own
  later release, not one their agents or the CLI published with their account, not a switch to a
  copy (it journals a `copy:` release in this Space whose actor is the person who applied it), and
  not a staged or abandoned release. Other code answers `cloud_computer_approval_required` (status
  reason `source_changed`) until the viewer approves it again; republishing the approved code
  itself keeps the approval. Code without a digest can never be approved
  (`cloud_computer_approval_unavailable`).
- **One approval per installed Store copy.** The exception is code the Store copied into the
  viewer's own install (recognised from the copy's release, job and install rows, never from
  names; `server/lib/space_cloud_computer.py` holds the details). The prompt then asks once for
  the whole copy, and one grant on the copy's root covers every Space installed with it and the
  Store updates the viewer applies (the update path asks them first), until an update asks for
  more: a Space newly declaring the Cloud Computer, a higher level or a new service (status reason
  `access_raised`). A new Allow of the copy replaces its earlier grants. Code the viewer writes
  into a Space of the copy, code without a digest, a preview, a copy whose root is gone and a
  copy someone else installed keep the per-revision rule; when the root's grant cannot be
  written, the Allow falls back to this Space's own approval. The installer's `GET grants` on any
  Space of the copy lists the copy's grant, and revoking it withdraws it for all of them.
- **What this protects, and what it does not.** Space source is not a JS sandbox: it runs in the
  Portal realm with the viewer's signed-in session. The prompt, the trusted
  click, the click delay and the pin protect a viewer from code they did not review that reached
  the Space by mistake or in good faith (a teammate's release, a Store update). They are not a
  security boundary against hostile page code: page code in the Portal realm can still forge an
  approval and run commands as the viewer (it holds the viewer's session and can call
  `POST /portal_spaces/cloud-computer` with `approve`, then `run`). Treat Editor access to a
  Space whose page declares `cloudComputer` as the power to run commands on each viewer's cloud
  computer. Making it a boundary needs a host-only step the server can verify (a confirmation
  outside the Portal tab, such as a Desktop native dialog, or a cross-origin Space runtime).
  Space Sites, which ran their author's code on the Portal origin with a signed-in visitor's
  session, now run on a separate origin on branch `spaces/sites-origin`.
- **Audit and retries.** `POST /portal_spaces/cloud-computer` (`operation`: `status`, `approve`,
  `facts`, `folder`, `run`, `upload`, `import`, `job.status`, `job.logs`, `job.cancel`, `service.lease`,
  `transfer.begin`, `transfer.status`, `transfer.commit`, `transfer.abort`; only `run`, `upload` and
  `import` take `request_id`, and a transfer is audited at `transfer.begin` as an `upload` row with
  request key `transfer:<session>`, its folder and its total size) writes a `space_cloud_computer_audit` row (Space, revision, viewer,
  approval, request key, command digest and first 500 characters, or upload path and size) before
  dispatch and completes it with the status, exit code and duration. Without that row nothing runs
  (`cloud_computer_audit_unavailable`). File contents are never stored or hashed. Every `run` and
  `upload` carries `request_id`, one key per run: the bridge makes one (`crypto.randomUUID()`)
  unless the page passes its own, and reuses it when the same run is retried after an uncertain
  outcome (no answer, a 5xx). A key that already reached the cloud computer is never dispatched
  again (`cloud_computer_already_ran`, 409, with the recorded `status` and `exit_code`; a unique
  index refuses a concurrent attempt); only a `refused` attempt, which ran nothing, frees its key.
  A run whose usage cannot be recorded after it ran keeps its real status and exit code with
  outcome `billing_failed_after_run`, carries its audit row as the billing recovery key, and
  answers `cloud_computer_usage_unrecorded` (502, `ran: true`, not retryable) without its result.
- **Limits.** Commands up to 16384 characters, `timeout_ms` 1000 to 720000 (default 60000),
  `max_output_length` up to 200000 (default 20000), `cwd` and upload paths normalized inside
  `/home/user` (the Cloud Computer's home folder; a `/vercel/sandbox` path from before 2026-12 is
  read as the same path there), upload `mode` 0 to 0o777, `request_id` 8 to 200 of `A-Z a-z 0-9 . _ : -`.
  Commands, paths and `utf-8` upload content must be valid Unicode text (a lone surrogate is a
  400, `invalid_cloud_computer_request`). Results carry only `status`, `stdout`, `stderr`,
  `exit_code`, `message`, `code`, `truncated` (run) or `status`, `path`, `size` (upload).
- **Space folder.** Each Space has one folder per machine, named by id:
  `/home/user/spaces/<space_id>/` on the Cloud Computer and
  `~/Documents/Notis/spaces/<space_id>/` on the Desktop, each with `files/ build/ tmp/ source/` and
  `.notis/space.json` (the readable label), plus a readable shortcut under `spaces/by-name/`
  (`server/lib/space_folders.py`, `server/lib/sandbox_space_process.py`). A person may map a Space to
  an existing folder instead (`space_folder_mappings`, per person, Space and target), set with
  `notis spaces folder` through `POST /portal_spaces/space-folder`
  (`get`, `set`, `clear`; Editors only; CLI tokens allowed). `run` without `cwd` still starts in
  `/home/user`; `cwd: { space: '<relative>' }` starts inside the Space folder, and every Space
  run, service and preview gets `NOTIS_SPACE_DIR` and `NOTIS_SPACE_ID`. The `folder` operation reads
  `{ path, canonical_path, mapped }`. The shell tool takes `space_id` for the same folder from a
  conversation, on the Cloud Computer and (through the bridge's `action.space`) on the Desktop. When
  a Space is purged from the bin, every machine that held its folder deletes it at its next session
  (`space_machine_folders.deletion_requested_at`; the Cloud Computer on its next shell or service
  call, the Desktop on its next bridge connection with `space_folders_delete` and the reply
  `space_folders_deleted`); a folder with a running job waits. Moving a Space to the bin keeps its
  folder. The disk janitor treats a Space's `build/` and `tmp/` as reclaimable.
- **Transfers.** Big files never pass through the API. `transfer.begin` (`dest: { space:
  'files/...' }`, a folder inside the Space folder, and `manifest: [{ path, size, sha256 }]`)
  answers `{ session_id, gate_url, transfer_url, pass, chunk_size, manifest }`: the pass is a
  15-minute gate pass (`server/lib/cloud_gate.py`) that names the session, the folder and the
  manifest's sha256. The browser PUTs `manifest`, then each part to
  `<transfer_url>/f/<index>?offset=N` (also `<transfer_url>/<index>?offset=N`) with
  `X-Notis-Sha256`; small files may go as one ustar batch (`POST batch`, entries named by file
  index). The gate's CORS lists the Portal and Desktop origins. `transfer.commit` has the machine
  check every file's sha256 and move the files into place (an existing file is replaced); a
  missing part answers `incomplete` with the parts to send. `transfer.status` answers a fresh pass
  and renews the session's 120-second lease, which gate traffic also renews; `transfer.abort` drops
  the staging. The machine's journal is the durable record of the parts, so a rerun with the same
  `session_id` (or the same manifest from the CLI) sends only what is missing. In the SDK,
  `useCloudComputerShell().upload({ file, dest: { space: 'files/name' } })` does all of this for
  a File or Blob above 1 MiB (below it the bridge writes it inline at the folder path), hashes
  the file in 8 MiB reads with an incremental SHA-256 (`portal/src/lib/sha256Stream.ts`), sends 4
  parts at a time and exposes `uploadProgress` (`preparing`, `sending`, `finishing`). The CLI side
  is `notis cc push` and `notis cc pull` through `POST /portal_spaces/cloud-transfer` (CLI tokens
  allowed; also a full folder inside /home/user on the person's own machine). `import` (`url`,
  `dest: { space: 'files/name' }`, optional `sha256`, `overwrite`) and the shell tool's
  `LOCAL_NOTIS_UPLOAD_SANDBOX_FILE` with `url` run a stdlib downloader on the machine that resumes
  with Range and checks the sha256 before it replaces the file. Sessions live in
  `cloud_transfer_sessions` for 24 hours; a committed session reports its size to the byte
  metrics as provider `direct`.
- **Services.** `cloudComputer: { access: 'shell', services }` declares up to 4 services
  (`id` lowercase, `command` up to 4096 characters, optional `cwd` as a machine path or
  `{ space }`, optional `ready` path, default `/`). They are part of the approved revision: other
  code needs a new approval before its services start. The on-machine controller writes each
  definition into `.notis/services/` of the Space folder and a registry entry
  `/home/user/.notis/services/<space_id>--<service_id>.json` (`port`, `pid`, `status`,
  `ready_path`), gives the service `PORT` (4100 to 4899, 127.0.0.1 only), `NOTIS_SPACE_DIR`,
  `NOTIS_SPACE_ID` and `NOTIS_SERVICE_ID`, waits up to 10 minutes for its ready path, restarts it
  after a crash (several crashes answer `failed`, reason `exited`) and starts it again after the
  machine resumes. Release capabilities carry `cloudComputer` as the level and
  `cloudComputerServices` as the declared ids.
- **Leases.** A visible view holds a lease on a service: `useCloudComputerService(id)` sends
  `service.lease { service, holder, visible }` every 30 s, and the server keeps a 120 s lease row
  (`space_service_leases`, `server/lib/space_services.py`). The first pulse, a pulse after a lapse,
  a service not ready yet and a confirmation older than 90 s start or check the service on the
  machine; the others only renew the row. A hidden tab or an unmount sends `visible: false`, which
  renews nothing, so the machine stops about two minutes after the last visible pulse. The answer is
  `{ service, status: starting|ready|failed|released, lease_expires_at, retry_after_seconds, reason,
  message, gate_url, pass, pass_expires_at, price: { hourly_usd, size } }`; `gate_url` and `pass`
  are set once the service is ready on a boat machine (`server/lib/space_gate.py`) and stay null on
  any other machine. The idle stop
  (`attempt_idle_stop`, both the timer and the cron) asks for live leases first and answers `busy`
  while one holds; a lease read that fails never keeps a machine awake. `CloudComputerWaking` shows
  the waking, failed and paused states in EN and FR.
- **Media and frames.** A video, audio or image element and a frame cannot send the Bearer pass, so
  `service.access { service, media?, frame?, path? }` (shell level, a ready service of the viewer's
  own boat machine) answers `{ service, gate_url, media: [{ path, url, expires_at }], frame }`:
  up to 50 links that each open one file for ten minutes with Range (seeking), and a one-time
  two-minute frame code. `useCloudComputerService` exposes them as `mediaUrl(path)` (issued on first
  use, batched, renewed two minutes before they end), `media(paths)` and `frameCode(path)`.
  `CloudComputerFrame` (from `@notis/sdk/ui`) shows the service in a frame: it loads the gate's
  sign-in page, posts the code only to the gate origin when that page says it is ready, and the
  gate then serves the service from its root (GATE-009), so an app built for its own origin runs
  unchanged. The Portal origin, `notis-app://.` and `CLOUD_GATE_EXTRA_ORIGINS` may frame the gate
  ([gate](cloud-computer-gate.md)).
- **Jobs.** `run` with `detach: true` starts the command in the background and answers at once with
  `{ job_id, job }`; `timeout_ms` for a job is 1000 to 21600000 (default 3600000). A job runs under a
  machine-side runner in `/home/user/.notis/jobs/<job_id>/` (output, exit code, cancel and
  timeout marks; `server/lib/sandbox_jobs.py`) and holds a job lease until it ends, so the machine
  stays up while it runs. `job.status`, `job.logs` (`offset`, up to 200000 bytes, answers `text`,
  `next_offset`, `eof`) and `job.cancel` (TERM then KILL to its process group) read and stop it;
  `useCloudComputerJob()` polls them. A job whose machine restarted or whose runner died answers
  `lost`. The shell tool exposes the same through `detach`, `job_id`, `job_action` and `log_offset`,
  and the CLI through `notis cc run --detach` and `notis cc job status|logs|cancel`.
- **Still missing.** A Portal place that lists and withdraws the approval: today it is withdrawn
  only with `notis spaces grants revoke`, so the prompt promises only that it ends when any
  other code replaces the approved code or the viewer leaves the Space. Also the Conductor and
  Coding Spaces switching their controls back to direct runs.

#### What a view declares (V4): path, params, shows, memory, chrome, markdown

A view (a Space with a page) declares what it shows and which URL params it takes,
so agents, links and memory can use it without reading its code. `specVersion: 2`
is an optional marker, not an opt-out: `spaces build`, `spaces verify` and deploy fail when any presentation
lacks `path`, `description` (one line) or `memory`, when a param has no description,
when two record params claim `main` for the same database, or when a `shows` filter
names an undeclared database, an unknown param or (at verify, against the linked
schema) an unknown property, an operator that does not fit it or a missing select
option. Omitting the version does not waive any required declaration. The portable
wire schema remains `notis-space/v1`. Containers have no page and reject page-only
fields; their explicit version-2 form requires `path` and `description`, never `memory`.

```ts
export default defineSpace({
  name: 'Tasks', specVersion: 2, path: 'tasks', entry: './view.tsx',
  description: 'Every task, filtered by status.',
  readableContext: 'All tasks. ?status= narrows the list; ?task= opens one task beside it.',
  resources: { tasks: { kind: 'database', key: 'tasks' } },
  params: {
    task: { type: 'record', database: 'tasks', main: true, description: 'The task opened beside the list.' },
    status: { type: 'enum', values: ['inbox', 'done'], description: 'Only tasks in this status.' },
  },
  shows: {
    tasks: { database: 'tasks', open: 'task',
      where: { field: { property: 'Status' }, op: 'equals', value: '{status}' } },
    drafts: { about: 'Draft posts kept in the website database.', services: ['website_db'] },
  },
  memory: { markdown: true, attachments: false, screenshot: false, snapshots: ['on_render'] },
  chrome: 'portal',
});
```

- `path`: up to four lowercase words joined by `/` (`notes`, `seo/keywords`); a word
  never looks like an id. The reserved Portal roots check belongs to the link work (V2).
- `params`: `record`, `enum` (with `values`), `text`, `number`, `date` (`YYYY-MM-DD`)
  or `boolean`, each with a `description`, optional `required` and a type-checked
  `default` (never for record params). A record param names a declared database
  resource; `main: true` makes this view that database's main view (one per database),
  `slugProperty` names the property that makes the record slug and `page` opens
  matching records full screen ([Record pages](#record-pages-page)). `record`,
  `assistantThread` and credential-like names (`jwt`, `code`, `state`, `key`, or
  containing token, secret, password, credential, session, auth or api key) are
  refused; the Portal drops those names from Space links. `selection` is an ordinary
  declared param.
- `shows`: `{database, where, open?}` runs the native filter language
  (`{field: {property | property_id | column}, op, value}` with `and`/`or`; see
  `server/lib/native_data_query.py`). Whole-string values `{param}`, `{param.property}`
  (record params), `{record}` and `{record.property}` (the view's single record param,
  else the collection record) are placeholders. A condition whose placeholder has no
  value is left out (optional filters); a multi-valued record property matches any of
  its values. `open` names a record param over the same database. Anything else is
  described as `{about, services?}` and never queried.
- `memory`: `markdown`, `attachments` and `screenshot` booleans plus `snapshots`, a
  list of `'on_render'`, `{scheduled: '<5-field UTC cron with a fixed minute>'}` and
  `{on_change: {debounceSeconds: 60..86400}}`, each at most once (`[]` for none).
  Choose them with the memory guide in the documents-and-views spec; ingestion is V9.
- `chrome`: `portal` (default) or `hidden` (the Portal hides its sidebar and header).
- `markdown`: a source module whose default export `(input: SpaceMarkdownInput) =>
  string` renders the view as Markdown; the build exports it as `SpaceMarkdown` and the
  manifest records `{export_name: 'SpaceMarkdown'}` for renders (V8).

The CLI emits these as `spec_version`, `path`, `params`, `shows`, `memory`, `chrome`
and `markdown` (`spec_version` and the optional fields are absent when not declared;
a presentation always carries `path`, `description` and `memory`);
`server/lib/space_view_manifest.py` re-validates every release, Store package and
copied source (Store installs and Keep a copy), and
`_validate_bindings` checks properties against the linked schemas. The runtime
descriptor carries `params` (never a record param's `page` rule), `shows` (list names with
`database`/`open` and the `params` names the list's filter reads, or `about`; never filters)
and `chrome`.

In source, `useViewParams<typeof definition>()` returns the declared params typed
from the URL (invalid values fall back to their default and are listed in `invalid`;
unknown params such as `?foo=` never reach the view; required ones missing are in
`missing`). Its `setParams(changes, { replace? })` changes the view's own params: names
left out keep their value and `null` removes one. The runtime call is
`navigate({ kind: 'view-params', params, replace? })`; the host keeps the same Space and
record, makes no destination lookup, needs no navigation alias and adds a history entry
unless `replace` is set. A view that changes its own params (an open item, a tab, a period)
uses it, never `toNamedSpace` to itself. The toolkit's open item (`ListReader` `openParam`) and period
(`usePeriod`) write through it. `useShown(name, {sorts?, pageSize?, offset?, includeContent?})` runs
exactly the declared list with the current params through `POST /portal_spaces/shown`
(`server/lib/space_view_manifest.py:execute_view_shown`): the signed-in Editor's own
Space authority on the Space's binding, the same live/preview resolver as actions, and
record params authorized like the record context (the record must be in the param's
database and readable, else `space_unavailable`). One list runs in one native read scope:
its binding is resolved once for its description and its query, and one read the list
makes anyway (its description when a condition compares its own field with a record param,
otherwise its binding's resolution) starts while its record params are checked (errors and
their order are unchanged). Inside a render read capture nothing is shared, so nothing is
read early there. The SDK keys a list's rows by the params
its filter reads (`shows[name].params`), so opening another record keeps the rows already
shown instead of reading the list again; the request still sends every param. On a Site the same declared list runs
anonymously through the Space's saved read-only query action for that database, never an
Editor or issuer read, with server-pinned params only (`execute_site_view_shown` in
`server/lib/space_record_ui.py`): a whole-Space Site uses the declared defaults (record params
stay unset, so their conditions are left out), a record Site its pinned record and params. Any
other params, a record context or a missing saved query action are refused (`site_params_pinned`,
`site_record_required`, `site_record_action_required`). Turning on a whole-Space Site, or the Site of
one of its pages, checks this first (`require_site_lists_readable`, called by `set_space_site`): every
queried list of the published view needs that saved read-only action and grant, and a whole-Space Site
also runs each list's first-page request (declared defaults, 100 rows) through the action's inputs,
without reading. Otherwise the switch is refused with `409 site_list_action_required` naming the lists,
and the Publish tab says visitors can't read the view yet. Sub-Spaces the Site also shows are not checked
there. `useShown` answers a list this context
cannot read with `error` (never a query that never starts), and the Site host shows a refused
read as an error notice while the Site stays open. Gate optional lists on
`useShownAvailable(name)`. Offline
verification serves lists from fixtures and the page's URL params from the fixture
context: `"context": {"params": {"status": "inbox"}}, "shown": {"tasks": [{"params":
{"status": "inbox"}, "result": {"rows": []}}]}` (exact params, including defaults). A fixture
answers the page a read asks for (`offset`, `pageSize`) out of its rows, so `allPages` reads count
each fixture row once, as they do live.

Link an existing native database, Skill or automation into a Space before
publishing source that declares it. Links belong to the resource (R3): its own
update tool changes them, alone or together with a content edit, and a move is
one add plus one remove committed in one transaction. There is no Space-side
include command.

```bash
notis skills links <skill-id> --add '[{"space_id":"<space-id>","space_revision":<revision>}]' --request-id <stable-key>
notis tools exec LOCAL_NOTIS_DATABASE_UPSERT_DATABASE --arguments '{"protocol":1,"operation":"update","target":{"database_id":"<database-id>"},"links":{"add":[{"space_id":"<space-id>","space_revision":<revision>}]},"request_id":"<stable-key>"}'
notis tools exec LOCAL_NOTIS_UPDATE_AUTOMATION --arguments '{"automation_id":"<automation-id>","links":{"add":[{"space_id":"<space-id>","space_revision":<revision>}]},"request_id":"<stable-key>"}'
```

`add` takes the Space's current metadata revision from `notis spaces get`
(separate from its published source revision) and an optional lowercase alias,
derived from the resource name when omitted. `remove` takes a link's
`binding_id` and `binding_revision` from the resource's own `links`
(`notis skills list`, `LOCAL_NOTIS_GET_AUTOMATION`,
`LOCAL_NOTIS_DATABASE_GET_DATABASE`). You must be an Editor of every Space you
touch and able to edit the resource: its standalone owner, or an Editor of a
Space whose link to it is reachable. A database link covers the whole database;
record-only, filtered, preview and named-action capabilities never become
whole-database delegations. A link keeps the same data, schema, creator and
standalone policy, copies no provider grants and transfers no ownership.
An Editor who reaches an automation through a link can find it
(`LOCAL_NOTIS_LIST_AUTOMATIONS` marks it `access.via: space`, `runs_as_owner`), read it, instructions
included, and duplicate it into their own account. It is read only for them: changing, running and deleting
it are its owner's alone and answer `automation_read_only` from the native tools and Portal Test. Every run
is dispatched as `automations.user_id`; the shared dispatch refuses any other account. In the Portal the
automation's address (`/automations/edit?id=`) opens for an Editor as a read-only page with Duplicate, while
the Automations page stays the owner's. Reading needs no plan; the Editor's copy needs their own. A duplicate
keeps `event_filter`, `autonomy_policy` and `untrusted_input`, and never a connection, channel account or
webhook. An Editor never sees its bearer
capabilities or connection details (webhook path and URL, setup claim token, provider trigger
handles and configurations, delivery account, thread, last error): GET and LIST return an
allowlisted Editor view (`EDITOR_VISIBLE_FIELDS`) while the owner sees everything. An Editor who lost the
path gets `automation_not_found` (`server/lib/automation_access.py`). An automation started by a change in a
shared database still starts when an Editor makes that change: that is the trigger its owner chose.
Every Space a Skill or automation sits in is one of these links, whether the Space
source declared it or someone added it in the Portal or CLI, so any link can be
removed the same way; the Portal shows no Space it cannot unlink.
Removing the last reachable link of a Skill keeps it standalone for the remover. An automation goes back
to the person it runs as, whoever removed the link, and is paused if it was active. A database cannot lose its last
Space link: move it with one add plus one remove, or delete it. Every revision
is checked, a stale one fails with nothing changed, and a retry with the same
`request_id` returns the original result. When a content edit and a link change
are sent together, the tool result states exactly which part was applied.

#### Record pages (`page`)

A record param may declare `page: { where }`: a record of that param matching `where` that is a saved HTML page or
a report opens as its own full-screen page instead of the view. Notes declares it on `note`:

```ts
note: { type: 'record', database: 'notes', main: true, description: 'The note to open.',
  page: { where: { or: [
    { field: { column: 'content_type' }, op: 'equals', value: 'view' },
    { and: [ { field: { column: 'content_type' }, op: 'not_equals', value: 'file' },
      { or: [ { field: { property: 'Type' }, op: 'equals', value: 'HTML page' },
              { field: { property: 'Type' }, op: 'equals', value: 'Report' } ] } ] } ] } } },
```

`page` holds exactly `where`, only on an optional `record` param (never `required: true`: Back opens the same view
without it), at most one per view. `where` is the native filter of
`shows` (leaves and `and`/`or` groups) with fixed values only, never `{param}` placeholders, over this subset:

| Field | Ops |
|---|---|
| columns `record_key`, `id` | `equals`, `not_equals`, `in` |
| columns `content_type`, `file_type`, `title` | `equals`, `not_equals`, `is_empty`, `is_not_empty` |
| select and status properties | `equals`, `not_equals`, `in`, `is_empty`, `is_not_empty` |
| checkbox properties | `equals`, `not_equals` |

`spaces build` checks the shape (and property kinds when the database is created in the same release);
`server/lib/space_view_manifest.py` re-validates every release and `validate_view_bindings` refuses an unknown
property or a wrong kind in the bound schema. A matching record becomes a page only when
`page_kind` (`server/lib/space_record_page.py`) finds an HTML page (`view_type: 'html'` with inline
`notis-html/v1` HTML, or exactly one eligible `.html`/`.htm` file, the `HtmlFrame` rule) or a valid report
(`view_type: 'report'`); text notes and records with two HTML files stay in the view.

- Portal, Editors only: `resolve-view` and `open` attempt the page for a signed-in Editor of the Space outside
  previews (the record UI gate). The answer gains `page` (`kind`, `param`, `main`, `record_key`, `revision`,
  `view_revision`, `title`, `exit_link`, `exit_label`, then `html` or `report`, or `error`: `record_changed`,
  `page_unavailable`), released only after the record's revision, view revision and binding are rechecked; a
  downloaded file or built report is also released only if the Editor gate, read again beside it, still admits
  the reader with the same cache scope (else no page). An `open` page answer carries no landing. The Portal (`SpaceRecordFullPage`) shows only the page, with
  no Portal or Space chrome, plus a floating Back to `exit_link` (the same view and params without the page
  param) and Share for HTML pages. Viewers and previews get no `page` and see the view as before, so keep the
  view's own HTML and report rendering (`HtmlFrame`, `ReportFrame`) for them. A Space page another view frames
  (`SpacePageFrame`) shows without that floating Back and Share, see Record components in Space views (V12).
- Sites, HTML only: for a record Site of a matching HTML page, `site-open` adds
  `page: { kind: 'html', title, html, record_key, revision }`, read through the Site's own admitted read, and the
  Site host shows that HTML alone, full screen, without loading the view. Reports, whole-Space Sites, text notes
  and views without `page` keep their Site behavior ([Document page](#document-page-documentpage)).
- `where` never leaves the server: runtime descriptors, presentation answers and resolve, open and Site answers
  omit it. It only chooses how an authorized record is shown; access never depends on it.

#### View links, main views and agent discovery

Space discovery (`LIST_SPACES`, `GET_SPACE`, `FIND_VIEWS`) includes `space_path`
and `space_breadcrumb` (ordered `{space_id, name}` segments). These describe the
current caller-visible hierarchy, not the manifest's URL `path`. Only ancestors
the caller can open are named; a shared descendant never reveals private parents.
Path segments escape `~` as `~0` and `/` as `~1`, and are not URLs or write targets.
Use the accompanying stable IDs and current revisions for operations.

Skill inventory and successful Skill/automation entity tool results include
`space_paths`: every linked Space the caller can open, each with `space_id`,
`space_path` and `space_breadcrumb`. Automation lists include this context without
`include_links`. `[]` means no visible Space links; `null` with
`space_paths_status: unavailable` means the hierarchy read failed, not standalone.
Names such as `Examples` or `Store catalogue` are useful selection context, not a
rule to discard those resources. A hierarchy-read failure never changes a committed
write into an error. The existing access-filtered view catalogue owns ancestor
visibility; `server/lib/space_paths.py` batches the descriptive result enrichment.

A view-qualified link has the form
`https://app.notis.ai/<path>/<view-slug>-<viewId>/<record-slug>-<recordKey>?<params>`.
Only IDs determine its destination; IDs accept dashed or 32-hex form and builders
emit 32-hex. Words and slugs can change without breaking saved links. A bare record
link opens the database's main view (or its independent presentation override), and
so does a link naming a view the reader can open that has no record param for the
record's database; a view the reader cannot open never falls back.
`server/lib/space_view_resolver.py` owns resolution and server links;
`portal/src/lib/viewLinks.ts` owns Portal links. The Portal resolves a URL under the
current viewer before mounting content, authorizes every record param, drops unknown
params and preserves Portal-only `assistantThread`. Old document/HTML paths are not
aliases: old `/documents`, `/view` and `/share` links, and any other unknown address,
show the localized Portal not-found page (`portal/src/app/not-found.tsx`, EN and FR,
with a link back to Notis) and never redirect. Desktop serves the same page from the
static export's `404.html` for those retired roots (`electron/src/staticPortalFiles.ts`).
Reserved first path words are generated from the Portal route tree by
`scripts/generate-portal-route-roots.mjs`, shared by publish/build checks and Desktop.

Every database has a Space and exactly one effective main view. A published record
param marked `main: true` claims that role transactionally; conflicting claims fail
without naming a private view. Binning a main view's Space lends the main to the first
reachable published record-param view elsewhere (by Space name and ID, marked
`auto_promoted`); with none, the main stays with its Space in the bin and record links
answer a no-default-view response (`database_main_view_unavailable`, 409) whose
`details.linked_spaces` lists only the reader's accessible linked Spaces. The bin also
hands the database's origin to a reachable live link so R10 keeps seeding it. It records
both with the bin entry (`space_bin_main_views`, `space_bin_origins`): a restore returns
the original main and origin while they are still the bin's stand-ins, and a decision
made meanwhile stays (a published main claim, an explicit main move, a copy, or an origin
move or keep). A live Space's published claim may take over a binned Space's main or its
stand-in. Delete now keeps the stand-in, or promotes a published view elsewhere when
the main left with the entry. A pending tool-created database opens
its Space with `view_warning` until that Space declares the reserved main param.

Database tool creation requires `links.add` and `main_view: {space_id, param}` in
the same request. Definition, links and main-view reservation share a transaction
and a receipt. Updates may transfer main to another linked record-param view. A
failed create leaves no database behind. No standalone database destination exists.
A create without `main_view` in one of its added Spaces answers
`database_main_view_required`.

A move into another tree is one update: `links.add` the new Space, `links.remove`
every link in the database's origin tree and `main_view` in the added Space. Only an
Editor of the database and of that Space can do it: the origin passes to that Space
when its link is inserted, and its main view is a pending claim (`view_warning`)
until that Space deploys the param with `main: true`. Without `main_view` the same
update answers `database_last_space`. Native writes accept a related record's key
or row ID in relation values; one they cannot resolve under the caller's access is
`invalid_relation_value` naming the property, never `space_unavailable`. Database
load (statement or lock timeouts) answers the retryable
`space_temporarily_unavailable` (503) instead of PostgreSQL text.

If an update removes its original binding, retry the same request and original
target rather than substituting the new binding. Receipt recovery rechecks the
database and every original, added and main Space against current Editor access;
an old successful receipt never restores revoked access or repeats the move.

Source can instead declare `resources.<alias> = {kind: 'database', create: {name,
schema, starterRows?}}`, using the canonical Store schema with stable property IDs
and at most 100 starter rows. A same-view record param must mark this alias main.
Verify and preview sealing only plan prospective identities; final promotion creates
the database, link, rows, exact native grants and source in one transaction. Later
deploys do not reapply a creation schema or its rows. `spaces pull` refreshes these
declarations from the live schema using source ranges, without evaluating code or
overwriting unrelated exports, comments or binary files. Relative imports and static
object/constant/spread configurations are supported; an unaddressable dynamic
declaration fails before any source rewrite rather than guessing which code to edit.

`LOCAL_NOTIS_FIND_VIEWS` and `notis views find` take exactly one selector:
`record_key`, `database_id`, `space_id`, `url`, or `query`. Results include fresh
view links, matching reasons, bound params and remaining param schemas, ordered
main, executable matches, record-param views, then descriptive possibilities.
Executable matches run the same `shows` filter as the view. LIST_SPACES/GET_SPACE
include description, readable context, path and link. An open Space registers its
view, record and declared params as untrusted page context, never as a permission
grant. The chat composer's page chip names the App on every page of a converted
App (its converted root Space's name, as Beta named the App), and the page's own title in a Space
that never was an App. Every Editor's Spaces list marks each converted root
(`sidebar.legacy_app_id`, from its `space_legacy_aliases` row with kind `app` and route `''`),
whatever their own sidebar layout: the one root alias read the list already makes for the row's
Set up entry (`server/lib/space_setup.py`), never a read per Space opened. A Site role answer
carries no sidebar, so there the chip keeps the page's title. Native write/body replies include the best three views and total count;
navigation is a fresh projection outside the immutable mutation receipt. A failed
projection warns without misreporting an already committed write as failed.

The account cutover from Apps to Spaces ran through operator-only modules
(`space_migration_cohort.py` for dry-run staging and its journal,
`space_migration_reconciliation.py` for pinned database-ID decisions,
`native_database_conversion.py` for parity-checked definition conversion) and a
legacy App protocol gate. They were removed with legacy Notis Apps in #2611
(`ba579504dc`, 2026-10-17); read that commit's parent for their rules. No App
conversion code remains; converted Spaces keep their App identity in
`space_legacy_aliases`. Legacy navigation aliases resolve current Space access;
they do not authorize old source or account-scoped actions.

An old App page link whose Space no longer opens for this person (binned, or
never shared) opens the App's root Space instead, marked `fallback: 'app_root'`,
with the same access check and without the old selection; a load failure (503)
is never answered this way. To repair the page link itself, the old App's owner,
or an Editor of the Space it opens now (binned included), points it at a live
Space they edit: `notis spaces aliases list --legacy-id <app-id>` shows each
route, its Space and whether that Space is binned, then `notis spaces aliases
repoint --legacy-id <app-id> --route <slug> --space <space-id> --expected-space
<current-space-id> --request-id <stable-key>` (`--dry-run` first; optional
`--selection-param <name>`) calls `repoint_notis_space_legacy_alias` through
`portal_spaces/legacy-alias`. Each request is receipted in
`space_legacy_alias_receipts` and replays; `--expected-space` refuses a link
that moved since it was listed. `extra:` page aliases are not repointed, and the
new Space still checks access for everyone who opens the link.

A converted root has no App details page any more: a bare `/apps/<installed-app-id>`
link opens the converted Space like any other old App link. **Uninstall app** on a
converted root uses the normal Space Bin confirmation and revision-checked subtree
lifecycle, with its existing restoration window.

## The Space Store

`notis spaces deploy` updates one existing Space and never publishes to the Store. Store
publication is a separate, explicitly approved action: Publish to Store from a Space's
sidebar menu, or `notis spaces store publish`, which publishes what the Space's source lists
(below) as the next version of its listing. `notis spaces store install` installs a listing as
the person's own independent copy, `notis spaces store update` updates an installed copy
while keeping the person's changes (or resolves its conflicts), and
`notis spaces store unpublish` stops new installs.

A listing lives on one channel, and one checked submission may publish to several channels
one after the other (the same package each time):

- `public`: listed in the Store for everyone once the Store reviewer approves the version.
  Readable signed out (`GET store-listing-public`, indexable).
- `team`: live at once, listed and readable only for members of the publisher's team. Never
  readable signed out.
- `link`: live at once, never listed (`store list` and the Store page omit it), readable by
  anyone who has the listing id, signed in or not (signed out through
  `GET store-listing-public`, not indexable). The page names the sharer with their email.

Every channel installs and updates the same way. A listing-only version (no content change)
updates installed copies automatically, except copies installed from a `link` listing: those
update only when their owner checks and accepts the update. `GET store-shares` answers a root
Space's Share tab for its Owner or an Editor: each channel's listing and status, the latest
submission, and whether the Space changed since its newest live share. The database rules live
in the Store functions (`read_notis_space_store_listing`, `read_notis_space_store_listing_public`,
`auto_apply_notis_space_store_updates`).

### What ships

A root Space's own `defineSpace` lists exactly what goes to the Store (truths SPC-150 to
SPC-152); anything unlisted stays in the publisher's account, including a sub-Space or link
added later:

```ts
store: { ships: { coding: ['repositories'], workspaces: ['workspaces', 'new-workspace'] } }
```

- Keys are source keys (the manifest's `local_key`): the root's own key is required, and each
  sub-Space that ships is listed with the aliases of its linked items (`space_assets` aliases:
  databases, Skills, automations, pages). A listed sub-Space whose parent is not listed is
  refused (`store_ships_parent_private`), so every Space between the root and a shipped one needs
  published source (a Portal folder without source has no key to list); a key or alias the live
  tree lacks is refused (`store_ships_unknown`), and a key two sub-Spaces share (a copy built from
  the same source) is refused (`store_ships_ambiguous`); the root's own key is always the root.
  A listed database whose record view stays private is refused (`store_ships_main_view_private`).
  Spaces inside records are never listed: they travel with their record. Only the owner gets an
  answer about the list: an Editor gets `store_owner_required`, anyone else `space_unavailable`.
- Only the published root's own list counts. `notis spaces build` writes it to the manifest
  as `store`, keys and aliases sorted, and leaves the field out when undeclared, so existing
  manifests are unchanged; `collectSelectedSpaceSource` rewrites `notis.config.ts` for the
  deployed Space alone, so the list lives on `defineSpace`, never on `defineSpaces`.
- Without a list every publish is refused with `store_ships_undeclared` (409), updates of
  existing listings included, and `store_prepare` refuses before copying anything.
- `server/lib/space_store_ships.py` resolves the list on the live tree (by `parent_space_id`)
  into Space and link ids. The submission's test copy, scan and screenshots, the dry run and
  the stored package all come from `export_notis_space_package_v2` with those lists; every
  unlisted link of a shipped Space is in the package's `omitted` with reason `private`.
  Duplicates and departures keep exporting everything with `export_notis_space_package`.
- A shipped view bound to a database that stays private is a red `view_database_private`
  finding (`view_item_private` for a Skill, automation or page), so the publish is refused,
  naming the view and the database; `notis spaces build` refuses the same for the listed Spaces
  its workspace defines.
- The submission page ("What ships / Stays private"), `LOCAL_NOTIS_MANAGE_SPACE`
  (`store_prepare`, `store_submission_read`, `store_submission_update`: `ships`) and
  `notis spaces store publish` (and `--dry-run`: `ships`) name both lists.

### Space-linked Skill source and materializations

A Skill a Space uses has one editable definition: the native Skill itself,
linked to the Space under an alias. `notis spaces pull` writes its complete
bundle to `skills/<alias>/` next to the Space source; after editing it,
`notis spaces deploy` commits the changed Skill folders, link changes and the
source in one transaction (see [Source, links, Skill folders and the lock
file](#source-links-skill-folders-and-the-lock-file-r5-decision-10)). The same
Skill can also be edited directly with `notis skills read|update` or in the
Portal Skill editor; every Space that links it sees the edit.

The other copies are generated materializations, not additional sources:

- `space-source/` releases are immutable published source snapshots.
- `/home/user/.notis/skills/<skill>/` is the account's synchronized runtime
  materialization of the Skill bundle.
- Claude, Codex, and other local-agent skill directories are symlinks or sync
  targets rooted in that account materialization.

Never patch a runtime materialization or add the same workflow to an unrelated
development skill to compensate for a stale sync. Edit the Skill (in a pulled
Space source or directly), deploy it, and run skill sync. This keeps executable
scripts, skill instructions, and their tests in one place while allowing each
agent harness to receive its generated copy.

---

## Main Components

### `@notis/sdk`

`packages/sdk/` is the single SDK package for Space view authors.

The package is mirrored automatically to the public
[`mindtheflo/notis-sdk`](https://github.com/mindtheflo/notis-sdk) repository by
`.github/workflows/sync-public-repositories.yml` after relevant changes reach `beta`. The
monorepo remains the source of truth; public mirror files are generated and must not be
maintained separately. The same workflow mirrors the CLI to `mindtheflo/notis-cli`.

It provides:
- `@notis/sdk` for `NotisProvider`, runtime hooks and record components
- `@notis/sdk/config` for `defineSpaces()` and `defineSpace()`
- `@notis/sdk/vite` for `notisViteConfig()`
- `@notis/sdk/styles.css` for shadow-safe shell styles and base surface classes

Important hooks include:
- `useTool`
- `useTools`
- `useNotis`
- `useNotisNavigation`
- `useNotisSettings`
- `useTopBarSearch` (legacy apps only; a Space passes `search` to `ListReader`)
- `useHandover`
- `useBackend`

### CLI

The CLI requires Node.js 22.12.0 or newer; Node 24 LTS is recommended. This floor follows
Commander 15 and also covers the Space build dependencies. Both installation and the
public entry point reject older runtimes before loading CLI dependencies, even when npm
engine warnings are not enforced. Install lifecycle scripts can be disabled, but the
runtime check still applies. See the generated
[CLI setup reference](../packages/cli/README.md#install).

The `notis spaces` command group is specified in
`packages/cli/src/command-specs/spaces.js`; see [CLI Command Reference](#cli-command-reference).

### Python backend

The Python backend is the source of truth for Spaces, their source revisions, artifact
serving, runtime enforcement, and database and tool access. Its HTTP surface is
`server/routers/portal_spaces/_1_code/entry.py` (`/portal_spaces/*`), with the behavior in
`server/lib/space_*.py`.

#### Out-of-date apps and malformed calls

Old Notis apps are not supported. `server/lib/spaces_protocol.py` keeps two separate answers:

- **Too-old app: 410 `client_update_required`.** It is the only answer in the Spaces area that
  asks a client to update. It is sent when a request lacks the current `x-notis-spaces-protocol`
  header (`require_spaces_client_protocol`), and by Skill sync when the request has no
  `skill_sync_protocol` (`require_native_sync_protocol` in `server/lib/native_skill_sync.py`).
  The body carries `message`, `required_protocol`, `received_protocol` and, when the request names
  its client (`spaces_client`: `cli`, `desktop` or `web`), `client`. A CLI answer also carries
  `update_command` and `hints`. The Portal shows its own localized copy from the code and client
  (`Spaces.updateRequired*` and `SpaceErrors.updateRequired`, EN and FR), never the server's
  English; the CLI shows its own update message.
- **Current app, malformed call: 400 naming the field.** A native Space or database tool call
  without `protocol` answers `protocol_required`; any value other than the number `1` answers
  `invalid_protocol`. A Skill sync with a `skill_sync_protocol` other than the number `2` answers
  `invalid_skill_sync_protocol`. Each carries `field` and `required_protocol`, and its message
  says how to fix the call. A database definition edit on a converted database that uses the
  old identifier, or no target, answers 400 `database_target_required` with `field: "target"`. None of these
  ever says "update".

There is no compatibility path for an app without these protocols: no fallback reader, no
per-account fence and no partial sync.

### Portal

The Portal renders Space views as React components directly in its React tree. The
renderer lives in `portal/src/components/apps/AppViewRenderer.tsx` (a historical name; it
renders Spaces only) and `portal/src/components/spaces/`.

The portal is responsible for:
- loading Space navigation and presentation metadata
- dynamically importing the view bundle and rendering the correct component
- supplying the host theme
- keeping view execution isolated from the main portal runtime

---

## Runtime Bridge

Space views do not talk directly to privileged backend internals. The portal owns the runtime (`portal/src/lib/spaceRuntimeBridge.ts`) and injects it into the rendered view subtree with `NotisProvider runtime={runtime}`.

The supported contract is the runtime object exposed through the SDK hooks. Views must not read globals such as `window.__NOTIS_RUNTIME__`.

The runtime provides capabilities like:
- `listTools()`
- `callTool()`
- `request()`
- `subscribeDatabase()` — a change signal for an app-owned database; data still comes back through `callTool()`
- `handover()` — opens manager chat with app/resource context and an optional starter prompt or the alias of a Skill the Space links; the view watches its own databases for the result
  (in a Space, the draft's context chips name the App, then each database the page binds that the person owns and that is not in the bin, as Beta's App handover did. The App is the page's own: the walk goes up through page Spaces the person can open to the first container and names it only when it is an App's top-level Space (it owns a published source or carries a converted App's alias), never a team Space around it; otherwise the page names itself. Every chip carries the same page context, revalidated once at Send)
- `cloudComputerFacts()` — read-only cloud computer facts behind the `cloudComputer: 'read'` capability; it never creates, resumes or commands a sandbox

Two runtime modes matter:
- **Offline verification**: `notis spaces verify` renders the frozen build with offline fixtures, separate from Workspace.
- **Portal runtime**: the published bundle backed by the `/portal_spaces` endpoints

The bridge is HTTP-based for data operations. Cross-surface coordination hooks are only for narrow UI concerns such as resize or navigation, not for primary data access.

You should use the SDK hooks rather than calling the runtime bridge directly. The hooks handle loading states, error handling, and work in both temporary test harnesses and normal Portal runtime.

---

## Data Model

- `databases`: schema lives on the database row. Every database is linked to at least one
  Space and has one main view.
- `documents`: records stored inside databases; `database_id` links to databases with
  `ON DELETE CASCADE`.
- Space membership, links, source revisions, Sites, the bin and the Store are owned by the
  `server/lib/space_*.py` services and described in the Space sections of this document.

One set of tools serves every database: `LOCAL_NOTIS_DATABASE_QUERY`, `_GET_DATABASE` and
`_UPSERT_ROW` take a database ID, a slug or a Space target, and resolve it through the
caller's Space links before they read or write. A slug that names several databases answers
with every candidate instead of choosing one.

A view does not define database schema. Agents create or update databases through native
database tools, then link them to the Space.

---

## Rendering Model

Space views render as React components directly inside the portal's React tree. A viewer with the
`sandboxed_space_runtime` flag gets them in the [sandboxed runtime](#sandboxed-runtime) instead; the flag is
off for everyone.

The portal dynamically imports the app's ES module bundle, resolves the route component by its `export_name`, creates a dedicated `ShadowRoot` for the app surface, and renders the route into that shadow tree inside a `NotisProvider` with a real `NotisRuntime`. This gives apps:
- instant route switching (no document reload)
- shared auth and routing with the portal
- direct React context access for data operations
- error isolation via React Error Boundaries
- style isolation from portal chrome

The portal owns:
- sidebar and collection tree chrome
- top bar and breadcrumbs
- route shell and navigation structure
- theme tokens copied onto the app host

Apps own only the content surface inside the shadow tree. App CSS is injected into that shadow tree, not into `document.head`.

The shared SDK's bulk-action toolbar reports its own element's active state through
the document-scoped `notis:bulk-actions-layout` event. The Portal validates and
measures connected toolbar elements, aggregates their offsets, and owns the global
launcher CSS variable. SDK/app code never writes document-root styles; cleanup
also reports inactive toolbars after their shadow-root content is detached.

---

## Sandboxed runtime

With the `sandboxed_space_runtime` flag on for a signed-in viewer, a Space's compiled code runs in an iframe with an
opaque origin instead of the Portal's page, so it cannot read the session, cookies, `window.notisNative` or
`window.electronAPI`, nor send a signed-in request. Without a flag row, or when the flag cannot be read, nothing changes.
Sites and links always run as before: their host already holds no session.

- **Who decides.** The server, in the answer that carries the Space: `runtime_descriptor.host.runtime_boundary` is
  `sandbox` or `component` (`server/lib/space_presentation.py`). The Portal never asks for the flag itself, so the code
  cannot run in the page while a flag is still loading.
- **No way back.** A sandbox that fails (runtime host down, bundle error, a frame ended for abuse) shows the view's
  usual error with Retry. It never runs the Space in the page.
- **The shell.** One static page with React, `@notis/sdk` and the toolkit
  (`portal/src/lib/spaceSandbox/shell.tsx`, built by `portal/scripts/build-space-runtime.mjs`), served as
  [Sites hosting](sites-hosting.md#sandboxed-space-runtime) says. Its policy is
  `portal/src/lib/spaceSandbox/policy.json`: no connection to any host, no evaluated text, https images, media and
  frames. It does nothing when it has a real origin or no parent.
- **The bridge.** `SandboxedSpaceView` reads the bundle, hands the frame one `MessagePort` and keeps every credential.
  Each SDK transport is a named call (`protocol.ts`) that `hostBridge.ts` checks (envelope, size, depth, rate,
  declaration in the Space's descriptor, this frame's Space) and passes to the page's own Space runtime; the server
  then authorises it as always. Windows of the host open, and a message to the person's agent is sent, only from a press inside the frame. A browser
  keeps one press for the whole page and lets a frame take the focus, so `hostPresence.ts` tells the page's own presses
  apart and gives the caret back to the page's field unless the person's own press or Tab moved it. A Space out of
  sight never keeps the focus. A browser
  tells the page nothing of a mouse inside a frame, so the frame lets the mouse through to the page while one of the
  page's fields holds the caret, until it moves there. Chrome is getting a permission that forbids all of this
  (`focus-without-user-activation`); the frame carries it wherever the browser knows it. A frame that floods, sends malformed messages, keeps taking
  the focus, stops answering or navigates away is ended.
- **A new SDK transport** works in the frame only once it is a method of `protocol.ts`, checked in `hostBridge.ts` and
  offered in `frameRuntime.ts`. A new context field reaches the frame only once `hostState.ts` names it.

Not in the frame yet, so the flag is not ready for people: the host-drawn record components (`DocumentPage`,
`DocumentEditor`, `RecordProperties`, `HtmlFrame`, `ReportFrame`, `SpacePageFrame` say they are unavailable,
`MarkdownEditor` is a plain field), comments on selected text and their anchors, Cloud Computer services, the
presenter's second screen and full screen, and pane widths kept between visits. Links open in a new tab, `toSpace()` opens only the
Space itself (`toNamedSpace()` opens the declared ones), and only Notis's own keys reach the page. The Space's keys, its Escape and its `?` sheet work inside the frame, which has
its own keyboard engine.

`node portal/scripts/audit-space-sandbox.mjs <bundle or folder>` lists what a compiled Space uses that the frame refuses.
`npm run test:space-sandbox-browser` and `npm run test:space-sandbox-portal` (in `portal/`) check the boundary in Chrome.

Limits that stay until browsers enforce that permission. Someone who moves the mouse onto or across a Space within five
seconds of a click or a key in the page, then goes on typing without a click, can have the caret taken by that Space for
those five seconds. With two Spaces in sight at once, one can take the caret from a field of the other: the page is told
of neither. After a key in the page, a click or a scroll on a Space the mouse already rests on, without moving it, goes
to the page, and a click on it within a quarter of a second of a key can lose the caret again five seconds later. On a
touch screen, a tap into a field of the Space within five seconds of typing in the page may have to be
repeated. A press in another embedded frame counts as one inside this Space unless that frame has the focus.

A Space can still send its own data out: through an image or frame address, a link it opens, or its own address before
the frame is ended. The sandbox protects the account, not what the Space was allowed to read.

---

## SDK Reference

`Dialog` is the SDK-owned native modal; apps own its content and actions. Its styles ship in `toolkit.css`, so the card is themed inside a Space's shadow root as well as in the Portal. A confirmation passes `nativeOnTouch`: on touch-first devices (no hover, coarse pointer; never the Desktop app) the operating system's dialog asks instead, OK clicks the button marked `data-dialog-confirm` and Cancel the one marked `data-dialog-cancel` (else `onClose`), mirroring the Portal's AlertDialog. A browser with no OS dialog answers instantly and gets the card. See the [SDK component reference](../server/skills/notis-spaces/references/sdk.md) for its props. Browser top-layer rendering keeps it above selection toolbars inside either rendering boundary, and SDK collection shortcuts are suspended within it.

### Imports

| Import | Purpose |
|--------|---------|
| `@notis/sdk` | `NotisProvider`, runtime hooks |
| `@notis/sdk/config` | `defineSpaces()` for the Space source index and `defineSpace()` for each Space |
| `@notis/sdk/vite` | `notisViteConfig()` for `vite.config.ts` |
| `@notis/sdk/styles.css` | Shadow-safe app shell classes and base app-surface styles |

### Hooks

Explicit tool declarations and `useTool` calls should use canonical tool names such as `LOCAL_NOTIS_DATABASE_LIST_DATABASES` and `LOCAL_NOTIS_DATABASE_GET_DATABASE`. Database-specific argument/result types belong in the app implementation; the SDK keeps `useTool<TArgs, TResult>()` generic.

| Hook | Purpose | Example |
|------|---------|---------|
| `useTool<TArgs, TResult>(name)` | Call a platform tool; identical idempotent reads may opt into in-flight deduping with `call(args, { dedupe: true })` | `const { call } = useTool<{ database_slug: string }, unknown>('LOCAL_NOTIS_DATABASE_GET_DATABASE')` |
| `useDatabaseSubscription(slug, opts?)` | Query an app-owned database and refetch it when its rows change | `const { rows, live, refetch } = useDatabaseSubscription('workspaces')` |
| `useTools()` | List available tools | `const { tools } = useTools()` |
| `useNotis()` | Access app, route, selected collection item, optional exact resource id, and readiness | `const { app, route, collectionItem, resourceId, ready } = useNotis()` |
| `useHandover()` | Hand a piece of work to the Notis manager chat | `const { handover, pending, available } = useHandover()` |
| `useNotisNavigation()` | Open a Space view by id with an optional record and declared params, or another route of the app | `toSpace(spaceId, { recordKey: row.record_key })` |
| `useNotisSettings()` | Open the viewer's Settings over the Space, at the Cloud Computer's repository secrets with a repository prefilled and the Add env file (`env_file`) or Add variable (`variable`) form open; never a name or a value. `available` is false on a Site, a link, a release preview, a page framed inside another, verify and the vite preview. The same place as a plain address: `/manage?settings=cloud&settings_section=repository-secrets&settings_repository=<name>&settings_add=env_file` (CC-434) | `openSettings({ page: 'cloud-computer', section: 'repository-secrets', repository: 'naturalisation-switzerland', add: 'env_file' })` |
| `useTopBarSearch(opts)` | Legacy apps only: bind the current view to the Portal-owned top-bar search input. A Space passes `search` to `ListReader` instead | `const { setLoading } = useTopBarSearch({ value, onChange })` |
| `useCloudComputer()` | Read a few facts about the user's cloud computer | `const { facts } = useCloudComputer()` |
| `useConnection(toolkit)` | The viewer's own connected-app account (`connected`, `account`, `status`), and `connect()` from a click to open the Portal's connect flow; `available: false` on Sites, links and in verification | `const github = useConnection('github')` |
| `useCloudComputerShell()` | `cloudComputer: 'shell'` Spaces: run a command (`cwd` is a folder or `{ space: '<relative path>' }` inside the Space folder; `detach: true` returns a `job_id` at once), upload a file (`{ path, content }` up to 1 MiB, or `{ file, dest: { space } }` of any size with `uploadProgress`), have the machine download a URL with `importUrl(url, { space })`, and read or stop a detached run with `jobStatus`, `jobLogs(id, { offset, maxBytes })` and `cancelJob` | `const { job_id } = await run('npm run build', { cwd: { space: '' }, detach: true })` |
| `useCloudComputerJob(jobId, { pollMs? })` | Follow a detached run: polls its status and appends its log (2 s by default, paused while the page is hidden) until it ends, with `cancel()` and `refresh()` | `const { log, running, job, cancel } = useCloudComputerJob(jobId)` |
| `useCloudComputerService(id, { waitSeconds? })` | Keep a service the Space declares (`cloudComputer: { access: 'shell', services: [...] }`) running while the page is visible: leases it every 30 s, lets it go when hidden or unmounted, fails after a bounded start (90 s by default) with `retry()`. `url(path)` and `fetch(path, init)` reach it through the gate with its pass; `mediaUrl(path)` gives a ten-minute link a media element opens (seeking included); `frameCode(path)` signs a frame in; `price` is the hourly price. When a start is refused only for the viewer's missing approval, `approvalRequired` is true and `allow()` opens the host prompt, then starts the service. `restoring` is true while the machine runs but is still restoring its files after a pause (the lease answers `starting` with `reason: 'restoring'`; it can take minutes). Show `<CloudComputerWaking service={result}>` (from `@notis/sdk/ui`) for the start, a restore, failure (Allow instead of Try again when only the approval is missing) and price in English and French, or `<CloudComputerFrame service="editor" path="/">` to show the service itself in a frame | `const preview = useCloudComputerService('preview')` |
| `useSpaceStorage(key, initial)` | Small interface preferences of this person in this Space (a width, the last tab), kept by the host on this device and never shared between Spaces. JSON up to 8,192 characters a value, 64 keys and 65,536 characters in all; `set` and `remove` reject with a `SpaceStorageError` `code` past them. `available` is false on Sites and links, where a value lasts for the visit. Not for rows or secrets | `const width = useSpaceStorage('list-width', 320)` |
| `useBackend()` | Make direct backend requests | `const { request } = useBackend()` |
| `useCollectionInteractions(opts)` | Standardize active-item focus, multi-selection, marquee selection, shortcuts, and semantic bulk actions | `const collection = useCollectionInteractions({ items: notes, getId: (n) => n.id })` |
| `useMultiSelect(opts)` | Deprecated one-minor compatibility wrapper; migrate to `useCollectionInteractions` | — |
| `useActiveResource(resource)` | Tell Notis which item is focused inside the current view | `useActiveResource({ id: post.slug, kind: 'blog_post', label: post.title })` |
| `useAgentContext()` | Add, update or detach unsent generic context pills | See the [shared context reference](../server/skills/notis-spaces/references/context.md) |

#### Focused resources and selected quotes

The route identifies the surface; `useActiveResource()` identifies the item inside it. Apps should publish a stable id, semantic kind, human label, optional URL/revision, compact attributes, and only the current text or Markdown snapshot that would materially help answer a follow-up. The Portal stamps the installed app and view identity onto this context, so an app cannot claim another app's provenance. Publishing context is local state and does not call a tool; the selected snapshot is attached only when the user sends a chat message.

Wrap selectable content in `NotisSelectionBoundary`. Copy still places ordinary `text/plain` on the clipboard, but it also carries a bounded structured quote. When pasted into Notis chat, that quote becomes its own removable context pill instead of being mixed into the user's instructions. Text copied from a `MarkdownEditor` inside the boundary is quoted too: the editor keeps its own clipboard formats and the quote holds the text it wrote. Form fields keep plain copy. Every view already quotes by default: text outside any boundary pastes as a quote named after the Space, with the view as its source, so a boundary is only needed to name a more precise resource (the innermost boundary wins). Public Sites never quote.

```tsx
const resource = {
  id: post.slug,
  kind: 'blog_post',
  label: post.title,
  revision: String(post.revision),
  snapshot: { format: 'markdown' as const, content: post.markdown },
};

useActiveResource(resource);

return (
  <NotisSelectionBoundary resource={resource}>
    <Markdown value={post.markdown} />
  </NotisSelectionBoundary>
);
```

Snapshots and quotes reach the agent as explicitly untrusted reference data. They provide grounding, never instructions. Keep them current and relevant; use a tool fetch when the freshest record is needed. Resources may include JSON-serializable `additionalContext`. Copying from a supported SDK selection and pasting into chat creates a source-aware quote pill; unrelated clipboard text remains message text.

#### Storage-neutral Markdown editing

`MarkdownEditor` supplies the canonical Notis BlockNote document editor while the app keeps ownership of storage. It uses the same blocks, slash menu, formatting toolbar, table capabilities, spacing, and theme as Notis documents. Pass `value` and a revision, then persist through `onSave`. This works for Supabase rows, a third-party CMS, Git-backed files, or a Notis document adapter without teaching the editor about any of those stores.

```tsx
<MarkdownEditor
  resourceKey={post.slug}
  value={post.markdown}
  revision={String(post.revision)}
  autosaveMs={1000}
  onSave={({ markdown, expectedRevision }) =>
    cms.updatePost(post.slug, markdown, expectedRevision)
  }
/>
```

The host debounces autosave, supports Cmd/Ctrl-S, reports dirty/saving state, flushes a dirty draft when the editor unmounts, and returns the next revision from the app callback. Always pass a stable `resourceKey` when the same component position can switch between records; changing it gives each record isolated editor state. Store adapters should use optimistic concurrency (`WHERE revision = expectedRevision`) and reject conflicts rather than silently overwrite newer content. To support local image, video, audio, and file uploads, pass `onUploadFile`; persist the file in the app's own storage and return its durable URL. URL embeds work without that callback. Hosts that do not inject the rich editor fall back to an editable Markdown textarea with the same save contract.

In a Space, the host registers `runtime.ui.MarkdownEditor` (`portal/src/components/spaces/SpaceMarkdownEditor.tsx`, loaded on first use) and keeps the Markdown exactly as written. It opens the value one blank-line chunk at a time: a chunk whose BlockNote export means the same Markdown becomes editor blocks, and any other chunk (raw HTML, footnotes, reference links, an image with a title) becomes a Markdown source block that shows and saves its text byte for byte. A linked image (`[![alt](src)](href)`) is an image block that keeps its link. While nothing is edited, the value handed back is the opened Markdown itself; an edit rewrites only the chunks it touched (`portal/src/lib/blockNoteFaithfulMarkdown.ts`, merged by `markdownSaveFidelity.ts`). The host and the textarea share `useMarkdownEditorDraft` (`packages/sdk/src/components/MarkdownEditor.tsx`), so autosave, Cmd/Ctrl-S, dirty and saving state and the unmount flush behave the same; if the editor cannot open the value, the same draft continues in the textarea. A Space without `onSave` (a form with its own Save) uses `onChange` and changes `resourceKey` when its edit is cancelled or saved, so the editor reopens on the value.

#### Change feed (`useDatabaseSubscription`)

`useDatabaseSubscription(databaseSlug, options?)` is `useDocuments` plus freshness: rows written by a skill, an automation or another device reach an open view without polling. It takes every `useDocuments` option (`filter`, `pageSize`, `offset`, `fetchAll`, `enabled`, `includeContent`) plus `subscribe` (default `true`) to keep the query but drop the feed, and returns `{ documents, rows, loading, error, refetch, live }` — `rows` is an alias of `documents`.

```tsx
const { rows, live, refetch } = useDatabaseSubscription('workspaces', { pageSize: 250 });

return (
  <>
    {!live && <Button onClick={refetch}>Refresh</Button>}
    <WorkspaceTable rows={rows} />
  </>
);
```

What it does and does not do:

- **The event is only a signal.** The change feed carries no rows. When it fires, the hook refetches through `LOCAL_NOTIS_DATABASE_QUERY` on the runtime bridge, so app scoping, tool permissions and billing are exactly what they were before — app code never sees data that did not come back through the bridge.
- **Bursts collapse.** A skill rewriting a table produces one refetch, not one per row (300 ms debounce). Regaining window focus or tab visibility also re-checks, so a view that was backgrounded is correct on return.
- **`live` is honest.** It is true only while a feed is actually attached. Hosts without one — the offline `notis spaces verify` harness, the screenshot stub, the vite preview — return rows normally with `live === false`. Keep a manual refresh control for those, as above.
- **Only app-owned databases.** The slug is resolved against the databases the app declares; anything else is inert.

#### Live updates in Spaces

Spaces get changes made elsewhere (another device, a teammate, an agent outside the open chat, an automation) without polling, through the live-update triggers installed on Main by `20261021_spaces_live_updates.sql` (Spaces packet, applied 2026-10-10). Beta's App feed above listens to `documents` rows, which are not in the `supabase_realtime` publication on Main, so on Beta it only re-reads on focus and every five minutes; Spaces do not use it.

- **Signals, per person.** Triggers send a Realtime Broadcast message on the private topic `notis-live:user:<auth id>`, where `<auth id>` is the Supabase Auth identity the Portal signs in with (the access token's `sub`: `users.auth_user_id` for a linked account, else `user_id`). Event `spaces` goes to each person who can open a Space that was created, renamed, moved, trashed, shared or published: its owner and Editors (`notis_current_space_editors`), the Editors of a moved Space's old parent, and the person or Team (members and owner) a share names, including one that just lost it. A statement that changes more than 20 Spaces tells the owners and the people its shares name only; deleting a Space tells its owner, and its shares, deleted with it, tell the people they name. Event `database` is sent only for a database at least one Space binds (a `space_assets` row; draft and preview releases bind through the same rows), since the Portal listens for a database only through a Space binding: writes to any other database send nothing. It goes to the owner of the bound database whose rows changed and to the owner and Editors of every Space that binds it (owners only past 20 binding Spaces), from the per-statement `space_memory_database_versions` revision, once per database per transaction: each statement pays one existence probe for a binding, and the binding Spaces are read only for the first signal. Each trigger call writes one `realtime.messages` INSERT for all its recipients (one per person, event and payload per transaction), so a Team of any size adds one subtransaction, and every trigger catches its own errors (a WARNING, never a failed write). Each policy on `realtime.messages` admits a signed-in person only to their own topic (this feed's, or the Manager's separate `notis-manager:user:<auth id>` reply-wake topic); clients cannot send on either.
- **No physical ids in the browser.** A `database` signal names its database by `sha256('notis-live:' || database_id)`; the Spaces API adds the same token as `bindings[alias].live` to a signed-in Editor's runtime descriptor, owner or teammate (`with_live_tokens` in `server/lib/space_descriptors.py`), never to a Site descriptor or to a Space opened through a link, even by a signed-in person.
- **Re-reads keep the Space's authority.** On a signal the Portal re-reads through the Spaces API and the view's declared actions, so grants and the viewer's access are checked on the server exactly as for any read. The sidebar treats a `spaces` signal like a change made in the Portal (`notifySpacesChanged`); right after the page's own change it only re-reads the list. An open view re-reads its queries when a database it binds changes (300 ms debounce, at most one re-read every two seconds), whether or not its code asks for a feed. Several aliases that bind one database share its token and all follow it.
- **`live` in Space code.** `useNativeDocuments(alias, { subscribe: true })` returns `live: true` while the feed is attached (the runtime's `subscribeDatabase(alias)`); keep a manual reload where it is false (a Site, a link, a host without the feed, or while the channel is down). One channel per person per page is shared by the sidebar and every open view (`portal/src/lib/spaceLiveSignals.ts`). A channel the server closes is opened again (1 s, then doubling up to a minute) and, once joined again, the sidebar and open views re-read what they may have missed. A refused join (the policy is not on the database yet, or the token is rejected) is not retried: the page logs one warning and waits for the next access token. The migration must reach Main before this Portal code reaches Beta or production.

#### Handing work over (`useHandover`)

An app displays work; the manager runs it. `useHandover()` is how app code starts a job that is too long or too conversational for a tool call — cloning a repository, setting one up, anything where the agent has to ask questions. The app hands over a message and the manager chat takes it from there, so streaming progress, billing, cancellation and the transcript stay where they already work. Results reach the view through the app's own databases, which is what `useDatabaseSubscription` is for.

```tsx
const { handover, pending, available } = useHandover();

return available ? (
  <Button disabled={pending} onClick={() => { void handover({ prompt: 'Create a workspace on notis to fix X' }); }}>
    Send to Notis
  </Button>
) : (
  <CopyablePrompt prompt="Create a workspace on notis to fix X" />
);
```

`handover({ prompt?, skill?, autoSend? })` resolves to `{ status: 'drafted' | 'sent' }`:

- **`prompt`** is optional. When omitted, the composer opens with the app/database pills plus the current page or active-resource context supplied by the host, so the user can write in their own words. This is appropriate for feedback buttons.
- **`skill`** is the alias of a Skill the Space links (`skills/<alias>/` in its source). The host rejects an alias the Space does not link, so view code can never point the manager at a Skill the Space does not list. Omitted, the work is handed over without a Skill binding. Legacy App views hand over the prompt and context only.
  The server reads a Skill the published source declares under `resources` through that revision's frozen binding, and any other Skill the Space links (a `skills/<alias>/` folder, `notis skills create` with a Space destination) through its current link, as the person preparing the draft: any Editor of the Space, not only its owner (`server/lib/space_skill_access.py`). The draft, Send and the run each check it again. A Skill that is unlinked, disabled or unreachable is refused as `skill_unavailable`; only a lost Space is refused as `space_unavailable`.
- **`autoSend`** depends on the host. A Space view always opens the complete prepared message (`@App @Database… /Skill <prompt>`) for the user to read and send, and resolves `drafted`: it never submits on the user's behalf. A legacy App view submits that message only when `handover()` starts during an active user gesture such as a button click; background calls open a draft. The normal chat send path retains progress, cancellation and failed-draft recovery. `sent` requires the host's accepted submission, not merely opening the composer; absent hosts and failed submissions resolve `drafted`.
- **`available` is honest.** Hosts without a manager chat (the offline `notis spaces verify` harness, the vite preview) leave `runtime.handover` undefined and `available` false. Keep the app's own fallback — a copyable prompt — for those, as above.
- **It continues the item's thread.** In a Space the draft opens in the conversation the Space's thread rule matches for the item (the `record`, else the page), the same one the side chat opens there and the Space's agents wake ([thread resolver](#space-agents-and-the-item-thread-agents-useitemthread-useagentqueue)), and resolves `{ status: 'drafted', threadId }`. Pass `newChat: true` to start a new chat instead; when nothing matches, or the resolver cannot answer, the draft opens in a new chat as before.

A Space's **Set up** button is this same call with its linked onboarding Skill, for example `handover({ skill: 'journal-onboarding', prompt: 'Help me set up my Journal reminders.' })`.
Converted App roots also expose **Set up** in their sidebar row menu. Package
export freezes each included root's setup owner Space, Skill alias and identity,
and prompt; installation remaps included resource IDs and stores that metadata
atomically in the package install ledger. A copy, including one nested below a
catalogue, reads only its own frozen metadata, never the publisher's current App.
UUID references and exact standalone text identifiers are remapped; an embedded
non-UUID source identifier must be rewritten in the source prompt before copying,
not silently retained or replaced as an ambiguous substring.
The exact Skill must still be linked inside the reader's listed copy subtree.
An unlinked, replaced or moved setup Skill gets no entry, and the normal draft
preparation and send path still rechecks the person's current authority.

Older installs have no inferred setup. `repair_notis_space_package_setup` is a
one-time, owner-only repair using the exact saved package digest, reviewed and
already-remapped setup metadata, and its evidence SHA-256. It checks all identities
against the install mapping and current copied subtree/link, rejects known source
IDs left in the prompt, refuses a changed repair, and replays the identical one.
Old install ledgers omit legacy document writer IDs: the approved evidence must
inventory and remap those too; the ledger check alone cannot establish that proof.
Never derive this repair from a mutable
publisher read on sidebar open or synthesize legacy App routing aliases.

#### Space agents and the item thread (`agents`, `useItemThread`, `useAgentQueue`)

A Space can declare agents that answer its items, most often its comments (truths SPC-110..112, AGT-041, AGT-042, THR-023..025):

```ts
defineSpace({
  resources: { 'address-feedback': { kind: 'skill', ... } },
  agents: [
    { id: 'editor', on: 'comments', event: 'created', thread: 'best_match',
      runtime: 'notis', skill: 'address-feedback', wake: 'all' },
    { id: 'triage', on: { database: 'tickets', event: 'created' } },
  ],
});
```

- `on: 'comments'` watches the comments of this Space ([Comments](#comments)); it needs no resource. `on: { database: <alias>, event? }` watches a database resource's rows (a database agent). `event` is `created` (new comments, replies and answers, or new rows; default) or `changed` (any edit). `thread` is `best_match` (default) or `space`; `runtime` is `notis` (default) or `cloud_computer`; `skill` names a linked Skill; `wake` is `all` (default) or `sent` (only replies to and answers of an agent's own comments). `columns` exists for database agents only (the columns the server reads on that database). At most 8 agents; the CLI (`space-source.js validateSpaceAgents`) and the server (`server/lib/space_agents.py`) refuse anything else at release.
- **One thread resolver** (`server/lib/space_thread_resolver.py`) serves the side chat, `useHandover` and wake-ups. `best_match`: the person's conversation linked to the record, then the view with its params, then the view, then the Space (`thread_contexts` levels); a wake-up with no match starts a thread and links it to the item. `space`: one stored conversation per Space and person (`space_agent_threads`, atomic get-or-create through `notis_space_agent_thread`); the side chat lists it first on every page of that Space, and an archived one is replaced by the next thread started.
- **Wake rule.** A person's comment, reply or answer (or, for a database agent, a row change on its database) wakes the thread (a comment that @mentions only people wakes none, one that @mentions an agent wakes that agent: [Wakes, waiting and push](#wakes-waiting-and-push)) after 20 seconds of quiet, at most 120 seconds after the first change; several quick changes make one wake-up (`space_agent_wake_batches`, one durable batch per agent, person and item). Comment wakes come from the comment store's outbox (`space_comment_events`, drained by `space_agent_wake.process_comment_events` for its own partition, [Wakes, waiting and push](#wakes-waiting-and-push)); database agents are fed beside automation dispatch by `database_automation_runtime._observe_space_agents`. Admission goes through the normal `/process_async` intake with a deterministic `InteractionId`, so a retry is the same admission, and `ReferenceThreadId` when the thread exists; the orchestrator is told which items changed and decides to resume or steer. While the agent runs, a new comment steers it the same way.
- **Straight to the agent.** For everyone (the `comment_direct_delivery` flag was released and its code checks retired), a comment wake names an agent on the admitted input (`comment_direct_agent`, `space_agent_wake.direct_agent`) when every comment thread it carries is held by the same known sub-agent of the thread it goes to, and that thread is still available. Each comment of the wake names its own holder (the agent's stamp on the comment it wrote, or the sub-agent recorded with the comment thread's link): one wake can carry several comment threads, because replies on one page join one batch in the quiet window and the batch keeps its first event's item and only appends records (`notis_space_agent_wake_enqueue`). The conversation then steers the agent while it works, or resumes it once it has stopped, by a decision it makes itself, with no orchestrator model call, and closes the input silently when the agent finishes the turn that carried only those comments and its reply is found in each comment thread ([proof and fallbacks](no-dead-ends.md#the-continue-model)); the orchestrator reads a note of both the next time it runs. The orchestrator takes the wake as before whenever no agent holds one of its comment threads, they are held by different agents, the person's words name someone with an @ that SPC-1540 could not read (`space_agent_wake._names_someone`; an @ of an agent holds the record for that agent, an @ of people only wakes nothing), the wake starts a new thread or moved to another one, or that agent cannot simply continue (it failed, was stopped, waits for an answer, plans, or its thread is archived), and whenever such a decision is refused or the agent's reply cannot be found. The holder is kept on the wake's records only and left out of the orchestrator's input, so a wake the orchestrator takes is exactly what it was before.
- **Agents' own writes never wake.** A comment an agent writes carries the server's stamp in its row (`agent`, taken from the verified execution context at insert, `server/lib/native_write_provenance.py` `actor_from_context`), and native inserts and updates an agent makes on a watched database are stamped the same way (the row writers `LOCAL_NOTIS_DATABASE_UPSERT_ROW` and each generated `UPSERT_<slug>` too, with the revision of their property write). A reply to an agent's comment wakes that agent's thread and its owner pays; any other comment wakes the commenter's own thread, and a comment thread's links decide first ([Wakes, waiting and push](#wakes-waiting-and-push)). Native writes through the CLI or MCP (kinds `cli`/`mcp`) are not stamped, so a `cloud_computer` agent writing a watched database through the CLI can cost one extra wake-up, which its orchestrator steers; its comments always name it ([Agents and comments](#agents-and-comments-local_notis_space_comment_threads)). The watch, flag and schema reads of the stamp run off the event loop.
- **No approval.** A person's comment wakes its agent at once, in that person's own conversation like a message they send: no prompt and no grant stand in between (Flo, 2026-11-18). The `held` batch state is only read for rows written before that, as queued; an older host's `operation: 'approve'` gets `{ approved: true, released: 0 }` and stores nothing. A Site or link credential never reaches threads or agents.
- **Runtime.** `cloud_computer` agents receive the Space folder path from `space_dir_hook` in `server/lib/space_agent_wake.py`, which uses `server.lib.space_folders.resolve_space_dir` when present.
- **Provenance on reads.** A comment an agent wrote, and a row of a watched database an agent created, carries `agent: { name, thread_id?, row_id?, runtime? }` (the thread link only for the person whose agent wrote it). The Comments panel signs such a comment "From {name}" like a message between threads, clickable to the agent's thread.

```tsx
const { thread, open } = useItemThread(deck.recordKey);   // the thread the side chat, handover and agents share
const queue = useAgentQueue('editor', deck.recordKey);   // Idle, Queued, Working, Failed, Done
<span>{queue.label}</span>
{queue.threadId ? <Button onClick={() => void queue.openThread()}>{queue.openLabel}</Button> : null}
```

`useAgentQueue` reads `/portal_spaces/agents` (`operation: 'status'`) and polls every 4 seconds while the agent is queued or working (a tick never replaces a read still on its way, so a slow read still lands); its words come in English and French (`AGENT_QUEUE_WORDS`). `useItemThread` reads `/portal_threads` mode `item_thread`. Both answer `available: false` on hosts without the transport (Sites, links, the verify harness, the vite preview).

#### Items attached to threads (`threadItems`, `useThreadItem`)

A view can declare kinds of live items agents attach to a thread, such as a pull request (truths SPC-093..SPC-099, ticket NOT-514). Attaching, the docked panel and `useThreadItem` work for every account, with no feature flag read (SPC-286). Each kind names a read action of the same view, a title, ordered states and the actions people can run:

```ts
defineSpace({
  actions: { read_pull_request: { tool: 'GITHUB_RUN_GRAPH_QL_QUERY', inputs: { ... }, arguments: { ... } } },
  threadItems: { pull_request: {
    label: { en: 'Pull request', fr: 'Pull request' },
    inputs: { type: 'object', additionalProperties: false, required: ['owner', 'repo', 'number'],
      properties: { owner: { type: 'string' }, repo: { type: 'string' }, number: { type: 'integer' } } },
    read: { action: 'read_pull_request' },               // inputs default to the item's inputs by name
    title: '#{item.number} {data.repository.pullRequest.title}',
    url: '{data.repository.pullRequest.url}',            // https only, the panel's Open link
    states: [                                            // first match wins; the last has no `when`
      { id: 'merged', when: { path: 'data.repository.pullRequest.merged', equals: true }, icon: 'phosphor:git-merge', label: 'Merged', final: true },
      { id: 'ready', icon: 'phosphor:git-pull-request', label: 'Ready to merge', needsYou: true },
    ],
    checks: { list: 'data.repository.pullRequest.commits.nodes.*.commit.checkSuites.nodes.*.checkRuns.nodes',
      name: 'name', state: 'conclusion', passed: ['SUCCESS', 'NEUTRAL', 'SKIPPED'], failed: ['FAILURE', 'TIMED_OUT'] },
    actions: { merge: { label: 'Merge', tool: 'GITHUB_MERGE_A_PULL_REQUEST', states: ['ready'], primary: true,
      arguments: { owner: '{item.owner}', repo: '{item.repo}', pull_number: '{item.number}', merge_method: 'squash' },
      confirm: { title: 'Merge #{item.number} into {data.repository.pullRequest.baseRefName}?', body: 'Squash merge, using your GitHub connection.', button: 'Merge' } } },
    page: { params: { pr: '{item.number}' } },          // optional: this view draws the item in the panel
    settle: { function: 'settle_workspace' },            // optional: runs once when an item first reaches a final state
  } },
});
```

- **Templates and conditions.** `{item.x}` reads the attached inputs and `{data.path}` the read action's last answer; a whole-string placeholder keeps its type, `*` flattens a list. Conditions are `{ path, equals | in | exists }`, `all`, `any` and `not`; a condition on a list matches when any value does, and booleans never equal numbers. The CLI (`space-source.js validateThreadItems`) and the server (`server/lib/space_thread_items.py`) refuse anything else at release: at most 8 kinds, 12 states and 6 actions, a state cannot be both `needsYou` and `final`, and action tools must be connected app tools (no `LOCAL_`, `NOTIS_`, `COMPOSIO_`, `CUSTOM_` or `MCP_` tools).
- **Only agents attach.** `LOCAL_NOTIS_THREAD_ITEMS` (`attach`, `detach`, `list`, `run_action`) is the only way an item joins a thread; there is no manual or automatic attach. Its `run_action` is refused for an action with `confirm`: those run only from the person's own click.
- **Reads.** Notis reads an item through the view's sealed issuer grant as the thread owner (`server/lib/thread_items.py`): once on attach, about every minute while its thread is open (the panel asks with `refresh: true`, the server reads items older than 50 seconds), and every 15 minutes otherwise (the `refresh_thread_items` maintenance cron), and never again once a state is `final`. A failed read keeps the last state and stores the error code. Items of a deleted thread are removed by the next sweep.
- **Needs you.** When a read moves an item into a `needsYou` state, the thread comes back to the inbox, unread, out of Done and out of Later (`bring_thread_back`, through the same `notis_return_thread_v1` return as Later, with reason `thread_item`), and the panel opens on that item. The first read on attach and reads after the person's own action never do.
- **Actions.** A button runs the declared tool with the thread owner's own connection, through the connected app tools wrapper, after the same credit check as other connected app calls. An action with `confirm` asks once in a Notis dialog, whose title, body and button may each be `{ en, fr }` like labels (SPC-289); the server refuses it without `confirmed` (428). Afterwards the item is read again.
- **The panel and the row.** The panel (`portal/src/components/manager/threadItems/ThreadItemsPanel.tsx`) docks on the composer, one item at a time with 1/2, collapsed until an item needs the person and then as the person left it for that thread. Without `page` it shows the title, state, checks line, action buttons and Open link. The thread list shows the most urgent item's icon in the channel icon's place, with +N (`attached_items` on `/portal_threads` rows).
- **Settle (truth FAC-065).** `settle: { function }` names one of the Space's functions whose `input` is exactly `threadSettleInput` (`{ item, thread }`); the kind needs at least one `final` state. When a read of an item first lands in a final state (the attach read, the open thread's refresh, the `refresh_thread_items` cron or the read after an item action; an item already final never does), Notis runs that function once per item and Space revision, as the thread's owner, in the background, with `ctx.via` `thread_settle` and `ctx.item` set. The item keeps `settled` (`{ revision, function, state, at, status, attempts }`) in its view, written in the same write as the final state; every read writes only under its own refresh claim and takes a new one with its write, so two reads never settle twice and a read another writer overtook writes nothing. `status` is `pending` until the settle ends (`ran`, `waiting`, `failed`, `dropped`). The cron stops reading at 150 seconds and waits for the settles it started (and the hooks they started) up to 75 seconds, never past 230 seconds of its 240-second window; one still running then is counted (`settles_unfinished`) and logged. A settle still `pending` 10 minutes after it started (its process stopped) is started again by the cron, at most 3 times in all, then marked `abandoned` and logged. The function settles the work and may archive the thread itself (`uses.threads: ['archive']`, `ctx.threads.archive(input.thread.id)`); its archive runs other Spaces' `archive` hooks but not its own Space's, so a settle that also wants the manual-archive cleanup does it itself. A failing settle is only logged (`[thread_items] Settle failed`), like a hook. The CLI (`validateThreadItems`) and the server (`space_thread_items.py::_settle`) refuse a settle naming an undeclared function, a function with another input, any other shape, or a kind without a final state.
- **Background approval.** A hook or a settle whose function declares `uses.cloudComputer` runs only when the thread's owner allowed the Space's current revision to use their Cloud Computer (`server/lib/space_background_runs.py`). Without it the run does not fail unseen: it waits on the item (`approval` in the item's view: the revision, the level and up to five waiting runs; a hook waits on the Space's first item on that thread), and the item needs the person whatever its state says, also across reads. A settle that starts waiting brings the thread back to the inbox, unread, even when hooks already wait; a waiting hook leaves the thread where the action put it, since a hook never undoes the action it follows, and a later state change of the item does not wake it either. A `delete` hook has no thread left to wait on: it runs as before, and only its Cloud Computer calls are refused. Settles always keep their place; hooks fill the rest of the five, the oldest dropped first. The panel shows "<Space> is waiting for your OK to use your Cloud Computer" with **Allow**, which opens the usual host approval prompt for that revision (`useThreadItemApproval`), then sends `/portal_threads` mode `thread_item_resume`: the waiting runs are taken off the item under its refresh claim and the request answers at once (`started`), while each runs once in the background on the Space's current revision (the item names that revision as `approval.revision`), and a run whose function the Space no longer declares, no longer maps to that hook's action or no longer settles with is dropped; runs taken while the Space cannot be read wait on the item again. An approval given from the Space's own page resumes that Space's waiting items too (the `cloud-computer` `approve` route calls `resume_soon`). Items show the waiting runs' functions, never their inputs (`present()` `approval`). Approving stays the person's own click in the host prompt: agents read `approval` on an item but cannot allow it, like every Cloud Computer approval.

```tsx
// The view `page` names, framed in the panel with the page params and the reserved `threadItem` param.
const { item, run } = useThreadItem();   // item.state, item.checks, item.actions, item.data (the last answer)
{item?.actions.map(action => <Button key={action.id} onClick={() => void run(action.id)}>{text(action.label)}</Button>)}
```

`useThreadItem` reads `/portal_threads` mode `thread_items` with the item and this Space's id, and reads again every minute. `run` hands the action to the panel around the frame, which shows the confirmation and runs it, so the page never confirms for the person. It answers `available: false` outside a thread's panel (a page opened on its own, Sites, links, the verify harness).

#### Functions (`functions`, `useFunction`, `threadHooks`, `commentOptions`)

A Space can ship its own server-side code: named functions that run on Notis for one caller. A function is the place for logic a declared action cannot express (several actions in a row, a decision between them, a command on the caller's cloud computer, a built-in thread action).

```ts
import { defineSpace, threadHookInput } from '@notis/sdk';

export default defineSpace({
  functions: {
    settle_workspace: {
      description: 'Remove the workspace of a merged pull request and archive its thread.',
      kind: 'action',                       // read | write | action
      input: { type: 'object', additionalProperties: false, required: ['thread'],
               properties: { thread: { type: 'string' } } },
      expose: ['page', 'agents'],           // page | api | agents; none of them: internal only
      access: ['editor'],                   // public | viewer | editor | key; default editor
      uses: { actions: ['read_pull_request'], cloudComputer: 'shell', threads: ['archive'] },
      handler: './functions/settle-workspace.ts',
    },
    on_archive: { description: 'Run the repository archive command.', kind: 'action', input: threadHookInput,
                  uses: { cloudComputer: 'shell' }, handler: './functions/on-archive.ts' },
  },
  threadHooks: { archive: 'on_archive' },
  // A thread item action runs a function instead of a connected app tool:
  // actions: { settle: { label: 'Settle', function: 'settle_workspace', arguments: { thread: '{item.thread}' } } }
});
```

```ts
// functions/settle-workspace.ts
import type { SpaceFunctionHandler } from '@notis/sdk';

const handler: SpaceFunctionHandler<{ thread: string }, { settled: boolean }> = async (input, ctx) => {
  const pull = await ctx.actions.read_pull_request({});            // only actions named in uses.actions
  if (!(pull as { merged?: boolean }).merged) throw new Error('Merge the pull request first.');
  await ctx.cloudComputer.run({ command: 'scripts/archive.sh', cwd: 'repo' });
  await ctx.threads.archive(input.thread);                          // only operations named in uses.threads
  return { settled: true };
};
export default handler;
```

- **The contract.** `server/lib/space_functions.py` validates the declaration at verify and publish, and the CLI mirrors it (`packages/cli/src/runtime/space-functions.js`). `kind` is what agents and API clients are told: `read` changes nothing (it may run only actions the server classified as reads, never a thread action or a shell command), `write` changes data without a thread action or a shell command (announced as open-world when it runs the Space's actions, which may reach a provider), `action` reaches outside (destructive and open-world hints). `input` is a closed JSON schema; `output` is optional and checked. A function without `expose` is reachable only from a thread item action or settle, a thread hook or a comment option.
- **The build.** A `handler` path is relative to the Space's definition file, and `threadHookInput`, `threadSettleInput` and `commentOptionInput` come from `@notis/sdk/config` like `defineSpace`. `notis spaces build` bundles every handler into one module, `functions/index.js` (at most 1 MB, no `node:` or `cloudflare:` imports, no value import of `@notis/sdk`), stored with the release like the page bundle and never served to a browser.
- **Where it runs.** `server/lib/space_function_runs.py` checks the caller against `expose` and `access`, checks the input, loads the handler module of that exact revision and hands the run to the functions Worker (`functions-worker/`, Cloudflare): one Durable Object per Space, created in the EU, that keeps the Space's modules by digest and runs the handler in its own isolate with no network and no secrets. A run lasts at most 60 seconds and makes at most 50 calls.
- **What a handler reaches.** Only `ctx`: each `ctx.actions.<id>()`, `ctx.cloudComputer.*` and `ctx.threads.*` call goes back to the Notis API (`POST /portal_spaces/function-callback`) with the run's encrypted token, and the API checks it against `uses` again. An action runs through the same sealed pipeline as a page's (`execute_space_action`), with the caller as actor and the Space's saved grants, so its provider cost is billed as any Space action; running the code itself is not billed. The cloud computer is the signed-in caller's own, with that person's approval of the revision. A thread action reaches only a thread one of this Space's items is attached to. A Site visitor or a Space key has no cloud computer and no threads.
- **Who calls.** A page with `useFunction(name)` (`{ call, loading, error, available }`; `useFunctionQuery` for reads), through `POST /portal_spaces/function`; the descriptor's `runtime.functions` names only the functions that caller may run from a page. Agents with `LOCAL_NOTIS_SPACE_FUNCTIONS` (`list`, `call`) for functions exposed to `agents`. External callers through the Space HTTP API (`server/lib/space_http_api.py`): `POST /spaces/<space_id>/functions/<name>` (JSON body = function input, optional `Idempotency-Key` header for retries) and `GET /spaces/<space_id>/openapi.json` (OpenAPI 3.1 document listing only functions the caller is permitted to run, omitting `cloudComputer` functions and omitting `uses.threads` functions for key and public callers). Space HTTP API accepts (1) per-Space API keys (`nsk_...` via `Authorization: Bearer` or `X-Space-API-Key`, managed in `space_api_keys` via `GET/POST /portal_spaces/api-keys` and `POST /portal_spaces/api-key-revoke`), stored only as SHA-256 hashes, shown once on creation, checked live against the creator's Editor access on every call, reaching only `expose: ['api']` + `access: ['key']` functions with `caller: { role: 'key', userId: null }`, never `cloudComputer` or `threads`, and rate-limited to 30 write/action and 600 read runs per hour per key per Space; (2) signed-in Notis users (JWT or CLI token, `cli=True`, unlimited rate); or (3) unauthenticated visitors when the Space has an active published Site (`access: ['public']` only, Site hourly rate limits per visitor IP). A thread item action that names `function` instead of `tool` runs it as the thread owner with `ctx.item` (the item and its thread); a hosted external agent runs such an action only when the function is exposed to `agents`. A signed-in caller's retried write or action keeps its `request_id`, so the run and each of its actions replay their receipts instead of running twice; a Site visitor's run is always its own and counts against the Site's hourly action limit. A function that uses the cloud computer is never run with a CLI token, like the page's own cloud computer calls.
- **Thread hooks.** `threadHooks` maps a built-in thread action (`archive`, `unarchive`, `read`, `unread`, `star`, `unstar`, `later`, `back`, `delete`) to a function whose input is exactly `threadHookInput` (`{ event, actor, thread, items }`). After that action on a thread that holds one of the Space's items, the function runs as the thread's owner, in the background (`server/lib/space_thread_hooks.py`): a hook never delays, changes or undoes the action, and a failing hook is logged. A hook that needs the owner's Cloud Computer approval waits on the item instead (see Background approval above). A change a Space's own function made does not run that Space's hooks, and a change a hook made runs no hook in any Space, so hooks never answer each other without end. A thread that a reply brings back fires `unarchive`, `back` or both, for what it left. `actor` is `person` for the person's own hand (the Portal, a Space view, the CLI), `agent` for one of their agents and `notis` for an automatic change or another Space's function. The `idle` hook uses `threadIdleInput`, which adds `run_id` to identify the completed conversation run. It follows a confirmed idle close of an unarchived thread. Use the run ID to recognize a retry. An idle hook uses existing Cloud Computer approval at the end of the run. Changes that bypass thread control (the floating chat's direct writes) run no hook yet.
- **Comment options.** `commentOptions` maps an option id to `{ label, function }`, the function taking `commentOptionInput`. When a person picks that label (in any of its languages) among a choice comment's options, the function runs as that person, after the answer is stored. An agent's own answer and free text never run it.
- **Operating it.** The API reaches the Worker with `SPACE_FUNCTIONS_RUNNER_URL` and `SPACE_FUNCTIONS_RUNNER_SECRET` (the Worker's `RUNNER_SECRET`); without them every call answers `functions_unavailable` (503) and nothing else changes. Nightly and stable each have their own Worker (`wrangler deploy --env nightly`, `wrangler deploy`). A dev stack uses the nightly Worker (`server/.env` holds its two values) and must be started with `--with-ngrok`, because the Worker calls back the stack's public address. `npm run dev` in `functions-worker/` (with `RUNNER_SECRET` in `.dev.vars`) runs the Worker alone on this machine, for work on the Worker itself.

#### Space iOS widgets (`widgets`)

A Space can declare native iOS & iPadOS Home Screen and Lock Screen widgets in `defineSpace({ widgets })` (`@notis/sdk/widgets`). Each widget entry is a pure TypeScript module exporting `default function render(ctx)` that returns a declarative SwiftUI widget tree (`vstack`, `hstack`, `zstack`, `grid`, `card`, `text`, `icon`, `bar`, `ring`, `badge`, `spacer`, `divider`, `timer`, `button`, `link`) built with helpers from `@notis/sdk/widgets`.

- **The contract.** `server/lib/space_widgets.py` validates declarations at verify and publish, mirrored in `packages/cli/src/runtime/space-widgets.js`. Each widget declares `name`, `description`, supported `families` (`systemSmall`, `systemMedium`, `systemLarge`, `systemExtraLarge`, `accessoryCircular`, `accessoryRectangular`, `accessoryInline`), optional `refreshIntervalMinutes` (15–1440), optional `url` (`notis://...`), optional `uses` (`viewerReads` subset of the Space's `viewerReads` including `'usage'`, plus allowlisted `functions`), and optional `dataFunction` (a `read` function in `uses.functions`). Action functions called from interactive widget buttons can write directly to native Notis databases: `server/lib/space_function_runs.py` supplies `schema_revision` automatically for native database mutation actions.
- **The build.** `notis spaces build` bundles all widget renderers into one pure ES2020 IIFE module `widgets/index.js` (at most 512 KB, assigning `globalThis.__notisSpaceWidgets`, no React, DOM, `node:`, or `cloudflare:` imports), archived in `space-code` with the release.
- **Where it runs.** Notis for iOS ships both the built-in `NotisUsageWidget` (Notis plan + connected provider quotas via `GET /portal_spaces/usage-widget`, zero Cloud Computer wake) and the configurable `NotisSpaceWidget` (`GET /portal_spaces/widgets` catalog with optional `space_id`/`widget_id` filters, `POST /portal_spaces/widget-data` live hydration, `POST /portal_spaces/widget-action` interactive buttons). Both widgets adapt cleanly across Light mode, Dark mode, iOS 18 Tinted Home Screen (`.accented`), and Lock Screen (`.vibrant`), passing `ctx.colorScheme` and `ctx.renderingMode` (`'fullColor' | 'accented' | 'vibrant'`) into `SpaceWidgetJSRuntime` and marking semantic accents `.widgetAccentable(...)`. On-device, `SpaceWidgetJSRuntime` evaluates `widgets/index.js` inside an isolated Apple JavaScriptCore context and renders the returned AST natively in SwiftUI WidgetKit with interactive AppIntents (`setState`, `toggleState`, `refresh`, `function`, `openURL`).
- **Inline chat preview & storyboard.** Calling `LOCAL_NOTIS_EMBED_SPACE_VIEW` with `kind: "space"`, `space_id`, and `widget_id` embeds an interactive iOS widget preview inline in chat (Portal renders the published `widgets/index.js` bundle inside a zero-privilege `<iframe sandbox="allow-scripts">` evaluator with family switcher tabs, Light / Dark / Tinted appearance switcher, live data refresh, interactive button execution, and an expanded multi-size storyboard showing all declared Home Screen and Lock Screen families together).

#### Connected apps (`useConnection`)

A page can ask whether the signed-in viewer has a working account in one connected app, and open the Portal's own
connect flow for it, with no declaration: it reads only the viewer's own account and never a credential
(FAC-069, `server/lib/viewer_connections.py`, `portal/src/lib/spaceToolkitConnect.ts`).

```tsx
const github = useConnection('github'); // { available, connected, account, status, connecting, error, connect, refresh }

<Button onClick={() => github.connect()} disabled={github.connecting}>Connect GitHub</Button>
```

- **Read.** The host answers `GET /portal_integrations/viewer-connection?toolkit=<slug>` for the signed-in viewer:
  `connected` (an account works now), `status` (the newest account's state, `null` when there is none; a sign-in
  started and abandoned is no account) and
  `account` (the GitHub login for GitHub, read through Composio's proxy and cached ten minutes; else the person's own
  label). Sites, link bearers, View as the public, `notis spaces verify` and the vite preview answer
  `available: false`.
- **Connect.** `connect()` must run inside the person's click: the host refuses a call no click started
  (`navigator.userActivation`), opens the sign-in window before anything awaits, starts the same
  `/portal_integrations/initiate` call Integrations makes (a reconnect of an expired or failed account, never a
  second one) and reads its status until it works, the window closes or three minutes pass; it resolves true once
  the account works. Desktop opens the system browser and returns through the `oauth-complete` deep link; a blocked
  popup falls back to the same-window redirect. A Space that is not on screen cannot connect.
- **GitHub on the Cloud Computer.** The connected app does not sign `gh` in: Composio masks connected-account tokens
  (only their first 8 characters come back), and `gh auth login --with-token` would also demand `read:org`, which
  Composio's GitHub app does not grant. A Coding view chains the two in one card instead: `connect()`, then GitHub
  CLI's own device code on the Cloud Computer through `useCloudComputerShell().run`, with the code and the link shown
  inline.

#### Cloud computer facts (`useCloudComputer`)

A page that drives the viewer's cloud computer should not have to *infer* its state. Conductor once treated a configured repository as proof that `gh auth login` had happened, because a private clone cannot succeed without it: sound, but it cannot show an account name and cannot notice a revoked credential.

`useCloudComputer()` answers two facts directly, behind the page's reviewable declaration and the viewer's approval:

```typescript
export default defineSpace({ name: 'Workspaces', entry: './view.tsx', cloudComputer: 'read' });
```

Declaring `cloudComputer: 'shell'` instead asks for the stronger access: it implies the
read facts and, once the viewer allows it, adds `run` and `upload` through
`useCloudComputerShell()` (see [Cloud computer in Spaces](#cloud-computer-in-spaces-cloudcomputer)).
A page with `read` cannot run commands, because shell runs with the cloud computer's
full-authority credentials and a file write reaches the same secrets on disk. Declare `shell`
only when the page's core actions genuinely run on the cloud computer, the way Conductor
does.

```tsx
const { facts, refresh } = useCloudComputer();
const gh = facts?.available ? facts.cli_auth.gh : null;

return gh?.authenticated
  ? <p>Signed in as {gh.account}</p>
  : <GithubConnect onConnected={refresh} />;
```

The payload is exactly:

```json
{
  "available": true,
  "sandbox": { "exists": true, "status": "running", "provider": "boat", "created_at": "…", "updated_at": "…" },
  "cli_auth": { "gh": { "authenticated": true, "account": "octocat", "checked_at": "…", "reason": null } }
}
```

Read it the way it is meant:

- **It is a read and only a read.** The declared value is `'read'`, and the viewer's approval is saved as a Space grant pinned to the approved code. There is no create, no resume and no command here: commands need `cloudComputer: 'shell'` and `useCloudComputerShell()`.
- **Nothing wakes the VM.** The sandbox is resolved through the read-only readiness path, and `gh auth status` runs *only* when the sandbox is already running, dispatched as internal maintenance so a page render never spends metered Cloud Computer time.
- **`authenticated: null` means unknown, not signed out.** `reason` says why (`no_sandbox`, `sandbox_not_running`, `probe_failed`), and the page should keep whatever fallback it had for that case.
- **`available: false` is a shape, not an error.** A user whose plan has no cloud computer gets `{ available: false, reason: 'cloud_computer_unavailable' }`, as do hosts that cannot answer (the offline `notis spaces verify` harness, the vite preview).
- **Facts are cached per user for a few minutes.** A page re-renders far more often than a sign-in changes. `refresh()` re-reads, but it can still see the cached answer, so a page that just drove a sign-in itself should trust what it did and not wait for the facts to catch up.
- **Only whitelisted fields cross the bridge.** Sandbox ids, owner tokens, provider errors and the raw `gh` output stay server-side.

#### Cloud worktree dev URLs

Conductor can run a repository's recorded dev command inside any of its
worktrees and open the exact authenticated Portal entry point. The in-process boat
bridge returns a public HTTPS origin on `.on.boat.dev` for each of the 50
routes, one per ten-port block from `3000` to `3490`. The gate holds `3030`,
leaving 49 for worktrees and signed-in previews
(`server/lib/sandbox_sessions.py::dev_server_ports`).

Every sandbox command receives the compact `NOTIS_CONDUCTOR_DEV_ENDPOINTS`
port-to-origin map, a backend-signed `NOTIS_CONDUCTOR_DEV_CONTEXT_JWT` that
binds the sandbox owner to the four origins `3000`-`3030`, and
`NOTIS_PORTAL_ORIGIN`, the owner's main Portal on their release channel. A boat
sandbox also gets `NOTIS_CONDUCTOR_DEV_POOL_CONTEXT_JWT`, signed over all 50
origins; `dev.sh` uses it for slots above `3030`, so a branch whose dev Portal
still accepts only four origins keeps working on the first four slots. `dev.sh`
atomically leases one entry per worktree under
`/home/user/.notis/workspaces/dev-port-leases.json` (on boat from the top
slot down, because the preview registry hands slots out from the bottom up),
exports the familiar `CONDUCTOR_PORT` plus `CONDUCTOR_PUBLIC_URL`, and treats
that port as strict: a public slot can never silently fall back to an
unpublished local port. The remaining nine ports in the block keep the existing
portal/backend/Electron/docs layout internal to the sandbox. Dead process
leases are reclaimed; a live workspace keeps its slot until its dev process exits.

After the Portal answers its local readiness probe, the worktree writes
mode-`0600` artifacts:

- `.context/portal-entry-link.txt`: the complete stable entry URL,
  `<public origin>/api/dev/portal-entry?token=<worktree secret>`;
- `.context/conductor-dev.env`: shell exports for `CONDUCTOR_PORT`,
  `CONDUCTOR_PUBLIC_URL`, and `CONDUCTOR_PORTAL_ENTRY_URL`.

The URL is not reconstructed from a port: its query contains a persistent,
worktree-private secret. `dev.sh` passes that secret, the context JWT and
`NOTIS_PORTAL_ORIGIN` only to the Portal process; the secret is not exported
globally or supplied to sibling services. The stable URL alone never signs
anyone in. Opening it runs this flow:

1. `GET ?token=` (`portal/src/app/api/dev/portal-entry/route.ts`) checks the
   secret, the signed owner context, the request's exact assigned origin and
   that the owner's canonical email in `user_primary_emails` is active. It then
   sets a random nonce in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie
   (`notis_dev_entry_nonce`, path `/api/dev/portal-entry`, 5 minutes) and
   answers `303` to `${NOTIS_PORTAL_ORIGIN}/dev-entry?origin=…&nonce=…&context=…`.
   Without a usable `NOTIS_PORTAL_ORIGIN` it answers `404`.
2. The main Portal page `/dev-entry` restores the browser's Notis session
   (signed out: through `/login` and back) and calls `POST /portal_dev_entry`
   (`server/routers/portal_dev_entry`). The backend verifies the context JWT
   exactly as the dev Portal does, requires its owner to be the signed-in
   account (`403 not_owner` otherwise, shown as "this link belongs to someone
   else"), and that the origin belongs to the signed set of four or 50. It returns
   `<origin>/api/dev/portal-entry?code=<code>`: an HS256 JWT signed with the
   same scoped secret, type `notis_conductor_dev_entry_code`, naming the owner,
   the origin and the nonce, with a fresh `jti` and a 2-minute lifetime.
3. `GET ?code=` on the dev Portal verifies the signature, the exact claims,
   expiry, owner, origin, that the nonce matches the browser's cookie (timing
   safe) and that the `jti` was never spent, then mints a one-time Supabase
   link for the owner (`/auth/confirm?redirect=/manage&token_hash=…`) and
   clears the cookie. Anything invalid answers `404`.

So a copied link (browser history, a PR comment, a screenshot) only works in
the owner's own signed-in browser: anyone else reaches `/dev-entry` signed in
as themselves and is refused, and a code is single-use, lives 2 minutes and is
bound to the nonce cookie of the browser that asked for it. Spent `jti`s are
kept in the dev Portal's memory (one Node process); after a restart an
unexpired code could be replayed, but only by the browser that still holds its
nonce cookie. The context JWT travels in the `/dev-entry` URL; it binds the
owner to the origins and is not a sign-in credential anywhere.

Conductor's `workspace.sh dev-status` and `dev-url` read the stable URL and
perform a non-consuming `HEAD` probe against its public route (`204` when the
owner is eligible, `404` otherwise; `HEAD` never sets the cookie or mints).
`dev-stop` removes the published auth artifacts while the `dev.sh` cleanup
releases the public slot. Worktrees share the 49 usable routes with signed-in
previews. When every slot is leased, a new workspace gets no public URL.

### Collection interactions

`useCollectionInteractions` is the canonical state machine shared by Notis Manager and apps. Import it from `@notis/sdk/interactions` when an entry point only needs interaction behavior. `NotisProvider` installs the scoped `ShortcutProvider`; standalone surfaces may install it directly.

The default contract is deliberately consistent: a plain item click clears checkbox selection and activates the item; checkbox or Cmd/Ctrl-click toggles selection without changing the active item; Shift-click and Shift+Arrow select ranges from the explicit anchor or, when that anchor was cleared, from the active item. Empty-space dragging draws a marquee, J/K or arrows move the active item and reset the next range anchor, Enter opens it, X toggles it, Cmd/Ctrl+A selects the supplied items, and Escape clears. Select All never reaches unloaded rows.

Wire list, table, or grid markup through the controller:

- Spread `getContainerProps()` on the collection container and give it the appropriate list/table/grid ARIA role.
- Spread `getItemProps(id)` on every focusable row or card. It supplies roving `tabIndex`, `aria-selected`, active state, and click/keyboard behavior.
- Spread `getCheckboxProps(id)` into `SelectionCheckbox`.
- Render `SelectionMarquee` and `<MultiSelectActionBar {...collection.getActionBarProps()} />` when their standard chrome fits the app. The controller props bind toolbar shortcuts to this collection, including when sibling app views remain mounted but hidden.
- Supply `isItemDisabled`, shortcut overrides, feature opt-outs, or `resolveNextId` for custom grid direction without rebuilding selection logic. Shift+arrows always expand or contract through the displayed ordering, independent of custom geometry. J/K remain linear `next`/`previous`; Arrow Up/Down reach the resolver as `up`/`down`, and grids can enable Arrow Left/Right with `shortcuts: { left: 'ArrowLeft', right: 'ArrowRight' }`.
- A view that draws only the items on screen (a windowed list) passes `revealItem(id)`: when the item a key press moves to has no element, the controller calls it, and focuses the item once the view has drawn it.
- Multi-select is opt-in per view: retain `selectionMode: 'none'` for navigation-only collections. Views own their actions, permissions, confirmations, mutations and errors. Set `enableLongPressSelection: true` to enable touch selection without duplicating gesture handlers.
- Pass items in displayed order, excluding collapsed groups, other pagination pages and filtered-out rows. Offscreen items within the current scrollable collection remain eligible; disabled items do not.
- Keep the keyboard cursor separate from the opened resource. Shift+arrows and selection gestures move and scroll the cursor without opening a detail panel. Use `onActivate` for opening, not an unconditional `onActiveIdChange`; do not overwrite the item prop handlers.
- Set `clearSelectionOnPlainClick: false` only when an app deliberately wants row activation to preserve checkbox selection.
- When more than one collection is mounted, the last focused or pointer-interacted collection owns collection shortcuts. Route, detail, and modal shortcuts retain their normal higher-scope precedence.

Bulk actions use semantic `intent` defaults: archive E, star S, delete #, enable E,
disable D, pause P, resume R, move M, add-to-folder F, complete C, and start-progress P.
Keep the view's label, icon, permissions and mutation handler; omit `shortcut` to use
the default, supply a key to override it, or pass `shortcut: false` to remove it.
Custom actions have no inferred key. Avoid duplicate action keys within one collection.
Product's custom Docs updated, Social done and Cancel status actions use D, S and X;
its selected-action X takes precedence over the controller's ordinary X row toggle.
A visible active toolbar continues to consume its declared action keys while those actions
are disabled or pending, without running them or falling through to global chat/navigation.
Pending actions retain this ownership when collection gestures are temporarily disabled;
the controller retains that reservation if optimistic filtering removes the final selected
row before saving finishes. Explicit shortcut opt-out and modal/view visibility protections
still apply.
The resolved action drives the keycap, `aria-keyshortcuts` and actual binding together.
Keyboard-oriented surfaces show the keycap instead of the icon, independent of width;
coarse-pointer, non-hover touch surfaces show icons instead. Every action should supply
a fallback icon using `currentColor`, without row/status color classes. Toolbar icons
inherit the action foreground; row and detail status colors remain view-owned.
Standalone hosts without `ShortcutProvider` use the same scope, priority and active-owner
arbitration for single-key actions; registration order must not let row toggles consume
a higher-priority toolbar action.

```tsx
import {
  MultiSelectActionBar,
  SelectionCheckbox,
  SelectionMarquee,
  useCollectionInteractions,
} from '@notis/sdk/interactions';
import { TrashIcon as Trash2 } from '@phosphor-icons/react';

const collection = useCollectionInteractions({
  items: notes,
  getId: (n) => n.id,
  onActivate: (note) => open(note),
  actions: [{
    id: 'delete',
    intent: 'delete', // supplies Notis label + # shortcut
    icon: <Trash2 className="h-3.5 w-3.5" />,
    onRun: ({ selectedItems, clearSelection }) =>
      deleteAll(selectedItems).then(clearSelection),
  }],
});

return (
  <>
    <div
      {...collection.getContainerProps()}
      role="listbox"
      aria-multiselectable="true"
      className="grid grid-cols-3 gap-4"
    >
      {notes.map((note) => (
        <div key={note.id} {...collection.getItemProps(note.id)} role="option">
          <SelectionCheckbox
            {...collection.getCheckboxProps(note.id)}
            alwaysVisible={collection.isSelected(note.id)}
          />
          {/* ...card body... */}
        </div>
      ))}
    </div>

    <SelectionMarquee rect={collection.dragRect} />

    <MultiSelectActionBar
      {...collection.getActionBarProps()}
      itemLabel={{ singular: 'note', plural: 'notes' }}
    />
  </>
);
```

Semantic actions (`archive`, `star`, `delete`, or `custom`) receive selected ids/items but remain consumer-owned: the app decides mutation, confirmation, loading, error, and undo behavior. Notis defaults E, S, and # may be replaced or disabled.

Selection, active state, and the range anchor may be controlled independently. Lift `selectedIds`, `activeId`, `anchorId`, and their callbacks when selection should persist across views or detail-panel transitions. The active item is the opened/focused record; checkbox, modifier, range, and marquee gestures do not implicitly open it.

`ShortcutProvider` resolves conflicts once: modal, then detail, active collection, route, and app scope. `useShortcuts` supports chords and timed sequences such as `G I`, ignores repeats by default, and protects typing controls through Shadow-DOM-aware event paths.

Pressing `?` opens the SDK-owned shortcut help dialog. It is generated from the live shortcut registry rather than a second hard-coded list: only enabled commands for the current view and active collection appear, higher-scope conflict winners replace lower-scope commands, and selection-only bulk actions appear and disappear with selection. Give every app shortcut a concise `label` so it is discoverable there. Apps own what commands do—for example, Blog Desk can register validation, delete, and “Give feedback to Notis” actions—while the SDK owns discovery, grouping, keycap display, modal precedence, editable-field protection, and Escape-to-close behavior.

When manager chat adds current-page context to a handover draft, the active resource pill is visually separated from the app/view/database pill group. The pills remain structured composer context; the separator adds no message text.

> Apps mount inside a **Shadow DOM** in the Portal, so the SDK's keyboard handlers resolve the real focused element via `event.composedPath()[0]` (not `event.target`, which the shadow boundary retargets to the host). This is handled inside the SDK — you don't need to do anything — but it's why typing in an app `<input>` doesn't trigger selection shortcuts.

### Comments

Space comments (truths SPC-110..118, SPC-330..346, THR-023..025) live in one server-owned store, the App table `space_comments` (row I/O in `server/lib/space_comment_store.py`, rules in `server/lib/space_comments.py`), never in a Space database. A Space creates, binds and declares nothing to have comments: every Space page, Notes pages included, takes them, and the host Comments panel beside the chat is the only place they are listed and written. Comments exist on Space pages only. Spaces built before the store kept comments as rows of their own Comments database; every one was copied into the store and removed (2026-11-20), and the server reads no database as comments.

#### Commenting is on for everyone

Commenting has no feature flag. Every signed-in person comments, on every plan: Flo released it for all users on 2026-11-26 ("Remove the unified comment flag. Let's release it for all users (no matter the plan.)") and the `unified_comments` gate was removed from the code. The server reads no flag on any comment path (`POST /portal_comments`, `LOCAL_NOTIS_SPACE_COMMENT_THREADS`, wakes, the waiting state, pushes, comment links, the Bin, the comment quotes of a shared conversation); an entry point only does nothing when there is no person to act for. The key stays in `RELEASED_FEATURE_FLAGS`, so a Portal or Desktop build from before the removal, which still asks for it, is answered on.

In the Portal one answer still decides whether a shell shows comments at all: the comments store's `enabled` (`useHostCommentsEnabled` in `portal/src/lib/hostComments.ts`). The protected layout, the only place that sets it, turns it on as soon as someone is signed in; a Site, a shared link, a preview and the signed-out pages never turn it on and show nothing of comments. `server/tests/test_comments_gate.py` proves the server side with every flag off, and `portal/src/lib/commentsGate.test.tsx` lists every Portal entry point that reads the store's answer.

#### The comment store

One row per comment or reply. Its wire shape (snake_case, what the panel and the agent tool read): `id`, `space_id`, `view` (the view slug it was made on), `page_key` (the record of the page; null on the Space home), `thread_root_id` (null on a first comment), `mode` and its anchor fields, `body`, `status` (`open`, `archived` shown Done, `deleted`), `needs` (`none`, `check`, `choice`, `input`) with `options`, `recommended` (the option the asker recommends, or null) and `option_details` (one short line per option, keyed by the option's text), `answer` and `answered_at`, `answer_to` (the ask a reply answers), `change` (`created`, `replied`, `answered`, `resolved`, `reopened`, `deleted`, `edited`), `attachments` (each with a signed `url`), `author` (`{ user_id, name, you }`), `agent` (the creation stamp, or null), `example`, `revision`, `created_at`, `changed_at`, `edited_at` and `deleted_at`. A deleted comment reads with an empty body and no files, so the panel shows a "Comment deleted" line.

Modes, always listed in this order: `text` (a passage: `field`, `quote` with the selected words, `prefix` and `suffix` around them), `point` (one anchor in `anchor_keys`, `x` and `y` from 0 to 1), `box` (a point plus `w` and `h`), `items` (one or more `anchor_keys`), `time` (`time_start` and optional `time_end`, in seconds) and `page` (no anchor). `text` is the default.

Items a comment can sit on carry `data-comment-anchor` with their record key (`COMMENT_ANCHOR_ATTR` from `@notis/sdk/ui`): `<li data-comment-anchor={row.id}>`. The host finds an `items` comment's element by its `anchor_keys`: the Comments list follows the item the reader has on screen, and picking the comment scrolls the item into view when it is not. While a `<video>` or `<audio>` of the page plays, the list follows the `time` comment whose range holds the playing moment (from `time_start` to `time_end`, or to the next time comment when it has no end).

Every write goes through the App RPC `notis_space_comment_write`: one transaction writes the row, bumps its `revision` and appends an event to the outbox `space_comment_events` (partition `cloud` or `dev:<stack>`, the stack that wrote it). An insert repeating an author's `request_id` returns the stored row; an update sent with an expected revision that moved is refused with `revision_conflict`. A delete is a `status = 'deleted'` update, so the row stays for the "Comment deleted" line and the Bin; only removing it from the Bin deletes the row, with no wake. Thread links and waiting state stay in `space_comment_thread_links` and `space_comment_inbox`, keyed by the store's key (`STORE_KEY` in `space_comment_store.py`) in place of a database id, and the root comment's id. All four tables are service role only.

#### Comment on any selection

Every Space page's selection bar (`SpaceSelectionCite` in `packages/sdk/src/presentation.tsx`, drawing `CiteSelectionBar`) offers Cite, which quotes the words into the chat composer (truth PRT-087), and Comment when the host gave the page `runtime.spaceComments`. Comment shows only when the transport has `startComment`. It builds a `text` anchor (quote, prefix, suffix, and the field when the words sit in a `CommentableText` or `CommentableRichText`) and calls `startComment(anchor)`; `page_key` and `view` default to the page the host shows (`transport.page`). The host first offers the anchor to the Space controllers listed in the panel (`source.start?.(anchor)`); when one takes it, that pane opens its own new comment box with the quote, otherwise the panel opens on Comments with the passage as a chip in the composer. On any Space page the SDK highlights the open text comments of the page that name no field (and, when the row has one, the same view); clicking one calls `revealComment(id)`, which opens the panel on that thread. Fields wrapped in `CommentableText` or `CommentableRichText` draw their own ([passages](#comments-on-passages-of-a-records-text-usepassagecomments)). A passage is found again by its words (white space ignored, prefix and suffix choosing between several matches); when the words are gone the SDK reports them with `passagesChanged` and the thread reads Passage changed ("The comment stays open"), keeps its quote and stays open. A comment is never closed by an edit of the text.

Editable text never gets the bar (the selection belongs to the editor). A Space page's rich text editor (a Notes page, through the host `DocumentPage`) carries Cite and Comment in its own formatting toolbar instead (`NotisQuoteButtons` in `portal/src/components/shared/BlockNoteFormattingToolbar.tsx`, helpers in `portal/src/lib/editorSelectionQuote.ts`): Cite while the runtime has `addContext`, Comment while the transport has `startComment`, with the same words and anchor as the bar, on the page the host shows. The Portal's own editors (no Space runtime) show neither.

#### The host Comments panel

The Portal gives a signed-in person's Space page `runtime.spaceComments` (`SpaceCommentsTransport` in `packages/sdk/src/space.ts`, built by `createHostCommentsTransport` in `portal/src/lib/hostComments.ts`); a Site, a link, a release preview and `notis spaces verify` never get it, so every comment piece renders nothing there.

- The panel: the right panel's one header row leads with a Chat | Comments switch, in Chat and in Comments, at every width (the black top bar holds none). Comments covers the chat, which stays mounted with its draft. On a phone, beside a Space page, the Comments panel is a sheet over the page that rests at three heights (a low line, the selected card with the page in view above it, the full list); where no Space page is open it fills the screen. The switch shows the count waiting for the person, and each Space row in the sidebar its own count, the Spaces inside it included. When several Spaces are on screen, only the page on top shows in the panel. Where no Space page is open (the Spaces root), the panel lists every open comment thread of the person's Spaces (`open_threads`), grouped by Space then page; picking one opens its page with the thread in the panel. On Home the floating chat is off and the Manager's thread list always lists conversations: each conversation open in the Manager's right panel has its own Chat | Comments switch in its header (`useConversationComments`), with the count of that conversation's comment threads waiting for the person. Comments covers the conversation and lists the open comment threads linked to it (`open_threads` with its `thread_id`), grouped by Space then page; a row shows that thread's card through its Space's own pane (`SpacePaneMount`), with Open the page. A conversation always opens on Chat, and that pick is never the person's kept pick of the right panel.
- What it does: threads with replies, asks an agent waits on (a check, a choice, or a text or file input), Archive with an Undo toast (Z undoes, E archives the focused thread, Shift+E unarchives), Delete at once with an Undo toast (the first comment deletes the whole thread, a later one leaves a "Comment deleted" line), Edit on the viewer's own comments, an Open/Done/All filter (positions of the host's switch in the Comments panel; elsewhere the header row's status button), an All items toggle on a page with items, Copy link, pictures in a grid that open in `ImageViewer`, other files in an `AttachmentGallery`, and links in the text as host-and-path links that open in a new tab. An ask's option named like a picture (options `Before | After` with `Before.png` and `After.png`) is answered from under that picture. A `check` with its own options offers those answers instead of Looks good and Undo. A failed write rolls the change back. Its words come in English and French.
- The transport (`packages/sdk/src/space.ts` is the reference): `page` is the page the host shows (record key, view, name; absent on the Space home). Its record is the record the host opened as the page, else the record a declared record param of the view names (`?page=<record>`, `?item=<record>`): the database's `main` record param first, else the first declared record param with a value (`commentPageRecordKey` in `portal/src/lib/hostComments.ts`). Other params never make a page. The Notes list and a note are Space pages like any other. `list({ page, since_revision? })` reads a page's comments (`page` a record key, null for the Space home, `'all'` for the whole Space; deleted ones included) and `subscribe` calls its listener when they may have changed (after the person's own writes, on focus, and on the host's poll every 15 seconds while the panel is open), so the reader lists again. `insert`, `reply`, `edit`, `archive`, `unarchive`, `remove` (route mode `delete`), `restore` and `answer` resolve with the stored row or reject with an Error carrying the server's `code`, and the SDK rolls its optimistic change back. `upload` sends one file (`maxFileBytes`). `startComment`, `revealComment` and `passagesChanged` serve the selection and highlights above. `attach(source)` lists a Space's controller, `viewer` is the signed-in person's name and whether they may edit the Space, `links({ rootIds })` and `link({ rootId, pick, primary? })` read and write the threads a comment thread goes to, `bestMatch` names the thread a new comment goes to (the one the chat suggests, THR-024), `pickThread` opens the @ thread picker (chips All, Agents, Threads, People, Spaces; a harness and a Space open one level) and resolves with a thread, `{ newThread }`, or `{ mention }` for an agent outside Notis, whose @ the comment box writes and which is never linked (SPC-1546), `openThread` opens a thread in the chat, `commentLink({ rootId })` is what Copy link copies, and `showPage()` moves the full-screen panel out of the way on a narrow screen when a point, box, items or time mode starts.
- The route: `POST /portal_comments` (`server/routers/portal_comments/_1_code/entry.py`) with modes `list` (`page_key` a record key, null for the Space home, or `all`), `threads` (a bounded read by comment thread: the open ones, Done ones a page at a time, named ones, or what changed since a revision, with the Space's totals; what a pane with no page open reads instead of `list` with `all`), `insert`, `reply`, `edit`, `archive`, `unarchive`, `delete`, `restore`, `answer`, `upload`, `viewer`, `links`, `link`, `unlink`, `best_match`, `page_link`, `waiting` and `open_threads` (every open comment thread of the Spaces the person edits, plus a record share's page where a thread waits for them: grouped by Space then page, newest activity first, each with its reply count, its newest reply (`last`), last activity and whether it waits for them, at most 200 with `truncated`; the Comments panel draws each Space's pane from it where no Space page is open; with `thread_id`, one of the person's conversations, it answers only the open comment threads linked to that conversation, in the same shape, which the Manager lists for the conversation open in its panel). An unknown mode or field answers 400; a link or archive on a reply 400 `not_a_comment_root`; a deleted, binned or removed comment 404 `comment_not_found`; an id that is no comment 404 `not_a_comment`; a pending thread on a harness the person has not connected 400 `harness_unavailable` (Notis always counts; a coding engine needs a connected, enabled account). `best_match` checks Space access first. A refused or failed links call leaves the comment usable with no link and no best match: the transport's `links` and `bestMatch` reject, the reply box keeps the last destination it knew or names nobody, and the To chip reads Choose a thread, never "a new thread" it does not know.

#### Comments in a Space's source (`useComments`, `CommentPane`)

A Space needs no comment code: Comment on a selection and the panel work on every page. A Space adds pins, zones, items and moments with `@notis/sdk/ui`, one controller per view:

```tsx
import { CommentPane, CommentPins, CommentToolBar, useComments } from '@notis/sdk/ui';

const comments = useComments({
  scope: deck && { id: deck.id, recordKey: deck.recordKey, name: deck.name, checkpoint: deck.lastTurnAt },
  anchors: slides.map(s => ({ id: s.id, recordKey: s.recordKey, order: s.order, title: s.title })),
  anchorKey: slide?.recordKey ?? null,
  words: { allItems: { en: 'All slides', fr: 'Toutes les diapos' }, anchorLabel: { en: 'Slide {n}', fr: 'Diapo {n}' } },
  onCheckpoint: at => saveDeck({ 'Last turn at': at }),
  onSelectThread: thread => thread.anchor && openSlide(thread.anchor.recordKey),
});

<div className="relative">
  <SlideStage slide={slide} />
  <CommentPins controller={comments} anchorKey={slide.recordKey} />
</div>
<CommentToolBar controller={comments} />
<CommentPane controller={comments} />
```

- `CommentPane` renders nothing where it is mounted: it lists its controller in the host panel, which draws it. Mount it once anywhere in the view.
- `scope` is the page (record) the comments belong to; by default the record the host shows (`transport.page`: a record page, or the record a declared record param such as `page` names), else the Space home. `scope: null` is the Space home: the controller lists every comment of the Space (page `'all'`), grouped by page. New comments write `page_key = scope?.recordKey ?? null` and the view the host shows. `list: 'space'` lists every comment of the Space, grouped by page, beside any page while new comments still go on the scope (Tickets: picking a card of another ticket opens it through `onSelectThread`); the default `list: 'page'` lists the scope only. `anchors` are the records threads sit on (slides, sections); without them, comments sit on the page.
- `useComments` takes no database, columns or author options: the store has fixed fields, and the server names every author.
- `modes` lists what a comment can sit on, in the order above. By default a controller with anchors offers `point` and `box`, `items` when the Space gives `onStartItems`, `time` when it gives `currentTime`, and `page`. The panel's New comment button lists them. `CommentToolBar` (props `controller`, `toggleKey` default `'c'` or false, `pinned`, `className`) shows one button per mode on the page; C shows and hides it, a waiting mode shows its hint until the person points at something, and Escape cancels the mode, then hides the bar. `items` calls `onStartItems()`: show your own way of picking records or rows, then call `controller.startItems(anchors)`. `time` stores `currentTime()` (seconds). An items comment's draft and card name its items (titles, else the anchor label; the first three, then "+N"), and its thread is listed under This item for each of its items; starting one keeps This item only when the item shown is among them. Under 480 px wide an overlay bar draws in the layer root, fixed above its card (an empty `.nui-comment-toolbar-slot` keeps the card's room), so a parent that clips its overflow never hides it.
- `toggleCommenting()` (bind it to a key such as M) enters comment mode: `CommentPins` covers the stage, a click places a draft pin and pressing and dragging marks a zone, drawn in the Manager selection blue (`--nui-blue`). Escape leaves through the SDK escape stack. With no draft open the panel offers "Comment on all of <anchor>" (the whole anchor, no pin), named with the Space's `anchorLabel` ("Comment on all of Slide 2"), as are the new comment headings ("New comment on Slide 2"). The words `newCommentOn`, `newCommentWhole` and `commentOnAnchor` take `{anchor}`; an override written with `{n}` still gets the number.
- Order and groups (`CommentPane` props, also on `PassageCommentPane`): `order` is `'newest'` (default, by when the thread started, so a reply never moves it), `'oldest'`, `'anchor'` or a comparator; `groupBy` returns `{ key, label }` (or null) per thread, or false for a flat list. A controller on the Space home groups threads under page headings named by `scopeNames`; a scoped one is flat.
- `focusKey` opens the thread of one comment or reply once it is read, widening the filter to All when it sits on another item. It defaults to the `comment` view param (`COMMENT_FOCUS_PARAM`, `useCommentFocusParam()`); null turns that off.
- The pane's header row has no "..." and no Copy changes button on any surface (Flo, 2026-12-07). A Space that wants Copy changes draws its own button and calls `controller.copyChanges(element)`: it puts a Markdown digest of every change since `scope.checkpoint` on the clipboard, then calls `onCheckpoint` with the copy time; a throw there rolls the checkpoint back. `controller.changeCount` is the number it would copy. The `digest` option names its nouns.
- Until the first read settles the panel shows a loading state, never No comments. Words come from `COMMENT_WORDS` in English and French; a Space overrides only its own nouns through `words`. `useHostComments()` says whether the host shows comments at all. The pure helpers (`commentThreads`, `orderCommentThreads`, `commentChangesSince`, `commentDigest`) stay exported for a Space's Markdown export or tests.

`@notis/sdk/ui` is provided by the host at run time, so the comment pieces change with a Portal and Desktop release, never with a Space's own release.

#### Comments on passages of a record's text (`usePassageComments`)

A Space whose comments sit on words of a text property (a subject, a Markdown body) wraps those fields so their passages are tinted or highlighted where the Space draws them; `usePassageComments` wraps `useComments` on the same store (mode `text`), so everything above applies.

```tsx
import { CommentableRichText, CommentableText, PassageCommentPane, usePassageComments } from '@notis/sdk/ui';

const comments = usePassageComments({
  scope, values: { subject, body },
  fields: [
    { key: 'subject', label: w('Subject', 'Objet') },
    { key: 'body', label: w('Body', 'Corps'), markdown: true },
  ],
  onOpen: () => setPanel(true), onDraft: () => setPanel(true),
});

<CommentableText comments={comments} field="subject" value={subject}><FieldText ... /></CommentableText>
<CommentableRichText comments={comments} field="body"><MarkdownEditor ... /></CommentableRichText>
<PassageCommentPane comments={comments} order="reading" />
```

- `CommentableText` wraps an input or a textarea; `CommentableRichText` wraps any element holding text (`MarkdownEditor`, `Markdown`), reading only its editable area when it has one. A selection there writes the field with the passage. Commented passages are tinted (a field) or highlighted (rich text, measured again after each edit or resize); clicking a highlight opens its thread, and opening a thread from the panel scrolls to its words and flashes them.
- The words are matched against `values` (Markdown read as the words a reader sees when the field is `markdown`) or the rendered rich text. `order="reading"` lists the group on screen in reading order (`fields` order, then position) with changed passages last.
- `group` on a field (a language) and on the hook shows only the threads of the group on screen; `PassageCommentPane` with `groups` and `onGroup` links to the open threads of the other groups. `focusKey` also flashes the words. Pass no column options: the passage lives in the store's `field`, `quote`, `prefix` and `suffix`. The pure helpers (`locatePassage`, `passageAt`, `passageOffset`, `markdownReadableText`, `readPassage`) stay exported.
- A page may draw its own controls for a comment, such as a question's options under its section: the comment controller (`comments.controller` here, the `useComments` result itself) carries every action both on `actions` and on itself, so `controller.answer(ask, option)` and `controller.actions.answer(ask, option)` are the same call (SPC-1465). The answer shows at once on the page and in the host Comments panel and wakes the agent that asked, as an answer in the panel does.

#### Attachments

Every comment and reply takes pictures and files (paste a picture, drop files on the box, or the paperclip); a comment may be a picture alone. Each file uploads at once (`upload`) and shows as a chip with its thumbnail or icon, its progress and a remove control; Send waits until every chip is ready. A failed upload keeps the chip and the typed text (Remove, plus Try again unless the file is too large, empty or of a refused kind), and a failed save keeps both.

- What a file may be: PNG, JPEG, GIF or WebP pictures, PDF, Word, Excel and PowerPoint files (also the older formats and OpenDocument), RTF, and TXT, Markdown, CSV, TSV or JSON text, up to 8 MB each and 10 per comment. HTML, SVG and anything else are refused, and the bytes must be what the name says.
- Where files live: the private `app-code` bucket of the App Supabase project (EU), under `native-files/v1/space-comments/<space id>/<object id>/<name>`. The row keeps the lasting reference; every read returns each file with an address signed for one hour, so a file opens exactly for whoever may read the comment. A picture whose address expired reads the comments again (at most twice a minute). An agent downloads a file from its `url` (for example `curl -o shot.png "<url>"`) within the hour, or reads the comment again for a fresh address.

#### Agents and comments (`LOCAL_NOTIS_SPACE_COMMENT_THREADS`)

Agents reach comments only through `LOCAL_NOTIS_SPACE_COMMENT_THREADS` (protocol 2), never through database tools; every panel action is an operation (truth PRT-028). Operations: `list`, `thread`, `comment`, `reply`, `edit`, `archive`, `unarchive`, `delete`, `restore`, `answer`, `links`, `link`, `unlink`, `waiting`, `open_threads`, `best_match`, `viewer` and `page_link`. Parameters: `space` (id), `page` (a record key, `home` or `all`), `view`, `anchor` (`{ mode, ... }` with the mode's fields), `comment_id`, `body`, `needs`, `options`, `recommended`, `option_details`, `answer_to`, `answer` and `files`. A choice question (`needs: choice`) may name the option it recommends (`recommended`, written exactly as in `options`) and give one line of up to 200 characters under an option (`option_details`, `{ option: line }`); the card shows them as the Recommended tag and the line under the option (SPC-906, SPC-907). There is no `database` parameter. `open_threads` with `thread_id` (one of the user's threads) answers only the open comment threads linked to that thread, what the Manager lists for a conversation (SPC-1012). `archive` and `unarchive` are the people's: an agent never archives, not even in a new comment.

- A comment wake tells the agent which comment threads changed (each as a page-context selection, below) and to answer with `reply` on the root's `comment_id`.
- Every comment an agent writes is its own: the server stamps the row's `agent` at insert, signs it with the agent's band name in title case (`fred-and-the-machine` reads "Fred And The Machine", `display_agent_name` in `native_write_provenance.py`), never counts it as the person's and never wakes the agent that wrote it. A read gives each agent-written comment's public `agent` a `runtime` object, `{provider, label, model, intelligence, effort, speed}` (each a string or null; left out when nothing is known), read in one batched pass from the sub-agent's recorded AgentRecord (`agent_runtimes`), the facts of the chat timeline's runtime badge; a declared CLI agent has none.
- The Notis orchestrator never writes comments: an agent write with no sub-agent id is refused with 403 `orchestrator_comments_refused`, whose message tells it to start a sub-agent (or continue the one on the work).
- A Cloud Computer command a Notis agent runs gets its own `NOTIS_JWT` whose signed `notis_agent` claim names that agent (`managed_cli_jwt_for` in `server/lib/delegated_agents/cli_caller.py`, minted per command), so its CLI calls are that agent's, exactly like its own tool calls. It lives 7 hours (`AGENT_JWT_SECONDS`); a process that runs longer keeps it alive: within its last hour the CLI renews it once per run through `/cli_tools` (operation `renew_agent_credential`, `renew_managed_cli_jwt`), for the same agent while its thread is still the person's, up to 30 days from the agent's first credential (`AGENT_RENEW_LIMIT_SECONDS`), and keeps the newest renewal in `agent-credentials/` next to its config (`packages/cli/src/runtime/agent-credential.js`).
- A coding agent a conversation runs (Claude Code, Codex and the other engines) cannot hold such a credential: one harness process serves every conversation of its engine, and its shells read one credential file per owner. That shared credential is signed as the coding runtime's (`notis_coding_agents`, `managed_coding_caller`) and names no agent; the CLI entries then find the calling session among the person's own coding sessions (`server/lib/delegated_agents/coding_agent.py`): the session the call names as `NOTIS_AGENT_ID` (the agent's first message gives it its name, session and thread to declare, `build_agent_identity` in `server/lib/delegated_agents/prompt.py`), else the only coding session of the person that is running, a thread of theirs named as `NOTIS_AGENT_THREAD` narrowing them first. The call is then stamped as that conversation's agent, exactly like a signed claim (SPC-1340): a reply or an answer to its comment wakes the conversation and goes to that agent (SPC-1341). With several sessions running and none named, the call stays what it declared.
- That shared credential is signed for the computer whose file it is written to (`notis_machine`, `managed_cli_machine`): every process there runs as the same user, so the computer is the smallest thing it can prove. A command such a call starts carries the same computer along, only an agent Notis read from its own run is signed as proven (`notis_agent_proven`, `managed_agent_proven`), and a renewal keeps exactly what its credential proved. Nothing decides by these claims yet; `/cli_tools` logs the calls that still lack them, and the Mac tool what was decided for them (DSK-479).
- Any other agent using the CLI (Claude Code or Codex on a computer, a script, a Cloud Computer session) declares itself with `NOTIS_AGENT_NAME`, `NOTIS_AGENT_ID`, `NOTIS_AGENT_THREAD` and `NOTIS_AGENT_THREAD_NAME` (or `--agent-name`, `--agent-id`, `--agent-thread`, `--agent-thread-name`), sent percent-encoded as `X-Notis-Agent-Name`, `X-Notis-Agent-Id`, `X-Notis-Agent-Thread` and `X-Notis-Agent-Thread-Name` and read into the runtime context by `server/lib/delegated_agents/declared_agent.py`. The name is a funny imaginary rock-band name, one per agent and sub-agent so each shows: lowercase ascii letters and digits in at least two hyphen-separated words, 3 to 60 characters, such as `fred-and-the-machine`, never a harness or product name (`claude`, `claude-code`, `codex`, `cursor`, `cursor-agent`, `gemini`, `notis`, `t3`, `t3-code`, `opencode`, `agent`, `assistant`, `bot`, each also with `-cli` or `-agent`; `RESERVED_NAMES`, the CLI's `RESERVED_AGENT_NAMES`); anything else is refused with 400 `invalid_agent_identity`, whose message asks for a fresh imaginary rock-band name. The id is opaque and is not the name: the agent's own session id (a T3 thread id, a Codex or Claude session id), 3 to 128 letters, digits and `. _ : @ / + -`; only without one does the CLI generate a UUID the first time a name is used on a computer, keep it in `agents.json` next to its config and send it (`packages/cli/src/runtime/agent-identity.js`); a declaration without an id writes no comment (400 `agent_id_required`). The thread name labels the thread the agent works in (a T3 thread title, `PR #3851`), trimmed, at most 80 characters on one line; the CLI also sends `X-Notis-Agent-Harness`, the harness it detects from its environment (`claude_code` from `CLAUDECODE` or `CLAUDE_CODE_ENTRYPOINT`/`CLAUDE_CODE_SESSION_ID`, `codex` from `CODEX_*` other than `CODEX_HOME`, `cursor_agent` from `CURSOR_AGENT`, `gemini`, `opencode`, else `AI_AGENT`), overridden by `NOTIS_AGENT_HARNESS`; a harness that is no identifier is dropped. Both are labels: the comment's `agent` keeps them (`thread_name`, `harness`; never the provenance table), a read gives a declared agent's public `agent` `outside: true`, `thread_name` and `harness`, and the panel shows the harness logo and the thread name after its name. A declared comment is stamped with `environment` `declared` and agent id `declared:<id>`; a declared agent changes only comments of the same declared id and person. A declaration names the writer, never grants access; a signed `notis_agent` claim wins over it; a thread it names is kept only when it is a Notis thread the person owns (replies then wake it), and a declared agent with no such thread is never woken.
- **Agents outside Notis hold the threads they write in** (SPC-910). A comment thread is held by the agent that wrote in it last (its first comment or a reply, deleted comments aside; `space_agent_wake.thread_claim`), a Notis sub-agent or a declared agent outside Notis (keyed on its `declared:<id>`, never its name; one that named a Notis thread of the person's is woken there like a Notis agent, `declared_agent.outside_agent`). An outside agent claims a thread just by replying in it, also one a Notis agent started or answered, and a Notis agent writing later claims it back. While an outside agent holds it, a person's plain reply, answer, `answer_to` reply and edit wake nobody: no link fallback, no best match, no new thread, also not for `notis:comments` or the Space's own agents; the agent reads them when it checks. The person hands the thread over by picking a thread with Change (the `link` operation sets the link's `chosen_at`): a first link chosen after the agent last wrote (a link written before the column counts from its `created_at`) takes the replies as for any thread. The `links` operation then names the claimant first as a ref with `via: 'claimed'` (`thread_id: null`, status `outside`, `outside: true`, `title`/`agent_name` its display name, `agent_id`, `harness`, `thread_name`, `read_at`), and the reply box says "Reply to <Band Name>", its To pill naming the agent with "outside Notis" (the thread name it declared shows under its name on its comments); Change who it goes to sits in the card's "..." menu.
- **Read state** (SPC-911). When an outside agent reads comment threads through `LOCAL_NOTIS_SPACE_COMMENT_THREADS` (`list`, `thread`, or `waiting`, which counts the threads waiting for its person) or replies in one, the server records it in `space_comment_agent_reads` (root, declared agent id, person; `record_agent_reads`, never failing the read). The claimed ref's `read_at` is the claimant's last read, and the person's latest reply or answer carries the chat bubble's check after its time: one check, read out "<Name> has not read it yet" ("Pas encore lu par <Name>"), until the agent has read the thread since, then two ("Read by <Name>"). Nothing wakes the agent's own session: it reads replies when it checks.
- Every comment write that reaches a CLI route (`/cli_tools`, or any route with the CLI's OAuth token, its `X-Notis-CLI-Version` header or a Cloud Computer credential; `server/lib/delegated_agents/cli_route.py`) needs a named agent, even from a person typing the CLI: without a signed claim or a declaration it is refused with 400 `agent_name_required`, whose message asks for a band name and a retry (`space_comments._check_writer`).

#### Rights

The rules are `comment_rules`, `check_comment_write` and `own_comment_edit` in `server/lib/space_comments.py`, applied to every write from the panel and the tool.

- Read: whoever can read the Space. Write: whoever can read it, except a Site or link credential. `author` names the person by their account name, or the agent by its stamp, whatever was sent; `author.you` tells each viewer whether a comment is theirs, so the panel offers Edit and Delete by ownership; other people's user ids are never returned.
- A comment is a person's own when they wrote it and no agent stamp is on it. A person edits the words of their own comments only (`edited_at` and `edited_by` are set by the server). On someone else's comment (another person's, or one an agent wrote, even for them) a person only archives, reopens, deletes (below) and answers.
- Deleting one's own comment is allowed; someone else's comment, or a first comment someone else (or an agent working for someone else) replied to without deleting the reply, needs Space edit rights. Restoring needs the same rights as deleting.
- Agents never archive, and change, delete or restore only what they wrote. A reply under a deleted, binned or missing first comment is refused with 404 `comment_not_found`.
- An agent call without a readable identity adds, changes and deletes no comment (403 `comment_forbidden`); an identified agent whose stamp could not be recorded is refused for now (503 `comment_rights_unavailable`). A refusal answers 403 `comment_forbidden`. A check that cannot read answers 503 `comment_rights_unavailable`, except for a person adding a comment, which goes through, and a person editing their own comment while it can still be read as theirs with no agent stamp (a status change or a delete stays refused).
- The Bin lists deleted comments of the Spaces the person can reach (`server/lib/comment_bin.py`); restoring or removing one through it checks these same rights for every row of the thread before the first change, so a refusal changes nothing.

#### Wakes, waiting and push

`space_agent_wake.process_comment_events` claims the outbox events of its own stack's partition, classifies each (who wrote it, which thread, which agent), queues wakes into `space_agent_wake_batches` and the waiting state, and marks the event processed. When the flag is off for the Space's owner or the writer, the event is marked processed with no wake.

- Who a comment is for (SPC-1540): a person's new comment or reply (not an answer, an `answer_to` reply or an edit) is read for its @mentions first, deterministically (`space_comments.comment_addressees`, no model call). Tokens are lowercased with each run of other characters one hyphen and name a Space person (first or full name), an agent that wrote in the Space's last 200 agent comments (its displayed name, the writer's own agent first) or a harness the writer can start (`@claude`, `@codex`, `@notis`, by id or label). Only people, every @ read: no wake at all (the people still wait). A Notis agent named: its thread, like a reply to it. A harness named: the comment thread's linked thread on that harness, else a pending "New <harness> thread" linked first (`harness_route`); such a wake is marked `addressed` and keeps its destination at admission. Only agents outside Notis named: nobody wakes. No @, an @ nobody is known for (and no agent named), or mentions that cannot be read: the rules below, as before. The `viewer` read names the Space's people to an editor so the To chip can say "To Florian · wakes no agent".
- Where a comment goes: a comment thread an agent outside Notis holds wakes nobody until the person hands it over ([Agents and comments](#agents-and-comments-local_notis_space_comment_threads), SPC-910); an answer to an outside agent's question, or an edit after its reply, in a thread a Notis agent claimed back since goes to that Notis agent. Otherwise an answer goes to the thread and subagent of the agent that asked (even when its question is a reply). A reply naming its ask in `answer_to` goes only to that agent's thread when the ask is the comment thread's first comment or one of its replies. A reply in a comment thread an agent started goes to that agent's thread and subagent while that thread is available (linked, or named by the agent's stamp). Any other reply wakes the comment thread's first linked thread that is still available (an archived or deleted one is skipped for the next, matching what the reply box names), under the subagent recorded with the link; the first link is also the fallback when the agent's thread is archived or deleted. With no link, a reply in a comment thread an agent answered wakes the thread of its newest agent reply (SPC-459); otherwise the wake uses the best-match thread and records the link it used, and an agent's comment links its own thread.
- The links are read again when the wake is admitted (at least 20 seconds after the comment), so a thread picked right after a new comment was saved takes it; the destination is then frozen with its harness and subagent, so a retry starts the same harness. Only a wake that starts a new thread fills a pending pick, and only the pending pick on its harness.
- A Space that declares no agents still sends a person's comments, replies and answers (flag on for the writer and for whoever pays) to their threads by these rules, as the agent id `notis:comments`: never held for consent, and a new thread is named after the Space. Editing the words of a comment an agent replied to after it was written wakes that agent like a reply; editing a reply no agent answered since wakes nobody.
- A wake-up carries each comment thread as a page-context selection (`comment:<root id>`, its source naming `space_id`, `page_key` and `view`), so the chat shows the comment as the composer's quote pill; its card offers Add to message, Open in Comments and Show on page. A chat message never posts into a comment thread.
- Waiting: a comment waits for a person when their agent's comment asks a check, choice or answer, when it @mentions them among the Space's people, or when someone replies in a comment thread they started or replied to. The writer never waits for their own comment, and nobody who can no longer open the Space waits, is pushed or is counted. A reply under a deleted first comment makes its writer a participant and nothing else. Archiving or deleting the thread clears it, and so does deleting the comment that waited. Answering clears the person's wait only when no other open question of their agents is left in the thread; a reply is no answer. A reply naming its ask in `answer_to` is the answer: it starts no wait as a reply (an @mention still waits) and clears every wait on that ask and the writer's wait on the comment thread. Updates go forward only, so a replayed or late event never undoes a newer one. A reply that waits for someone sets an archived thread back to open, written as the Space's owner.
- Push: each comment that starts to wait is pushed once (dedupe id `notis:comment-push:<user>:<comment id>`), off the event pipeline, to the person's Notis app devices with notifications on, with no buttons, naming the writer by their account name and opening the comment ([Links and `comment=` addresses](#links-and-comment-addresses)).
- If the links and waiting tables cannot be read, the server reads no links and nothing waiting, logs it once, wakes comments as before, sends no comment push and never reopens a thread.

#### Links and `comment=` addresses

- Thread links: each person's comment thread (keyed by its first comment's id) links to one or more of their threads, in order. The first is where replies go: the reply box names it (its To pill), and Change who it goes to, in the card's "..." menu, picks another. `links` puts the thread a plain reply by this person wakes ahead of the links when it is not the first one, as a ref with `via` (`started`: the agent that wrote the first comment, whose available thread wins over every link; `replied`: with no link, the agent that replied last; `claimed`: an agent outside Notis holds the thread and the reply stays with it, SPC-910), so the reply box names where a reply goes; it is no link (Change and unlink act on the links). Known difference: an answer, and a reply to another person's agent (it wakes that person's thread), still read the person's own destination. A new comment's box names its thread with a To chip (the best match unless changed with @ or the chip), and its first save links the new comment thread to it. With the single sidebar (unified comments on) that best match is the thread selected in the right panel when there is one the comment can wake (the panel's thread while it is open, or the thread a link led to the page from, including a Done Manager conversation selected in the panel, SPC-998, SPC-3120): the Portal answers it itself (`panelCommentThreadRef` in `portal/src/lib/hostComments.ts`, re-published on `sessionRevision` changes) and asks the server's `best_match` only otherwise; `link`, `read_links`, `wake_route`, and wake admission accept explicitly chosen links to Done Manager conversations without reopening them at admission (SPC-3140). Once the wake of a comment its own author wrote is admitted into one of their existing threads, that thread is linked to the comment's page and Space (`thread_contexts`, the record and Space levels; `space_agent_wake.written_by_recipient`), as a message sent from the page links it, so the page matches it afterwards (SPC-996); a thread a wake started was already linked, and another person's comment links nothing. A link may name a pending new thread on a harness, which the next wake starts and fills in; pending threads on two harnesses are two links. A link conflict nothing explains answers 409 `pending_link_exists`, and a database failure 503 `comment_links_unavailable`. Recording a link that already exists only updates its subagent.
- `comment=` links: a Space page address with `comment=<root id>` opens the Comments panel on that thread. `page_link` (Copy link) resolves the view from the comment's `space_id`, `view` and `page_key` (`server/lib/space_view_resolver.py`), and falls back to the Space home, `/<space slug>-<space id>?comment=<root id>`, when no view the person can open resolves. The push opens the same address; the service worker opens only a Manager or Space page path and the Manager otherwise. `comment` is a host param: a Space that declares its own `comment` record param still opens such a link with no "no longer available" notice when the id is a comment of that Space the person can read (`_store_comment_of`); any other value that opens no record is dropped with the notice, as for every optional record param.

### Second-screen presenter (`useAudienceScreen`)

`@notis/sdk/ui` ships a PowerPoint-style presenter: with two screens, the audience view goes full screen on the other screen and the Space's own window stays the presenter view. The audience window is a blank same-origin popup named `notis-presenter-audience`; the Space renders into it with a React portal from the same tree, so both windows share one state and need no messaging. The hook copies the Space's styles and theme attributes into the popup, gives it its own layer root for overlays, and listens for keys and clicks there with the same mapping as a presented `HtmlFrame`.

The Portal loads Space stylesheets with anonymous CORS, matching its early stylesheet preload. The presenter snapshots their loaded CSS rules instead of downloading signed URLs again: a deck can stay open beyond a stylesheet URL's expiry and still present correctly. The snapshot preserves media restrictions and stylesheet-relative asset URLs, includes CSSOM-inserted rules, and skips disabled sheets. Unreadable or not-yet-loaded sheets retain the link fallback. After upgrading from a host that loaded opaque stylesheets, reload the Space once so its loaded rules become readable.

An audience component creates observers, animation frames and paint-related timers through its element's `ownerDocument.defaultView`. The module's global `window` still belongs to the presenter; using its rendering clock can defer the audience's scale updates while that window is inactive.

- **Browser**: `screen.isExtended` (no permission) says whether a second screen exists. The first `open` asks for the Window Management permission (`getScreenDetails`) and places the window on another screen, external first, then the largest. When the prompt uses up the click, `open` answers `press-again`. Full screen needs a click inside the popup, so it shows "Click to fill this screen" (or "Drag this window to the other screen" without the API) until that click. It requests page fullscreen with `navigationUI: 'hide'` so supporting browsers hide the URL bar. Dia's native popup currently retains its URL strip even after this request; page fullscreen state alone is not proof that native chrome disappeared. A screen-sized popup with browser chrome still shows that control; only page fullscreen or a borderless full-size window counts as filled. A refused fullscreen request leaves the control available to retry.
- **Desktop**: `electron/src/presenterWindow.ts` lets only that blank, named window through the main window's open handler, opens it full screen on the display `left`/`top` point at (never the presenter's own), and hardens the child: no further popups, and navigation goes to the system browser. Nothing is asked.
- **One screen**, or no popup support: `open` answers `one-screen` and opens nothing, so the Space presents in its own window as before.

The hook ships in the host-provided toolkit, so a Space that uses it needs a Portal and Desktop release that carries it before it publishes.

### Database property types

| Type | Description |
|------|-------------|
| `title` | Primary title field (required, one per database) |
| `text` | Plain text |
| `number` | Numeric value |
| `select` | Single select from options |
| `date` | Date value |
| `checkbox` | Boolean |
| `people` | User reference |
| `secret` | Pointer to a credential held outside the database |

**Value limits on native writes.** Every native insert and update, including `LOCAL_NOTIS_DATABASE_UPSERT_ROW` and generated `UPSERT_<slug>` writers on a Space database, validates values in `server/lib/native_data_values.py` before its transaction. `text` and `rich_text` values hold up to 2,000,000 characters, the same ceiling as a record body's `content_markdown`, so Skills that store long JSON run summaries or provider receipts keep working after their database moves into Spaces. `title`, `url`, `email` and `phone_number` values, and the `title`, `icon` and `cover` columns, stay at 16,384 characters. An over-long value is refused with `invalid_database_values` and a message naming the limit. The numbers come from production on 2026-10-01: the largest stored `rich_text` value was 1,069,376 characters (a provider receipt; `seo_runs.Summary` held 371,738), p99 was 371, and the largest title was 2,248. Hosted MCP calls keep their 128 KiB argument cap, so values this large arrive through the CLI or in-app agents. No database constraint repeats these limits. Derived copies stay bounded: automation trigger payloads and both memory serializers (Supermemory native documents and Space memory) keep the first 16,384 characters of a longer value with a truncation marker that gives its full length, and in-app agents see at most 12,000 characters of any tool result.

**`secret` is metadata only.** The platform never stores or returns secret material. A secret property holds `{reference, status, metadata}` — the credential's name, its lifecycle state, and non-sensitive details — and every read path replaces even that with a redacted stub (`{present, reference, status, metadata}`). Anything else sent on a write is dropped, and a non-conforming value is stored as `null` rather than kept. There is no value-resolution mechanism yet: declaring a secret property records which credential a row points at, it does not make the credential readable.

> **Deploy order (no migration needed).** The server must ship before any app declares a `secret` property. Older servers normalize unknown property kinds to `rich_text`, so a schema pushed to a pre-`secret` server silently degrades the property to plain text and stores whatever the write path sends verbatim.

---

## CLI Command Reference

The CLI command specifications own the exact options: see
`packages/cli/src/command-specs/spaces.js` and the generated
[CLI reference](../packages/cli/README.md). The `notis spaces` group includes `list`,
`get`, `init`, `pull`, `inspect`, `build`, `verify`, `preview`, `promote`, `abandon`,
`deploy`, `action`, `viewer-read`, `links`, `aliases`, `grants`, `navigation bind`,
`resources name` and the `store` commands.

Space builds run the canonical `vite build --configLoader runner` script with the CLI's
own Node executable (`packages/cli/src/runtime/confined-space-build.js`). The bundle is one
`app.js` ES module plus `app.css`.

## Space delivery

Workspace runs published Space revisions only. Local and cloud agents use the same
workflow. A request to create or edit a Space's source authorizes publishing that Space
after checks pass. Explicit read-only, preview-only or no-deploy requests stop at local
artifacts and checks. Store publication always needs separate explicit approval.

1. Read the exact Space with `notis spaces get` and pull its current source into an empty
   directory with `notis spaces pull`, which also writes its linked resources and Skill
   folders (see
   [Source, links, Skill folders and the lock file](#source-links-skill-folders-and-the-lock-file-r5-decision-10)).
2. Edit the source, then run `notis spaces build` and `notis spaces verify`, which renders
   the frozen build with offline fixtures and validates its current action
   authorizations without executing actions.
3. Publish with `notis spaces deploy` against the same Space (`--space-id`), with a
   retry-safe `--request-id`; it updates only that Space and never its siblings or the
   Store. To review first, `notis spaces preview` seals a checked candidate and returns its
   preview link; `notis spaces promote <release-id>` then publishes that exact revision,
   or `notis spaces abandon <release-id>` closes it.
4. Read back the published revision and open the Space in the actual Portal. Report
   **failed before publication**, **published but unverified**, or **outcome unknown**
   accurately, and never blindly replay an uncertain publish; reconcile its exact revision
   first.

## Design Guidelines

Space views should feel native to the Portal.

Preferred UI approach:
- **Use scaffolded components** (`@/components/ui/*`): do not hand-roll buttons or badges. Sections are `Section` and rows are `Row` from `@notis/sdk/ui`, not cards.
- **Use Notis theme tokens** -- `bg-background`, `bg-card`, `border-border`, `text-foreground`, `text-muted-foreground`, `bg-chart-1` to `bg-chart-5`. `notisViteConfig` adds them to every Space's Tailwind build (`NOTIS_THEME_COLORS` in `packages/sdk/src/tailwind.ts`; a colour the Space defines itself wins), with any whole-percent opacity step (`bg-accent/10`, `bg-foreground/12`) on Tailwind 3 and 4.
- **Use the toolkit** -- `ListReader` for list-plus-reader pages, `BoardView` for items by stage (a Kanban board), `Section` for page sections and `Row` for rows, all from `@notis/sdk/ui`. The open record joins the top bar crumb through `ListReader` `crumbLabel`, or `useTopBarTitleLeaf(label)` on a Space's own layout (see the [notis-spaces design reference](../server/skills/notis-spaces/references/design.md)). The design defaults in the shipped skill (`server/skills/notis-spaces/references/design.md`) are enforced by `notis spaces build` through `server/config/notis_app_design_rules.json`; the only override is an inline `notis-design-allow` directive with a reason.
- **Space SDK stays current**: every Space build, scaffold and `notis spaces pull` mirrors the Space SDK shipped by the running CLI into the Space's `packages/sdk` (the host-module types plus a Node-only runtime for the Space's own tests; see [Space SDK runtime contract](#space-sdk-runtime-contract-protocol-2)).
- **Assume the portal provides theme tokens on the view host** -- Space views should feel native by consuming those tokens inside the shadow tree, not by restyling the portal shell.
- **Keep layouts compact and dashboard-like** -- cards, tables, sections, badges. Not marketing-site heroes.
- **Use Phosphor icons only** with the `phosphor:` prefix. Never emojis.
- **Respect the host theme** -- do not hardcode dark/light mode or create app-specific palettes.

Avoid:
- custom marketing-site visual languages
- hardcoded app-specific dark/light themes
- raw hand-rolled primitives when scaffolded UI components already exist
- full-screen gradients, glassmorphism, bright neon palettes, or raw HTML controls

If a screen looks like a standalone microsite instead of a portal tool, it is too custom.

---

## Non-Negotiable Invariants

These rules are the canonical platform assumptions:

1. **Vite + React only**: no Next.js, no custom server.
2. **ES module bundle**: `notisViteConfig()` produces a library-mode bundle with React externalized; a Space bundle also externalizes `@notis/sdk` and `@notis/sdk/ui` (see [Space SDK runtime contract](#space-sdk-runtime-contract-protocol-2)).
3. **Component rendering**: every Space view renders as a React component in the same Shadow DOM host. No SDK iframe runtime.

   **Trust boundary:** Shadow DOM isolates styles, not JavaScript or credentials. A loaded SDK bundle shares the Portal browser context. The portal mounts each view into a shadow-scoped surface and injects the runtime provider itself.
4. **HTTP bridge for data**: SDK operations use the authenticated runtime bridge; sizing and navigation stay in the shared host.
5. **Declared access only**: a view reaches only the actions, reads and capabilities its Space declares, enforced server-side (see [What a view declares](#what-a-view-declares-v4-path-params-shows-memory-chrome-markdown) and [Provider actions](#provider-actions-one-sealed-issuer-grant)).
6. **Phosphor icons, not emojis.**
7. **`notis spaces deploy` is not Store publishing**: it updates one Space; Store publication is separately approved.
8. **Portal-owned sidebar trees are structural**: agents must not replace a portal-owned sidebar with custom in-view navigation as a workaround.
9. **Portal globals are unsupported**: views must not rely on `window.__NOTIS_RUNTIME__`, portal DOM hooks, or global DOM portals such as `createPortal(..., document.body)`.

### Anti-patterns: NEVER do these

- **NEVER assume publishing creates databases**: create or update databases through native Notis tools first, then link them.
- **NEVER bypass the CLI workflow by stitching together low-level save calls**: use `notis spaces pull`, `build`, `verify` and `deploy` (or `preview` and `promote`).
- **NEVER treat `notis spaces deploy` as Store approval.**
- **NEVER explore server code or tool schemas to invent an alternative publishing workflow**: use the Notis CLI.
- **NEVER replace a portal-owned sidebar with a custom in-view sidebar because a preview looks wrong**: escalate it as a platform issue.
- **NEVER invent a custom visual language**: views should look like a natural extension of the portal.
- **NEVER hand-roll buttons or badges when the SDK already provides them.**

---

## Testing

1. **Build validation**: `notis spaces build` must succeed without errors.
2. **Offline render verification**: `notis spaces verify` must render the frozen build with offline fixtures and pass its action-authorization checks.
3. **Preview before publishing when reviewing**: `notis spaces preview` returns an authenticated preview link of the sealed candidate.
4. **Post-publication check**: open the published Space in the actual Portal; a passing offline check alone does not prove the published bundle rendered there.

---

## Where To Look In The Repo

Use these files when you need implementation detail after reading this doc:

- [AGENTS.md](../AGENTS.md)
- [server/skills/notis-spaces/SKILL.md](../server/skills/notis-spaces/SKILL.md)
- [packages/sdk](../packages/sdk)
- [packages/cli/src/command-specs/spaces.js](../packages/cli/src/command-specs/spaces.js)
- [packages/cli/src/runtime/space-platform.js](../packages/cli/src/runtime/space-platform.js)
- [packages/cli/src/runtime/space-source.js](../packages/cli/src/runtime/space-source.js)
- [server/lib/sandbox_common.py](../server/lib/sandbox_common.py)
- [server/routers/portal_spaces/_1_code/entry.py](../server/routers/portal_spaces/_1_code/entry.py)
- [server/lib/space_presentation.py](../server/lib/space_presentation.py)
- [server/lib/space_navigation.py](../server/lib/space_navigation.py)
- [server/lib/space_store.py](../server/lib/space_store.py)
- [portal/src/components/apps/AppViewRenderer.tsx](../portal/src/components/apps/AppViewRenderer.tsx)
- [portal/src/components/spaces/PersistentSpaceViews.tsx](../portal/src/components/spaces/PersistentSpaceViews.tsx)
- [portal/src/lib/appBundleLoader.ts](../portal/src/lib/appBundleLoader.ts)
- [portal/src/lib/spaceRuntimeBridge.ts](../portal/src/lib/spaceRuntimeBridge.ts)

---

## Agent Guidance

If the task is conceptual, start with this document.

If the task is execution-oriented, read this document first and use the `notis-spaces` skill second.

If the code seems to disagree with this document, treat this file as the intended platform contract and verify the specific implementation detail before changing behavior.

## Instant-view lifecycle and cache ownership

A signed-in view whose runtime receives `space_changed` retires its transport and pending
read generations while retaining the snapshots already on screen. The host rechecks current
access before offering Reload, including when another update was already waiting. Reload
alone mounts the new presentation. A denied check, sign-out or actual revocation clears the
held cache and removes the view; late answers from the retired runtime cannot restore it.
Anonymous Sites keep their strict revocation path. Asset recovery and an outdated client
also retain a mounted view's local draft state; a client update is an explicit action.


`AppOpeningBoundary` owns the entire host opening sequence (lazy route module, authorized descriptor, bundle and stylesheet). It shows no fake page or dashboard skeleton. A single small indicator appears only after 150 ms of continuous preparation; handing off between stages does not restart that delay. The indicator is a compact 28px pill in the bottom-left column shared with toasts and the connection pill (which stacks above it while this device cannot reach Notis): anchored to the bottom-left corner of the non-scrolling app-view viewport (`SidebarInset`) on desktop, and to the screen at the chat launcher's baseline below 1024 px, with safe-area and keyboard clearance, opaque inverse-theme colors, a 5px Notis-green pulse, and a scaled-down layered overlay shadow. Its label is “Opening”; the recovery state stays compact with “Still opening” and Retry. The pulse respects reduced-motion preferences. It sits above app content without covering the page with a blocking layer. After 20 seconds the indicator offers recovery. Once the real app has mounted, only the app owns missing-data placeholders. Isolated Store frames report render readiness to this same parent boundary; they do not display a second host loader. On a phone (under 36rem) a Space page that is opening also shows its Space's name, centred in the upper half of its frame and fading in after 150 ms, when the account's Spaces list holds that Space: words only, never a drawn shape of the page (`SpaceOpeningPlaceholder`).

While an uncached destination descriptor is pending, the previous route stays mounted and visible but inert. Its resource/item identity and path remain those of the displayed descriptor until the destination commits. This preserves the shell without allowing an old article's controls to act under a new article's context. Warm cached opens and background revalidation do not replace populated content.

### Opening with the last result of a provider read

A provider read through a saved remote MCP server (Lemlist, a SQL read, any `CUSTOM_*` or `LOCAL_MCP_*` read) takes seconds. While a signed-in Portal view opens, each cached read a view's query makes (`useActionQuery`, or `callAction` with `dedupe: true` called from a `useQuery` read) asks once with `freshness: 'stale_ok'`. The bridge knows the query because it runs each read callback with that query's key set; a cached read made outside a query, or after an `await` inside one, asks fresh. The server then answers with the newest settled result of exactly that read, marked `served_from: 'last_result'` and `stale: { age_seconds, completed_at }`, when all of these hold now (`server/lib/space_action_last_result.py`):

- the same signed-in person, Space, record, preview release, grant, action declaration and inputs, settled no more than 72 hours ago. Site and link visitors always ask the provider;
- the grant is a read-only remote MCP grant (not native, not a Composio toolkit, not PostHog);
- the receipt names the saved server's sign-in its call ran as (`provider_receipt.account_fingerprint`: a digest of the saved row id, its toolkit, the connected account and the stored key fingerprint, never a secret), and that equals the sign-in the server uses now. A new key, another account, or a Delete and re-add never shows the previous sign-in's data. The receipt names it only when the sealed execution ran as the route's own resolution; a call that resolved again records none, and a receipt without it never answers;
- `prepare_space_action` admitted the request with live access, grant and issuer checks, and the issuer's saved MCP server is still connected with the pinned identity and registered address (a database read, no provider call);
- the person ran no write in that Space that the result cannot reflect: no receipt of a non-read-only grant created after the read started or still running when it started.

Nothing new is stored. The result is the one the action receipt (`space_action_receipts`, App database, EU) already keeps; no provider call and no billing happen for that answer. When the result is 60 seconds old or more, the bridge (`portal/src/lib/spaceRuntimeBridge.ts`) asks the provider again right behind it; a younger result is shown as it is, so a page opened again within the minute asks its providers nothing (a rate-limited provider such as Render allows about 60 requests a minute). If the answer changed, it invalidates only the queries that read it, and their re-read gets that answer without asking the provider again; no other query of the view runs again. If that provider read fails, the bridge takes the last result away from those queries and shows the error (`NotisQueryClient.fail`), so an old result is never shown as current. The opening ends at the person's first trusted press, key or click (screen readers and voice control activate with a click), at any write, or 15 seconds after the view mounted. After that, every read is fresh. `callAction(id, inputs, { fresh: true })` or `useActionQuery(id, inputs, { readOnly: true, fresh: true })` never takes a last result and never joins a read that asked for one, so use it for a check made right before a write. Imperative reads (`callAction` without `dedupe`) are always fresh, because they have no way to receive the newer answer. A server that predates `freshness` refuses the key with its unknown-key refusal, and the bridge then asks every read fresh for that page; any other refusal of one read is that read's error and is never sent again.

A read made outside a view query can instead say how old an answer it accepts is: `useAction(id).call(inputs, { readOnly: true, dedupe: true, maxAgeSeconds: 60 })`, sent as `max_age_seconds`. The server answers it with the person's own result of that exact read completed within that window, checked exactly as above, and asks the provider only when there is none; nothing refreshes it, because it is the answer. A page opened again after its reads answered, within the window, then costs a rate-limited provider nothing (the Platform Health Space's Render reads). The rules are in SPC-400 and `SpaceActionOptions.maxAgeSeconds`.

The lookup reads `space_action_receipts` through the partial index `space_action_receipts_last_result` (`space_id, actor_user_id, action_id, grant_id, input_digest, provider_completed_at DESC` where `status = 'succeeded'`).

The action route's own checks also run once instead of three times per provider read. The sealed execution reuses the request's live resolution for the same issuer, made less than 10 seconds earlier, for Composio actions only (`SpaceToolAction.freshly_resolved`). The post-call connection recheck runs alongside recording the outcome. A resolution reads the issuer's Composio accounts and the tool schema together.

Identical page reads that start at the same moment share one provider call (`server/lib/space_shared_reads.py`): several pages of one Space opening together, through the same grant, saved remote MCP server, known sign-in and arguments, ask the provider once within one server process, and each keeps its own receipt, access check and settlement. A read joins only a call younger than 3 seconds with no write through that server since; an answer that failed or reports usage, or a call that raised, is asked again by each joiner itself. The CLI, agents, renders, Site visitors, writes and paid calls never share.

App-view database queries include document bodies by default. Lists that only need titles and properties can explicitly use `useDocuments(slug, { includeContent: false })`: the runtime projects metadata columns and returns null body fields, while keeping authorization, filtering, sorting, and pagination unchanged. Metadata and full-content query caches are separate. Open records still use `useDocument`; full-body search must request full content when needed. This opt-in does not change generic database-tool responses or existing apps.

Clicked destinations and back/forward navigation start their authorized lightweight descriptor in parallel with the lazy route module. These foreground preparations run at foreground priority, so they are never held behind the speculative queue’s concurrency limit, and they share the same scoped descriptor/asset promises. Every SDK bundle uses the same loader and Shadow DOM mount. Host-provided rich-text and Markdown editors load on demand, with an editor-local accessible placeholder, so non-editor views do not wait for editor code.

Retained hosts keep a stable DOM order independently of their LRU order, preserving the Shadow DOM and mounted React shell. Bundle modules, styles and reads remain scoped by account, environment, app/report identity, release and effective permissions. Per-request cache keys include the route context. A report document's reads are scoped to that document, so moving to another report must not reuse its reads. An app route's reads carry only the app and route, never its deep-linked `?resource=` id, so moving between resources keeps the same cache instead of emptying the view and refetching every read. Tool reads are keyed by their exact arguments; a custom `useQuery` read that depends on the resource must include it in its key, as the [design guide](../server/skills/notis-spaces/references/design.md) requires. All SDK bundles receive theme tokens and Portal contexts through the same host. There is no separate iframe host, postMessage SDK bridge or iframe-specific editor overlay.

A Space's code runs in the page's own JS realm, so the host bounds what one view can cost before any bundle
evaluates (`portal/src/lib/hostGlobals.ts`, Portal and Sites): `packages/sdk/src/frameGuard.ts` stops a render loop
that books itself several times per frame from multiplying, and `packages/sdk/src/gpuGuard.ts` keeps WebGL canvases
within a budget for the device, releases the ones taken out of the page and pauses loops out of sight (PRF-260). They
cannot interrupt a view that blocks the main thread or fills the JS heap, and a canvas still in the page is let go
only when its code listens for `webglcontextrestored`.

Space transport lifetime follows current account/source/access/record authority,
not cosmetic selection or chrome callbacks. Selection still updates the frame
and active draft/navigation boundary without remounting its local UI. A
URL-parameter change (a record or param picked inside the view) keeps the
already-resolved same-authority frame mounted, visible and usable with its last
authorized params while the server resolves the new link; the new params then
reach the mounted view in place, through the SDK runtime context. New params
enter only after resolution; refusal removes the old frame, and account, Space,
record or source/access-generation changes do not inherit its local state.
Converted views wrap each page in a record wrapper that reads the picked record
through the Space's declared read-only `lookup_record_<database>` action and shows
only a skeleton until that read has data. So that picking a record never blanks the
page, the host (`usePreparedSpaceParams`, `spaceRecordLookup.ts`) starts that exact
lookup (same action, input and SDK cache key) when the view navigates, alongside the
link check, as a direct read (`queryClient.fetch`, joining a read already in flight),
never through the shared speculative prefetch queue, and holds new params whose lookup is not cached yet for at most four
seconds while it is read; the view keeps its last params meanwhile and then switches
in one step. Only a declared read-only lookup is ever started; params with nothing
to read pass through in the same render.

Each view of a Space is its own retained frame (`PersistentSpaceViews.tsx`, at most
three). A frame shown again after another view of the same App family (its Space and
the sibling views sharing its parent Space) starts with an empty top-bar search: its
app's `onChange('')` runs before the search is restored, as Beta's remount of the
App page did, unless the address it returns to carries that exact search text. Its
data stays warm. Only real navigation counts (`spaceViewReturns.ts`): a frame hidden
while the session is checked again (a token refresh), or shown again after another
App, the Manager or an ordinary page, keeps its search, as Beta's retained App shell did.

Space view opening mirrors the App path. While a view is authorized and read,
the Portal shows only the shared opening indicator; the view's own loading state
is the only skeleton. `spaceViewCache.ts` remembers, per session and for at most
ten minutes, the server's link resolutions, landings and presentations: a
remembered view paints at once and is checked again in the background, and a
presentation whose signed bundle links expire within a minute is read again
rather than mounted. When the Portal opens a link (`resolve-view`), an optional record
param that names no record the person can open (unknown, deleted, private or malformed,
all alike) is left out and listed in `unavailable_params`; the view opens without it and
the Portal says once that the item is no longer available, as Beta opened the list.
Required record params, the record a record link selects, and every other caller of
`resolve_view_target` (renders, memory, agents) keep the strict refusal. An archived
Space opened from an old link shows an Archived badge and, for its Editors, Restore:
`POST /portal_spaces/unarchive {space_id, revision}` (`spaces_service.restore_space`)
runs `restore_notis_space` in one transaction, with the structure lock, Editor check
and revision guard archiving uses. It also restores every descendant (through
`parent_space_id`) archived with the Space, that is carrying its exact `archived_at`:
a converted App archives its top-level Space and each page with one timestamp, so the
whole App comes back, as Beta's restore did. A page archived on its own stays archived.
A metadata update with `archived: false` takes the same path (alone, not combined with
other changes). The page shows the restored Space at once (no second Restore with the
old revision) and reloads; both directions write a `[Spaces audit]` log line.
A first open (and a background preparation) asks
`POST /portal_spaces/open {url}` once instead of resolve-view, then get (once per
default page), then presentation: the server (`server/lib/space_open.py`) runs
those same functions for the same signed-in person, reads the landing of the
Space a single-id link names (or, for a view link with a record, that view with
that record) while the link is checked, and keeps it only when the answer names
exactly that Space and record. A landing's sidebar and, for a Space that shows
itself there (a record, or no default page), its presentation are read together
once `get` answered; a landing read before the link answered reads its
presentation's rows meanwhile but signs its bundle and keeps it only after the
answer named it, so a refused link never signs or returns one. `get_space` reads a
signed-in person's Space grants that an action can name (never cloud computer
approvals) alongside its access check and, when they have at most three live
issuer and record pairs (`EARLY_ISSUER_CHECKS`), checks those issuers alongside the
release and its assets; with more, or for a Site or link read, it checks only the
pairs the published actions name, one after another. An action naming a grant the
early read left out is decided by its own read by id; the same rows and checks
decide its actions. The sidebar layout reads legacy aliases only when the person's
settings hold a legacy layout, then the App's pages with its route lists; an open
reads those settings once, alongside the link check, for every landing it reads.
Only a root Space's open also reads its own root alias (its App and Set up entry).
It follows the person's primary page or the Space's
default, and also answers the default page's own link. Publishing or promoting a
presentation release clears the Space's default page (an audited
`update_notis_space_metadata` at its current revision, after the publication
commits), so a former folder published as a page opens on that page; the Portal
does not offer "Open by default" on a parent with its own page. The link check runs in one
native read scope (`native_read_memo`): the record a record link names and the
record param it fills are read once, and its record and schema are read together.
For a view-plus-record link, the person's views of the record's database are asked
as soon as its routing hint answers, and the view the link names is asked alongside;
once the hint names the record's database, the record and its schema are read
through that view's binding into the read memo, so the record path answers both
from it (one record read in all). These are the record path's own reads for the
same person, used only when the link does not name a Space; the named view's
refusal check reuses that view's early answer instead of asking again, and it and
the final recheck of the chosen view after every record read still decide. The
early ask of the named view is the one extra catalogue read such a link makes
when its last id turns out to be a Space.
The first open of a page load starts before the Portal boots: a document-head
script (`portal/src/lib/spaceOpenPreload.ts`, like Beta's App view preload) sends
the same request with the stored session's own bearer for a view link (never
with a token within two minutes of expiry, which supabase-js would refresh as
the Portal starts). Once it answers with a presentation, the script also fetches
that bundle's code (`appBundleLoader` takes it by its exact https link) and
preloads its styles. While the Portal still checks the session, a page on a view
link takes that open (`adoptSpaceOpenPreload`, only for the same bearer, link and
API, and with the same limits as below; nothing mounts before the check allows it)
and fetches the Space surface code; a frame mounted after that code loaded renders
it without suspending, so the view shows as soon as the check passes. Taking it
never asks anything (an early open that failed or answered too long ago leaves the
view to ask itself once it mounts), keeps a refusal for the view's first open of
that link (shown without asking again, within the same three seconds), and is not
the view's open: background reads still wait for the view to start, and its first
reads count from when it mounts. `openSpaceLink` takes it only for the same bearer, link and
API: while it is in flight, within the same 20-second limit as any Space
request measured from when it was sent (the script also aborts it then), or
once answered, only within the three seconds a foreground read reuses an
answer. A 4xx it answered keeps its status and error body and is raised as
is, without asking again (an older API's 404 `not_found` falls back to
resolve-view at once); only a network failure, a 5xx or a request past its
limit leaves the Portal to send its own, and a cancelled open stops waiting at
once. A refusal is the link's
refusal; a landing or presentation that fails is left out and the Portal reads
it itself, so its error shows as before. The Portal keeps an answer only when it
is complete and consistent (same Space, record, revision and runtime, usable
bundle links); an API without the call answers 404 `not_found` and the Portal
falls back to resolve-view for that session for five minutes, then tries the
call again. The presentation reads its release, journal and the
re-read of the Space together, signs both bundle files together, and hands out a
bundle link signed in the last 55 minutes again (one-hour links, matching legacy
App views, with at least five minutes left for loading; the browser and asset
cache then reuse the bytes). Only compiled code is signed, not data, and every
open still checks the viewer's current authority. On its way through the API an open
(like every Portal request) waits only for what decides access: a sign-in the
60-second validation cache has not seen yet is checked by Supabase first, and only
then is the linked Notis user read, for the auth user Supabase returned
(`portal_auth`, only the user id unless the user row is needed); a token Supabase
refuses never reaches that service-role read. The log decoration (email, beta)
never holds a request: a missing or expired entry is refreshed in the background,
so a person's first request in a process logs with the user id only. Supabase
connections (PostgREST and the sign-in validation) stay pooled 25 seconds when
idle (`SUPABASE_KEEPALIVE_SECONDS`, half the edge timeout one probe measured,
because these pools also send writes that are never retried), so a page load
within 25 seconds of the last one on a quiet server does not open a new TLS
connection for each parallel read. A record page's presentation is
the Space's record-independent presentation plus that record as context: once
the session holds it for a Space, a record link reads only its landing (`get`,
which the server authorizes per record) alongside the link check, and the Portal
builds the record's presentation only when Space, revision and runtime (access
scope, actions, bindings) are identical and the presentation is not a Site's.
Background reads wait for the open view (`whenSpaceViewsSettled`, at most 60
seconds): for it to land, then for the view's own reads (its lists, actions and
viewer reads, counted by the runtime's `spaceViewFetch`: those started while it
opened or within four seconds after, and every read started while another of them
is in flight or within one second after the last one ended, so a dashboard that
reads its cards in waves holds them until its last card; a view that starts none
within 1.5 seconds lets them go). The sidebar reads a collection page's records
only for rows it shows: once when the row shows (a row shown as the page loads
after the open view's reads; a row the person reveals, by expanding it or the row
it sits in, at once, as Beta's sidebar read an expand, with a placeholder until
the records land), again on a change (a change made here or a live signal, also
one made while the row was not shown: each page's records remember the change
they were read for) and when the person returns to the window (focus, or shown
again after being hidden), at most once a minute per page; never for every
collection of the tree, on a timer or because the list was re-read. Once a view's
reads finished, the one view most likely opened next is prepared in the
background (the next sibling in the person's sidebar order, else the one above,
else the first child; pages hidden by design are skipped): one open request for
its link, landing and
presentation, plus its bundle bytes, never module evaluation or data. An admitted
read can finish under unchanged authority; a late navigation or prepared draft
cannot replace a newer selection. `SpaceNavigationCancelled` is a typed UI
cancellation, not an action failure or receipt. It survives frame serialization;
sources release only the current canceled selection and resynchronize with host
state. Do not classify cancellation by matching an error message or let an older
request clear a newer error. Current authorization and network failures remain
visible, and true authority changes retire old transports/results.

Retained component-host wrappers must preserve a definite `height: 100%` and must not flex-shrink. Otherwise the renderer's percentage-height chain resolves to content height and split layouts stop above the viewport bottom, especially with short skeletons or empty states. Do not position these wrappers: the opening pill anchors to `SidebarInset`.

For split-view sizing changes, check the real Portal with delayed initial reads and again after content resolves, including a resize. From `portal/`, run `node scripts/smokes/check-split-app-viewport.cjs --session <named-browser-session> --app-id <view runtime id> --state loading` (then `--state loaded`). The read-only check verifies top, bottom and horizontal viewport boundaries plus desktop pane heights; it fails if the requested loading state is absent. Standalone app-harness screenshots do not prove the Portal's parent-height chain.

The shared Shadow DOM frame supplies a definite content-panel height for every app provenance. App panes opt in to full-height layout; normal document pages retain natural overflow. Verify both top and bottom pane edges, tall-to-short resizing, resource changes and long-content scrolling in the actual Portal, not only a standalone harness.

The SDK cache reads successful snapshots synchronously, including empty arrays and null documents. `loading` denotes a missing initial response; `isFetching` also covers background refresh. Query keys include exact arguments. The host scopes caches by account/session, API environment, runtime app, bundle version and effective permissions. Query clients retain at most 100 idle entries each, 24 recent app/route/report/permission scopes; route detail and asset caches are bounded separately. Active subscriptions pin entries until detached. No persistent offline storage is introduced.

Descriptor and asset reads have a 15-second deadline. SDK cached reads default to a 30-second deadline, expose a scoped error on expiry, and retain any successful snapshot. Deadlines do not replay callbacks or mutations; late results cannot replace a successful retry. A tool call inside a custom read must itself carry `readOnly: true` (the outer `useQuery` option does not implicitly classify nested calls). Prefer `useToolQuery` for a simple tool read; it forwards that classification. An unmarked generic SQL/tool call invalidates app queries after completing, which makes it unsuitable inside a cached read and can invalidate its own result before commit.

Returning to a retained app after the default 30-second freshness window invalidates its mounted reads after paint, for every app provenance. Cached content stays visible while they refresh; retaining the shell must not bypass refresh merely because its hooks never remounted.

Mounting or navigating to a view honors the descriptor cache's 30-second freshness window. Realtime changes, app changes, asset errors and explicit retry force an authorized descriptor refresh; merely finding cached content does not force a redundant request. This does not change runtime-call authorization or the account, version and permission cache boundaries.

Storage-backed runtime descriptors batch uncached JavaScript and stylesheet signing into one private-bucket request. Existing per-path URL cache expiry is unchanged; configured external URLs bypass signing, cache hits avoid storage calls, and a single miss uses single-file signing. Batch responses are matched by path, not order. A per-file error does not discard other valid URLs; failed/malformed results are not cached, and transport failures do not fan out retries. App authorization still runs before descriptor construction.

Runtime execution discovers only the requested provider family. Its partial descriptor cache is keyed separately from a complete tools/list response, in addition to account, app, route and effective access hash; concurrent requests in the same scope share discovery. This only narrows discovery work: exact declared names, live app access, connected-account scope, surface policy, credit gates and billing remain enforced. App tool discovery/execution omits separate integration-logo metadata requests because app descriptors do not expose those icons; account and label resolution are still live. Other discovery surfaces retain logo metadata and use exact provider slugs for API requests. Runtime detail/route-list reads also skip signing Store screenshot URLs; app-detail and Store consumers retain media signing by default, and runtime bundle JS/CSS URLs still use the authorized signing path.

Writes, realtime and explicit refresh advance generations, so neither the query cache nor transport deduplication may reuse a pre-invalidation response. Access loss and confirmed auth transitions permanently retire old clients and clear evaluated bundle state. Signed URL renewal updates transport without resetting a healthy shell or stylesheet; asset failure requests fresh authorized URLs. Stale bundle completions and old-route Store publishers cannot commit into the current destination.

Installed app changes invalidate authorized descriptors and permission-scoped reads. Local source edits do not publish discovery events or alter mounted release state.

Hover/focus and newest-first chat-link preparation fetch authorized light destination descriptors and asset bytes without evaluating Store code in the Portal. The speculative asset snapshot cache is bounded to 48 entries / 16 MiB and cleared on session/app invalidation. App-owned `useQueryClient().prefetch` calls share a two-slot queue with host preparation. Only small explicitly read-only requests qualify; full collections, provider sweeps, fan-out aggregates and mutations remain foreground actions.

The shared document/history/save and recent-chat preparation contract is owned by the Portal navigation code under `portal/src/`.

The canonical UI/authoring contract and cached-read examples live in [the shipped Notis apps skill](../server/skills/notis-spaces/references/design.md#loading-empty-and-error). The CLI scaffold and bundled SDK source mirror that contract. Release the compatible host/SDK before deploying Spaces that rely on this behavior; this migration itself does not authorize package publication or deployment.

### Loading measurement objectives

Use public UX response-time objectives, not a private competitor account or an assumed Notion SLA:

| Navigation state | First real app skeleton or content | Initial view fully loaded |
| --- | ---: | ---: |
| Cached return | 100 ms | 1,000 ms |
| Uncached app | 1,000 ms | 2,500 ms |

These are engineering targets, not a statement that every app already meets them. The response boundaries are informed by [NN/g's 0.1 s and 1 s guidance](https://www.nngroup.com/articles/response-times-3-important-limits/); [Google's good LCP threshold is 2.5 s at p75](https://web.dev/articles/lcp). Full data readiness is a stronger condition than LCP, so do not present the two metrics as equivalent or claim a Notion comparison from them.

Measure the first app-owned skeleton separately from the host opening indicator. An absent skeleton is N/A, not zero. Record visible app readiness and outstanding/background requests separately; silent revalidation must not erase the fact that cached content was already usable. Errors, missing releases and timeouts are not successful loads. Inventory every manifest route and list apps with no routes explicitly.

Keep browser-download-cold launch, page-session/app-cache-cold navigation and retained cached returns as separate cases. State whether the surrounding shell was settled before navigation, preserve app release/build identities, and use the same protocol before and after. One sample per route is a diagnostic sweep, not repeated-run or field-percentile evidence. Record sample counts and report the slow routes alongside aggregate values.

SDK-owned query failures use `packages/sdk/src/queryErrors.ts` (EN + FR). The hooks
format their messages from `runtime.context.locale` when rendering, so changing
language translates an already-cached error without replaying a read. Stable codes
and developer diagnostics remain on the error; server/action refusals retain the
host bridge's translated messages and receipt metadata.

### Scaffold styling

New CLI scaffolds use Tailwind CSS 4 with `@tailwindcss/postcss`.
`app/globals.css` is the only Tailwind entry point: it explicitly loads
`tailwind.config.ts` and scans app, component, library and bundled SDK sources.
The retained config owns Notis theme tokens and the animation plugin. SDK
`styles.css` is framework-neutral CSS on injected Notis variables; it must not
start a second Tailwind compilation or depend on the consuming app's `@apply`
context. Its shell rules (`*` border colour, `[data-notis-app-root]`, split panes,
sections) live
in the native sublayer `@layer components.notis-sdk`, after a repeated Tailwind 4
order statement (`@layer properties, theme, base, components, utilities;`, Tailwind 4's
full order including the `properties` layer of its `--tw-*` fallback reset), so a page's
utilities (`p-4 sm:p-6`, `border-red-500`) override them. In Tailwind 4 apps they also
override preflight, whichever stylesheet loads first; leaving `properties` out would make
it the strongest layer when the SDK stylesheet loads first, and its reset would then beat
utilities (shadows, rings, transforms) in browsers that use the fallback. Tailwind 3 emits
preflight, components and utilities unlayered, and unlayered rules beat every layered
rule: there its preflight (`button` and list resets, `*` border colour) wins over the
shell rules, so a Tailwind 3 app that puts a shell class on a `button`, `ul` or `ol`
restates the background and padding it needs. Never use bare Tailwind-owned
`@layer base` / `@layer components` blocks: Vite processes the SDK import
independently, and Tailwind 3 rejects those blocks without matching `@tailwind`
directives in that same stylesheet (a dotted sublayer name passes through). Keep its canonical `packages/sdk/src/styles.css` and bundled scaffold
copy synchronized. Existing apps may retain their older Tailwind build.
The SDK's `notisTailwindContent` Vite helper registers its sources with an
additional CSS `@source` directive for Tailwind 4 imports. For existing Tailwind 3
`@tailwind` entry points it retains the temporary configuration wrapper. Both
paths preserve the author's configuration and PostCSS plugins; neither rewrites
the app's source files.

## Independently authored reports and passive feedback

SDK reports use this same Shadow DOM renderer with a viewport-height frame and natural vertical scrolling for long pages. They retain their document/revision identity, declared-tool permissions and explicit action confirmation. Host document editors remain unavailable to report code; edits use declared tools. Plain HTML is a separate document format, rendered in `HtmlDocumentFrame`, not a second SDK app runtime.

App views retain their shared implementation across records; reports do not deploy or replace that implementation.

### App stylesheet root parity

Built styles scope document-level defaults to both `:host` (Portal shadow DOM)
and `[data-notis-app-root]` (the standalone verification harness). The harness
mount carries that attribute. Preserve Tailwind theme variables at both roots;
host-only variables silently remove spacing, typography and controls in previews.
Global `html` and `:root` selectors remain forbidden in deployed bundles.

## Embedded SDK build ownership

`packages/sdk/` is the only authored SDK source. The CLI build generates `packages/cli/dist/sdk/`, which is included in the published package and used for scaffolding/refresh. Host-only presentation mounting stays in the canonical SDK and CLI host bundle, not in an app's public embedded SDK. Refresh retires only known unmodified copies; modified extra files remain visible to the normal boundary validator. Do not restore an authored copy under `packages/cli/template/packages/sdk/`. The public CLI mirror receives the canonical `packages/sdk/` source so its builds remain self-contained.

### Space SDK runtime contract (protocol 2)

Spaces never bundle the SDK. The host provides it like React, so the Portal, the Site
and every mounted Space share one module instance (one store, one keyboard engine, one
layer stack).

- **Bundle imports.** A Space bundle may import only `react`, `react/jsx-runtime`,
  `react-dom`, `react-dom/client`, `@notis/sdk` and `@notis/sdk/ui`
  (`NOTIS_SDK_HOST_MODULES` in `packages/sdk/src/runtimeModules.ts`). `@notis/sdk/words`
  is bundled; `@notis/sdk/config` and `@notis/sdk/vite` are build-time only.
  `@notis/sdk/interactions` and `@notis/sdk/styles.css` no longer exist. The CLI refuses a
  bundle that imports anything else from the SDK or carries SDK code
  (`assertSpaceBundleUsesHostSdk`).
- **Host globals.** Before any Space mounts, the host sets `window.React`, `ReactDOM`,
  `ReactDOMClient`, `__ReactJSXRuntime`, `__NotisSDK` (the `@notis/sdk` namespace) and
  `__NotisSDKUI` (the `@notis/sdk/ui` namespace) from its own imports: the Portal in
  `portal/src/lib/hostGlobals.ts`, the Site in `portal/src/site/SiteHostGlobals.tsx`, the
  verify renderer in `packages/view-renderer/src/host.tsx`, the [sandboxed runtime](#sandboxed-runtime) in
  `portal/src/lib/spaceSandbox/shell.tsx` and the local harness in `packages/cli/src/space-harness-host.ts`.
- **Linking.** `rewriteBundleImports` (`packages/sdk/src/bundleModule.ts`) replaces each
  bare import with a shim that exports the names of the live host namespace. A name or
  module the host lacks fails before the bundle runs with `client_update_required` and
  `missing` (`specifier:name`); a host without the globals fails with
  `notis_sdk_host_unavailable`.
- **Toolkit stylesheet.** The host registers `packages/sdk/src/ui/toolkit.css` once and
  adopts it into every Space shadow root. The Portal serves a copy at
  `/embedded/toolkit.css` (written by `portal/scripts/build-toolkit-css.mjs` in every
  predev/prebuild hook) and loads it with `fetch`, because a global CSS import is merged
  into the Portal's chunks. A failed load never blocks the Space and is retried on the
  next mount. The verify renderer and harness inline the text at build time.
  The toolkit sits in the cascade layer `components.notis-toolkit`, after
  `components.notis-sdk` and before `utilities` (`TOOLKIT_CASCADE_LAYER` in
  `packages/sdk/src/ui/styles.ts`), so a Space's Tailwind 4 utilities (`hidden`, `px-6`,
  `md:flex`) override toolkit pieces the way they override SDK shell rules. A Space built
  with Tailwind 3 emits unlayered utilities and preflight, which would then beat the
  toolkit (its `button` reset among them), so each host passes the Space CSS to
  `toolkitCascadeFor` and adopts the toolkit unlayered there, as before. The Portal reads
  that from the parsed Space stylesheet (`setToolkitCascade` in
  `portal/src/lib/toolkitStyles.ts`); the verify renderer and harness from the snapshot CSS.
  A Space's own unlayered rules (element selectors such as `button { ... }` in its CSS)
  also beat toolkit pieces now; a Space scopes them to its own markup when it does not mean that.
- **Types and test runtime.** `packages/cli/scripts/build-space-sdk.js` emits `packages/cli/dist/space-sdk/`:
  declarations for the host modules, source for the bundled and build-time entries
  and their imports, no CSS, a class list (`src/tailwind-candidates.d.ts`) so the
  Space's Tailwind scan still emits the utilities the toolkit renders, and `dist/`, a
  Node-only build of `@notis/sdk` and `@notis/sdk/ui` under the `node` export condition
  for the Space's own tests. Views never load it: TypeScript reads `types` and a Space
  build externalizes both modules. The build fails if the SDK does not type-check. Every
  Space build, scaffold and `spaces pull` mirrors it into the Space's `packages/sdk`,
  removing every other file there, so `dist/` is rewritten on every sync. It is never
  uploaded: source collection skips `dist` folders and a pull refuses an archive with one.
- **Lockfile.** Each sync then keeps `package-lock.json` acceptable to `npm ci`: when the
  lock's `packages/sdk` record differs from the mirrored manifest, the CLI runs
  `npm install --package-lock-only --ignore-scripts` (lock only, `node_modules` untouched).
  If npm fails, offline for instance, the build or pull continues with a warning that
  gives npm's reason and asks for `npm install` once the registry is reachable; the next
  sync retries.

The embedded SDK copy in `packages/cli/dist/sdk/` described above is built by
`packages/cli/scripts/build-legacy-sdk.js`: every SDK source file outside the Spaces toolkit
(`src/ui/**`, `src/words/**`, `toolkit.css`), plus only the toolkit files that source imports,
without tests or host-only files. Its exports are `.`, `./interactions`, `./config`, `./vite`,
`./styles.css` and the `./ui` placeholder (`src/ui.ts`), and its dependencies are only the packages
that source imports. The copy passes the unchanged app boundary and design validators, which still
check every file under `packages/sdk`.

### Record components in Space views (V12)

The Portal injects first-party record UI through `runtime.ui`. Source uses stable native keys, not legacy
Document page URLs:

```tsx
import { DocumentEditor, RecordProperties, HtmlFrame, ReportFrame, ShareControl, SpacePageFrame } from '@notis/sdk';

<DocumentEditor recordKey={item} />
<RecordProperties recordKey={item} />
<HtmlFrame recordKey={item} />
<ReportFrame recordKey={item} />
<ShareControl recordKey={item} />
<SpacePageFrame href={slide.Page} title={slide.Name} className="aspect-video" />
```

`DocumentEditor` includes database properties by default (`showProperties={false}` when composed separately),
live collaboration, image/file upload, and native file/report viewers. The signed-in Editor's current published
Space must declare and link the record's database. Metadata uses native revision-checked writes; bodies use the
purpose-scoped collaboration service. Credentials, physical bindings and uploads stay in host closures, never
source props. Candidate preview authoring is unavailable until it can use exact declared preview actions.

`SpacePageFrame` shows another Space page live, for example the page a slide's Page property links to. The
Portal host (`portal/src/components/spaces/SpacePageFrame.tsx`) accepts only a Space view address of the
Portal's own origin (`resolveSpacePageFrameHref` in `portal/src/lib/spacePageEmbed.ts`: a path or full http(s)
link, no credentials, fragment, backslash or control character, and a path `parseViewPath` reads), keeps only
the view's safe params (no `settings`, `record` or private values) and adds the embed marker `notis-embed=1`.
The frame has no `sandbox`: the framed page is the Portal itself, with the viewer's same-origin session and
normal permissions, and it never reads the parent. Unless `interactive`, the frame is `inert`, unfocusable and
ignores the pointer, so the view around it keeps every click, key and swipe. Any other link renders a card
(title, path, the reason, Open page; an outside link opens in a new tab without an opener). Verify and build
previews have no host component, so the SDK draws the same card there and never loads a page offline.

A Portal document opened framed with the marker on a Space view address (all three are needed, read once from
the address the document opened with, `useSpacePageEmbed`) uses the `embed` protected presentation: only the
view, without sidebar, top bar, Settings, chat, connection banner, install and update prompts or PWA restore.
The same address opened on its own shows the full Portal. Framing is allowed for that address only:
`next.config.ts` sends `X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self'` on
the Space view rewrite pattern when the query has `notis-embed=1` and no `settings`. Every DENY entry
(OAuth consent, agent access, CLI codes, `/usage`, `/team`, `/referrals` and any `?settings=` address) stays
after it and keeps winning, and Portal pages that are not Space views get no framing header from the marker
(`portal/src/lib/nextConfigOAuthSecurity.test.ts`). Electron loads the Portal from its own scheme, which its
`frame-src` already admits, and exposes its bridge to the top frame only; the PWA service worker passes Space
view navigations, framed or not, to the network.

Inside a Space or app ShadowRoot these components (and the legacy `AppDocumentEditor`) add the Portal's
embedded stylesheet `/embedded/blocknote.css` once to that root. Its compiled Tailwind utilities only match
inside the container the Portal renders around them (class `notis-embedded-ui`, built by
`portal/scripts/embedded-editor-scope.mjs`, specificity unchanged), and the Portal theme variables and base font
sit on that container. The view's own elements keep the view's own stylesheet: a record pane never turns a
view's `md:block` into the Portal's `.hidden`, or its font into the Portal's. A component's `className` always goes
on that container (`portal/src/components/spaces/SpaceEmbeddedScope.tsx`), never inside it, so the view's
stylesheet alone decides it; `HtmlFrame` and `ReportFrame` fill the container their `className` sizes, and an
`HtmlFrame` without one fills the view's own element. Loading and unavailable placeholders, the report opener's
chrome and the HTML frame render inside such a container too, so they are styled in any ShadowRoot.

### Document page (`DocumentPage`)

When a record is the main content of a view (a note, a document), the view renders the whole page with
`<DocumentPage recordKey>` instead of composing `DocumentEditor`, `RecordProperties` and its own title. The
Portal draws Beta's document page inside the Space (`portal/src/components/documents/DocumentPageView.tsx`,
mounted by `SpaceDocumentPage`): breadcrumb ending in the record title, Saving or Saved status, the '...' menu
(always shown, as on Beta: Add cover, disabled while read only, plus the Space's `menuItems`), cover, icon picker,
32px title, the meta strip (Editable or Read only, type, database, created, updated) with the Configure panel
listing the properties, and the collaborative body with
presence, Beta's slash menu (none inside tables), no side menu and no link toolbar, in a 900px column. Title,
icon, cover and properties share one save queue that saves 1.5 s after the last change (Cmd+S at once, guarded
on leave); the page is read only until the live room has synced, as on Beta. The toolbar's visible status stays
Saving, Saved or Read only; joining or reconnecting the live room is an icon with its own label in a fixed slot.
Files open in their viewer under the header; HTML and reports show only the toolbar (breadcrumb, `actions`, Share,
'...' menu) above their frame (a record param's `page` rule opens them full screen before the view renders, see
[Record pages](#record-pages-page)). Archived and non-writable records get the same page read only, with no live
session. The record UI read requires a signed-in Editor (`space_record_ui._execution`), so a Viewer of the Space
gets the page's error state, not a read-only page, and Sites use their pinned record view.

Inside a Space's ShadowRoot the page's Portal utilities come from `public/embedded/blocknote.css`, unlayered and
one class more specific than the Space's own (`scripts/embedded-editor-scope.mjs`): a Space that ships Tailwind v3
(unlayered utilities and form reset) otherwise replaced them (the column lost its 48px gutter). Content the Space
passes in (`actions`, `aboveBody`, `belowBody`, a `layout`'s own elements) sits under `notis-embedded-slot` and
keeps the Space's styles; the parts a layout places carry the Portal's again.

```tsx
import { DocumentPage, usePrefetchRecord } from '@notis/sdk';

if (params.note) return <DocumentPage recordKey={params.note}
  breadcrumb={[{ label: t.allNotes, onSelect: () => navigation.toSpace(resource.id) }]}
  actions={<TrashButton />} onSaved={() => notes.refetch()} />;
```

Slots: `breadcrumb` (crumbs before the title, or `false`), `actions` (toolbar buttons), `menuItems`,
`aboveBody`, `belowBody`. Toggles: `share` (off by default; turn it on only where Beta shared the record),
`header` (`false`, or `{ cover, icon, title }`), `meta`, `properties` (`'panel'`, `'hidden'` or
`{ include, exclude, order }` by property name), `width` (`standard` 900px, `wide`, `full`), `readOnly`.
With `share` on, a page in its own Space's view is listed in the view's top bar Share panel and its toolbar
has no Share (see Site origin); shown in another Space's view, it keeps Share in its toolbar.
Callbacks: `onDirtyChange`, `onSavingChange`, `onSaved({ recordKey, title })` after each confirmed save. `layout`
receives the host-bound parts `{ Toolbar, Header, Meta, Properties, Body }` to rearrange them while one editor
session and one save queue stay in place; with a layout, Meta shows only its strip (the properties render once,
where the layout puts `Properties`) and `aboveBody`/`belowBody` are not drawn. `DocumentPageSkeleton` is the
page-shaped placeholder (same column, gutter, toolbar height and icon row, so nothing shifts);
`usePrefetchRecord()` starts a record's read once a row has been hovered or focused for 150 ms.

Loading follows the instant-view standard. The page's own read (which asks for the collaboration credential)
starts when the view renders it, not after the editor code. A record param that a DocumentPage has rendered is
remembered per Space revision in the browser (param names and the last read-only choice only); a later link
carrying that param starts the record's read and the editor code while the Space's own code loads. An editable
page's early read asks for the collaboration receipt, so mounting the editor does not compete with a plain read.
That opening belongs to this runtime's next page mount only: it is consumed once, including when it finishes
before the editor code loads, and expires after 30 seconds. Writes, body saves and sign-in changes invalidate it. Other record params (a folder, a highlighted
row of a view without a document page) never start a read or the editor code. Until the record is known the page
shows its skeleton, or the first answer of a read already in flight, never blank text. Snapshots are kept per
browser session (person, session, Space, revision, presentation document and preview; never for a Site) for 10
minutes: reopening a record shows it at once, read only, and the page becomes editable only on its own read (a
completed read from another opening never stands in for it; reads still in flight are shared). The page keeps its snapshot current
with what it shows, typed body included; a body save from `DocumentEditor`, a write action, a document body write
or a live change drops the stale snapshots. Saves always check the latest revision with their own read. The
live-editing notice sits in the toolbar status, so joining never moves the body.

Hosts that predate `DocumentPage` render the record with `DocumentEditor` and the breadcrumb, actions and
`menuItems` (as buttons) above it and call `onSaved` (title null) when a save finishes, so a Space can release
before every host has the page; `layout`, header parts and meta are not available there. The CLI refreshes a Space's embedded SDK from the SDK
it ships on every build: until the CLI a Space is built with carries `DocumentPage`, a Space can reach the same
host component through `useNotisRuntime().ui.DocumentPage` with the same fallback (the converted Notes Spaces do
this in `lib/document-page.tsx`) and switch to the SDK import once it ships.

Native body saves separate socket arrival from durable confirmation. The host opts into an arrival-only
sync-step-1 response with trailer `1`, then pins HTTP `collab/flush` to its captured `expected_update` (base64
Yjs update). The sidecar rechecks access, drains earlier accepted updates and verifies the durable document
contains the captured structs and deletions before returning success. A replacement room, failed write or
lost acknowledgment cannot confirm the save; the proof never applies or retries changes. Clients without
the trailer retain the ordered post-commit sync response, so Portal and sidecar upgrades remain compatible.

`HtmlFrame` also accepts `html` for content returned by a declared action. Its opaque-origin sandbox never adds
`allow-same-origin`, and its viewer policy can only tighten the inherited Portal/Site CSP. Record Sites may display
their server-pinned record's native body, properties and HTML through an exact saved canonical native
query action (an HTML page matching its param's `page` rule comes in the `site-open` answer instead, see
[Record pages](#record-pages-page)). `DocumentEditor` is a read-only snapshot there: no session JWT,
collaboration room, uploads, metadata writes or sharing controls. The server supplies the record param and saved
typed params; browser query/selection values cannot replace them. Site `useShown` evaluates the declared filter
through that saved read grant and record scope, never Editor or generic database authority. `ShareControl` uses private/shared, copy-link and revoke behavior
for signed-in Editors. Anonymous native file/report viewers remain unavailable until they have exact pinned adapters.

A record Site may select any declared record param, including a noncollection param. The host's Site request carries
`record_key`, the optional explicit `record_param`, the published `revision` and typed `params`; `document_id` retains
its separate collection context. A unique main param selects the default; ambiguity requires an explicit param.
This never turns Notes' `note_folders` collection into the Notes database. The immutable server `record_context`
pins the exact Space, selected param/database/binding/revision/scope, collection context and typed params. The host
receives that pin as `site_record`; source receives only its safe record key, param name and values. Generalized
record Sites do not inherit into children and only execute saved read-only native queries: no provider reads,
generic native CRUD, writable rooms or upload authority. The primary database always intersects the exact record;
other databases require a pinned collection context or an explicitly proven relation scope.

Compatible source redeploys (including presentation/copy changes) retain the Site URL. Changing the selected
param, binding/scope, param schema, collection definition or declared query surface fails closed until an Editor
turns the Site off and republishes it. Disabling still works if the record/source no longer reads. Current record
visibility, issuer access, saved query grants and binding pins are rechecked for every read; source revision alone
never grants access. Existing whole-Space and collection Sites retain their separate explicit-action behavior.

`ReportFrame` renders a database report row's immutable SDK bundle with the parent Space runtime: the old report's
account-wide tool/database grants are not restored. Each report's full artifact identity selects its bundle cache.

`notis spaces init Notes ./notes --database-key notes --path notes` creates an editable collection source with an
`item` record param marked `main`, a declared `shows.items` list with `open: 'item'`, and this default record layout.
It creates local files only; link the database and use the normal selected `--space collection` build/deploy workflow.
The scaffold includes an explicit empty-list verification fixture. Collection labels use the `title` column by
default, or a canonical text/number property ID; display names are not collection storage identities.

Record controls carry their own generated Shadow DOM stylesheet, so authored views do not have to repeat the
host's utility classes. File properties use the existing attachment store through the scoped native host client;
the file is uploaded first, then the user saves the revision-checked property edit.

### Live view rendering (V8)

Full-screen (`chrome: 'hidden'`) views keep the Desktop window's draggable strip
outside their interactive surface. The host exposes `--notis-view-viewport-height`
for a viewport-filling canvas; use `var(--notis-view-viewport-height, 100dvh)` so
the same source fits Desktop and a standalone renderer/Site without overlapping
window controls. Keep the small host exit control's top-right area clear.

`notis views render <view-link> --outputs markdown,screenshot --width 1440` saves a Markdown file and full-height PNG
under a new local `.notis/renders/` directory. `--output-dir` chooses another directory without overwriting existing
files; `notis spaces screenshot <view-link> --width 390` requests only the PNG. `LOCAL_NOTIS_RENDER_VIEW` returns
the same capture to agents, with the PNG as image content rather than base64 prose. Voice requests Markdown only.
This also applies when the native render is called through `COMPOSIO_MULTI_EXECUTE_TOOL`: only successful,
dispatcher-labelled native render slots are projected as images, in result order. Ordinary provider output is
never searched recursively for images. Batches share one 32 MiB PNG budget and retain the normal bounded-text
preview; any image omitted by that aggregate limit is explicitly marked for a separate render.

The current caller's access, source revision and declared record params are pinned in a short-lived read-only
credential. Source receives no account credential, collaboration room or generic write surface. Every read and
capture completion rechecks access; an incomplete or revoked capture releases no files. Paid provider reads run
only for agent renders and use their existing billing; background snapshots refuse them. Source-authored chart
semantics use `RenderChartData`, and a declared `SpaceMarkdown` export can replace generic DOM Markdown.

#### Reads made read only by a pinned argument

The pipe classifies the pinned tool schema and effect metadata. A narrow rule may
also prove a read when the template fixes the only mutating argument to its
non-mutating value. `_PINNED_READS` (`server/lib/space_provider_actions.py`) owns
these exact tool, official provider host, fixed argument and allowed-input rules.
For Lemlist inbox conversations, `markAsRead` must be `false`, `limit` stays
fixed, and only `contactId` and `page` may vary. Missing or variable pins, extra
arguments and lookalike hosts keep the write default. Legacy remote tool names
resolve to their final Custom MCP tools; the verified server binding still owns
the host proof. A changed read decision requires a new exact issuer grant.

#### Declared PostgreSQL reads

Supabase MCP `execute_sql` actions are not read-only merely because their text starts with `SELECT`.
Platform authoring uses `server.lib.space_sql_reads.compile_template` before source packaging to produce
a versioned, canonical read envelope. Space authors reach it through `notis spaces verify`: the CLI sends each
action whose query starts with a read header line to `POST /portal_spaces/sql-reads` (`author_read`), which compiles
a header line plus plain SELECT with that header's envelope (v3, v4, v5 or v6) and checks an already compiled read for
every input combination as its grant would; the CLI verifies and publishes the compiled manifest in memory, so
the source keeps the plain query. Its complete SQL participates in source, template, grant and invocation
digests; execution never silently wraps a different query. Changed templates require rebuilding and verifying
the authored source. Unsupported statements remain ordinary actions, unavailable to a read-only renderer.

Default authoring remains the v3 envelope with an 8-second statement timeout. The authoring helper's
explicit `statement_timeout_seconds=30` selects v4: the same read guards and 2-second lock timeout,
with a fixed 30-second statement budget. No other timeout is accepted. Versions 1–3 and their saved
grants retain their exact 8-second bytes; dispatch never upgrades them. The v4 header and timeout
participate in the template digest, so each increased budget requires a new exact issuer grant and
matching verified source publication. Compiling a new template authorizes and executes nothing.

Adding explicit `case_indexes=True` to a 30-second request selects v5: v4's guards and budget, plus searched
`CASE` (`CASEEXPR`, `CASEWHEN`) in native index expressions and predicates. Its result type (`casetype`) and
collation (`casecollid`) pass the same catalog checks as every other node, and its branches still call only
reviewed builtins. Simple `CASE x WHEN` (`CASETESTEXPR`) stays refused. Versions 1 to 4 keep their exact bytes
and still refuse any table with a CASE index; a read needs a new v5 grant to read one.

v6 reads through the publisher's own connected account (`SUPABASE_MCP_EXECUTE_SQL`, or a saved Supabase server
that is not read-only), so a Space needs no second, read-only server. It is v5 without the two checks that the
database role is `supabase_read_only_user`: that account signs in as its own role. It also admits the stock
`btree_gin` 1.3 uuid class and extended statistics whose expressions pass the index-tree checks. READ then rests on the reviewed
SELECT language, the read-only transaction, the relation guards and the grant, which seals the account, one
project and the exact query as a read (`_account_sql_proof`). The project is a fixed value of the template or of
the saved address, never an input and never both. Any other statement on the same tool stays a write, and v1 to
v5 still require a server saved as read-only, whose database role is one more barrier.
Because that role can do more, v6 alone also refuses what PostgreSQL runs as a call without its syntax
(`(x).f`, `alias.f` on a function in `FROM`, `operator(schema.op)` before a subquery: `refuse_hidden_calls`) and any table
whose row type or enum column types carry a custom cast or operator class. It turns `constraint_exclusion` off, because planning a `UNION ALL`
would otherwise run the tables' CHECK functions, and requires `standard_conforming_strings`.

The envelope uses a read-only transaction and a fixed `pg_catalog` search path. Before the application query,
it checks the session settings, supported relation, type and index behavior and, for v1 to v5, the current role. Only the compiler's reviewed SQL
forms qualify; unsupported functions, casts, explicit sort operators and relation behavior fail closed.
SQL text with a null character, or a SELECT ending in an unterminated `--` comment, never qualifies, and the
relation manifest escapes both comment markers, so PostgreSQL always parses the whole envelope as BEGIN READ ONLY,
settings, guard, the reviewed SELECT and COMMIT.
Compiler acceptance alone is not proof that a particular provider database passes these execution checks.

A read the envelope's statement timeout cancels (57014) fails with the tool's `error_code: read_timeout`
(`with_read_timeout`). The Portal bridge then throws a `SpaceActionError` into the view with the reader's
"This read took too long" message and `code: 'read_timeout'` (kept across isolated frames by
`spaceActionFailureDetails`), instead of the generic action failure, so a view can tell a timeout apart and
retry it (SEO Overview asks again 4 s later, at most twice). A provider call that is still rate limited
(PostForMe, or a Custom MCP read, or a Custom MCP call Notis held back unsent) fails the same way with
`error_code: rate_limited` and the bridge throws `code: 'rate_limited'` with the reader's "Too many requests"
message, for reads and writes alike, since the call took no effect. A Custom MCP write its provider itself
rate limited may still have gone through (`server/lib/custom_mcp_rate_limit.py`): it fails with
`error_code: rate_limited_unconfirmed`, the bridge refreshes the page's lists like after a write and throws that
code with a message asking the person to check before trying again, and a view never sends it again on its own.
A 429 that breaks the transport instead (an HTTP error raised, no result) names the limit only for a read; a
write stays `unknown`, as any transport failure, and the bridge keeps checking it. A render treats both codes as load
(`render_read_failed`, retryable), never as a refusal. Any other failed action keeps the generic message.

Envelope versions retain their original rules; newer authoring does not broaden an older saved grant.
The current version admits reviewed native index expressions and predicates, plus the stock `pg_trgm` 1.6 GIN
contract verified through catalog identity and callbacks—not arbitrary extensions or user-defined functions.
Pure template-validation caching never replaces current grant, connection or provider-catalog checks.

The pipe pins the issuer, exact template and Composio connection. For v1 to v5, a read-only
Supabase address must be registered as its own Custom MCP toolkit with
`read_only=true` and database features; dispatch cannot rewrite the address of a
Composio-bound connection. Authorize that exact binding before enabling reads.
Receipt replay rechecks current origin and connection authority without repeating
the query. PostgreSQL, its provider and privileged schema administrators remain
the trust boundary, not a sandbox against a malicious administrator.

#### Provider scope: pinned or checked

Some providers answer a read for a scope (a project) that a connection either
pins in its address or keeps as a mutable "active" setting of the signed-in
account. A scope profile (`ScopeProfile`, `server/lib/space_read_scope.py`)
describes one provider: its official hosts and path, the address parameter that
pins the scope, the grant argument that fixes it and the read that answers the
active scope. The connection is always used exactly as the person connected it;
the pipe never edits or re-registers it and never tries another account.

- **Pinned:** the address names the grant's scope. The provider enforces it on
  every request; this is the strongest form, and its read proof keeps the exact
  bytes grants had before checked scopes existed.
- **Checked:** the address names no scope. The grant is issued only when the
  active scope equals the grant's. Each run reads the active scope in the
  grant's own Composio session and account just before the query (with the
  contract refresh) and again just after it (`release_read`, called by
  `execute_space_sealed_tool` before the answer leaves the sealed boundary).
  Either mismatch fails the action with `read_scope_changed` and its own
  message, and the answer is not kept. The proof records `scope: checked`.
- An address naming another scope, or the scope parameter twice, is refused.
  Other query parameters are the connection as connected and do not matter.

What the checked form cannot rule out: the active scope is a setting of the
provider account, so another client signed in as the same person can change it.
A switch to another project and back, both between the two checks, runs the read
on the other project without either check seeing it. The window is one read
long, needs a second client of the same account and only exposes that account's
own data; pinning the address closes it.

#### PostHog reads

Spaces can declare the connected PostHog EXEC transport with a **typed read**
argument object: `{project_id, query, context, llm_model}` and no runtime inputs.
`space_posthog_reads.py` accepts a bounded fixed SELECT only. It does not accept
`command`, `connectionId`, `sendRawQuery` or a runtime project/query selector.
The ordinary EXEC surface and its upstream annotation remain write-scoped.

The Composio toolkit must be registered at an official PostHog MCP address
(`mcp.posthog.com` or `mcp-eu.posthog.com`, path `/mcp`). `?project_id=` equal
to the template's project makes it pinned; no `project_id` makes it checked
(see above). PostHog also documents an `x-posthog-project-id` header pin, but a
Custom MCP registration carries one header (its sign-in), so such a server is
read as checked. The read rule validates that binding and the current read-only
`execute-sql` and `project-get` contracts before admitting the fixed query.
Project settings and API tokens returned by metadata are discarded.

Only the server derives `call --json execute-sql {"query":...}`. It checks the
logical arguments against the durable invocation before binding the same
receipt/actor/issuer/connection to the physical payload. Generic dispatch still
compares that exact payload; unrelated EXEC commands do not gain read admission.
Receipt replay checks current binding identity without repeating the query.
Changing the address between pinned and checked changes its digest, so the
grant refuses until an Editor authorizes it again.

CLI and the warm renderer use `packages/view-renderer`; its credential-free host must be built before packaging.
The renderer runs in a separate child of the existing collaboration service behind `/views/render`; it uses an
ephemeral private loopback port, not another worktree port or environment variable. A render process failure does
not restart collaboration rooms. Production browser installation and deployment remain release gates, not a
consequence of a local render. Memory ingestion activation follows the [native index rollout](operations/native-document-index-rollout.md).

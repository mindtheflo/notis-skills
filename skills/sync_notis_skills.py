"""
Skills sync CLI: publish repo-maintained and anthropics skills to Supabase curated_skills.

Repo-maintained skills are zipped from server/skills/<name>/.
Anthropics skills (docx, pdf, pptx, xlsx) are cloned to temp and zipped from there.

Usage:
  python server/skills/sync_notis_skills.py sync [skill ...] --channel beta|production
  python server/skills/sync_notis_skills.py recorded --channel beta|production --json

sync requires SUPABASE_SUBDOMAIN and SUPABASE_SERVICE_KEY (or --skill-ids for dry-run preview).
recorded prints the commit each published skill was last published from on a channel; it
needs only SUPABASE_SUBDOMAIN and SUPABASE_SERVICE_KEY. There is no dev channel: the local
dev stack reads beta's skills.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

# Resolve both the server package root and the repository root: the server
# modules this script imports reach each other as `server.lib.*` and `lib.*`.
_SERVER_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_REPO_ROOT = os.path.abspath(os.path.join(_SERVER_ROOT, ".."))
for _import_root in (_REPO_ROOT, _SERVER_ROOT):
    if _import_root not in sys.path:
        sys.path.insert(0, _import_root)

from server.lib.curated_skill_channels import (
    CURATED_SKILL_CHANNELS,
    build_curated_skill_channel_update_fields,
    get_curated_skill_channel_field,
)
from server.lib.curated_skill_metadata import (
    canonical_repo_skill_name,
    description_from_skill_md as _description_from_skill_md,
    feature_flag_from_skill_md,
    required_entitlements_from_skill_md,
    validate_metadata_key,
)
from server.lib.feature_flags import CURATED_SKILL_FEATURE_FLAGS
from server.lib.tool_entitlements import is_known_entitlement


def discover_repo_skills(skills_root: str) -> list[str]:
    names: list[str] = []
    if not os.path.isdir(skills_root):
        return names

    for entry in os.scandir(skills_root):
        if not entry.is_dir():
            continue
        if os.path.isfile(os.path.join(entry.path, "SKILL.md")):
            names.append(entry.name)
    return sorted(names)


# Repo-maintained skills live in server/skills/<name>/; anthropics skills are synced from their repo.
OUR_SKILLS = discover_repo_skills(os.path.join(_SERVER_ROOT, "skills"))
DEFAULT_OUR_SKILLS = {
    name
    # notis-desktop-use is intentionally NOT default: experimental, opt-in,
    # and additionally gated by the desktop_control entitlement.
    for name in (
        "notis-spaces",
        "notis-automation",
        "notis-browser-control",
        "notis-cli",
        "notis-query",
        "notis-work-in-comment",
    )
    if name in OUR_SKILLS
}
ANTHROPICS_SKILL_NAMES = ["docx", "pdf", "pptx", "xlsx"]
ANTHROPICS_REPO_URL = "https://github.com/anthropics/skills.git"
# Without git (a Render job has none) the anthropics skills come from this fixed
# upstream commit instead of a clone, so a run never reads files nobody reviewed.
ANTHROPICS_TARBALL_SHA = "dbd4588f9e1033efb41dad4bef2f7947c8993d44"
ANTHROPICS_TARBALL_URL = "https://codeload.github.com/anthropics/skills/tar.gz/{sha}"
ANTHROPICS_TARBALL_MAX_BYTES = 128 * 1024 * 1024


UPSTREAM_SKILL_CREATOR_NAME = "skill-creator"


def adapt_skill_md(content: str) -> str:
    """Adapt the upstream skill-creator SKILL.md for Notis (replace init_skill.py/package_skill.py with Notis flow)."""
    old_step3 = """### Step 3: Initializing the Skill

At this point, it is time to actually create the skill.

Skip this step only if the skill being developed already exists, and iteration or packaging is needed. In this case, continue to the next step.

When creating a new skill from scratch, always run the `init_skill.py` script. The script conveniently generates a new template skill directory that automatically includes everything a skill requires, making the skill creation process much more efficient and reliable.

Usage:

```bash
scripts/init_skill.py <skill-name> --path <output-directory>
```

The script:

- Creates the skill directory at the specified path
- Generates a SKILL.md template with proper frontmatter and TODO placeholders
- Creates example resource directories: `scripts/`, `references/`, and `assets/`
- Adds example files in each directory that can be customized or deleted

After initialization, customize or remove the generated SKILL.md and example files as needed."""

    new_step3 = """### Step 3: Initializing the Skill

At this point, it is time to actually create the skill.

Skip this step only if the skill being developed already exists, and iteration or packaging is needed. In this case, continue to the next step.

When creating a new skill from scratch, create the directory structure manually:

```bash
mkdir -p my-skill/scripts my-skill/references my-skill/assets
```

Then create `my-skill/SKILL.md` with the proper YAML frontmatter:

```markdown
---
name: my-skill
description: "Description of what this skill does and when to use it"
---

# My Skill

## Instructions

(Add your skill instructions here)
```

Create any supporting files in the appropriate directories:
- `scripts/` for executable code (Python, Bash, etc.)
- `references/` for documentation to be loaded on demand
- `assets/` for files used in output (templates, images, etc.)"""

    content = content.replace(old_step3, new_step3)

    old_step5 = """### Step 5: Packaging a Skill

Once development of the skill is complete, it must be packaged into a distributable .skill file that gets shared with the user. The packaging process automatically validates the skill first to ensure it meets all requirements:

```bash
scripts/package_skill.py <path/to/skill-folder>
```

Optional output directory specification:

```bash
scripts/package_skill.py <path/to/skill-folder> ./dist
```

The packaging script will:

1. **Validate** the skill automatically, checking:

   - YAML frontmatter format and required fields
   - Skill naming conventions and directory structure
   - Description completeness and quality
   - File organization and resource references

2. **Package** the skill if validation passes, creating a .skill file named after the skill (e.g., `my-skill.skill`) that includes all files and maintains the proper directory structure for distribution. The .skill file is a zip file with a .skill extension.

If validation fails, the script will report the errors and exit without creating a package. Fix any validation errors and run the packaging command again."""

    current_notis_step5 = """### Step 5: Packaging and Installing

Once development of the skill is complete, package it into a zip file:

```bash
cd /path/to/parent && zip -r my-skill.zip my-skill/
```

Before packaging, validate your skill:
- SKILL.md exists with proper YAML frontmatter (`name` and `description` fields)
- Skill name follows kebab-case (lowercase letters, digits, and hyphens)
- Description clearly explains what the skill does and when to use it

After creating the zip file, ask the user to download it and upload it through the **Notis Skills page** in the portal (Settings > Skills > Upload Skill)."""

    new_step5 = """### Step 5: Save the Skill in Notis

When the user wants a Notis skill created, saved, or updated, save it directly in Notis by default. Do not make the user manually download and upload a zip unless they explicitly ask for an export.

For a simple skill that only needs a `SKILL.md`:

1. Finish the `SKILL.md` content.
2. Call `notis_create_skill` with:
   - `name`
   - `description`
   - `skill_md`

For a multi-file skill that needs `scripts/`, `references/`, or `assets/`:

1. Build the skill folder locally.
2. Package it into a zip:

```bash
cd /path/to/parent && zip -r my-skill.zip my-skill/
```

3. Wait for Notis to surface the generated file's public URL in the shell/file context.
4. Call `notis_create_skill` with:
   - `name`
   - `description`
   - `bundle_url`

Before saving, validate your skill:
- `SKILL.md` exists with proper YAML frontmatter (`name` and `description` fields)
- Skill name follows kebab-case (lowercase letters, digits, and hyphens)
- Description clearly explains what the skill does and when to use it

Only hand the zip file back to the user when they explicitly ask for the bundle itself."""

    content = content.replace(old_step5, new_step5)
    content = content.replace(current_notis_step5, new_step5)
    return content


def zip_skill_dir(skill_dir: str, skill_name: str, adapt_content: str | None = None) -> tuple[str, str | None]:
    """
    Zip a skill directory. Returns (path_to_zip, skill_md_content).
    If adapt_content is UPSTREAM_SKILL_CREATOR_NAME, SKILL.md is passed through adapt_skill_md.
    """
    files = {}
    skill_md_content = None
    for root, _dirs, filenames in os.walk(skill_dir):
        for fname in filenames:
            if fname == "LICENSE.txt":
                continue
            full_path = os.path.join(root, fname)
            rel_path = os.path.relpath(full_path, skill_dir)
            with open(full_path, "rb") as f:
                content = f.read()
            if rel_path == "SKILL.md" or rel_path == "skill.md":
                text = content.decode("utf-8")
                if adapt_content == UPSTREAM_SKILL_CREATOR_NAME:
                    text = adapt_skill_md(text)
                skill_md_content = text
                files["SKILL.md"] = text.encode("utf-8")
            else:
                files[rel_path] = content

    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False, prefix=f"{skill_name}_")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for path, data in files.items():
            zf.writestr(f"{skill_name}/{path}", data)
    tmp.close()
    return tmp.name, skill_md_content


def get_skills_dir(cli_skills_dir: str | None) -> str:
    """Resolve the skills directory (ours: notis repo skills/)."""
    if cli_skills_dir:
        return os.path.abspath(cli_skills_dir)
    return os.path.join(_SERVER_ROOT, "skills")


def skill_bundle_version(zip_path: str) -> str:
    """Return a deterministic positive 31-bit integer version string for a packaged skill bundle.

    Numeric strings fit both the text channel columns
    (``openai_skill_version_beta`` / ``openai_skill_version_production``) and
    the legacy integer mirror column (``curated_skills.openai_skill_version``).
    """
    digest = hashlib.sha256()
    if zipfile.is_zipfile(zip_path):
        with zipfile.ZipFile(zip_path, "r") as zf:
            for entry_name in sorted(zf.namelist()):
                digest.update(entry_name.encode("utf-8"))
                digest.update(b"\0")
                digest.update(zf.read(entry_name))
                digest.update(b"\0")
    else:
        with open(zip_path, "rb") as handle:
            digest.update(handle.read())
    numeric_version = (int.from_bytes(digest.digest()[:4], "big") % 2_000_000_000) + 1
    return str(numeric_version)


def _is_published_curated_row(row: dict, channel: str | None = None) -> bool:
    """True when a curated_skills row has published content (or legacy OpenAI id)."""
    if (row.get("skill_md") or "").strip():
        return True
    if channel and (row.get(get_curated_skill_channel_field("skill_md", channel)) or "").strip():
        return True
    return bool(row.get("openai_skill_id"))


def fetch_curated_skills(supabase, skill_names: list[str] | None, channel: str | None = None) -> list[dict]:
    """Return published curated_skills rows with id, name, openai_skill_id, skill_md
    (and the channel's recorded source SHA when a channel is given)."""
    fields = "id, name, openai_skill_id, skill_md"
    if channel:
        fields += (
            ", " + get_curated_skill_channel_field("skill_md", channel)
            + ", " + get_curated_skill_channel_field("openai_skill_source_sha", channel)
        )
    result = supabase.table("curated_skills").select(fields).execute()
    rows = result.data or []
    if skill_names:
        names_set = {canonical_repo_skill_name(name) for name in skill_names}
    else:
        names_set = None

    normalized_rows = []
    for row in rows:
        if not _is_published_curated_row(row, channel):
            continue
        canonical_name = canonical_repo_skill_name(row["name"])
        if names_set and canonical_name not in names_set:
            continue
        normalized = dict(row)
        normalized["name"] = canonical_name
        normalized_rows.append(normalized)
    return normalized_rows


def recorded_source_shas(supabase, channel: str) -> dict[str, str | None]:
    """Return {repo skill name: commit it was last published from on this channel}.

    Only published repo-maintained skills are listed. A missing or malformed commit, or
    two rows for one renamed skill that disagree, reads as None: unknown, so it publishes.
    """
    field = get_curated_skill_channel_field("openai_skill_source_sha", channel)
    recorded: dict[str, str | None] = {}
    for row in fetch_curated_skills(supabase, None, channel):
        name = row["name"]
        if name not in OUR_SKILLS:
            continue
        value = row.get(field)
        value = value if isinstance(value, str) and _COMMIT_SHA.match(value) else None
        if name in recorded and recorded[name] != value:
            value = None
        recorded[name] = value
    return recorded


def run_recorded(channel: str, json_output: bool) -> int:
    """Print the commit each published repo skill was last published from on a channel."""
    if channel not in CURATED_SKILL_CHANNELS:
        print(f"Error: unsupported channel '{channel}'", file=sys.stderr)
        return 1
    subdomain = os.getenv("SUPABASE_SUBDOMAIN")
    service_key = os.getenv("SUPABASE_SERVICE_KEY")
    if not subdomain or not service_key:
        print("Error: SUPABASE_SUBDOMAIN and SUPABASE_SERVICE_KEY are required", file=sys.stderr)
        return 1
    try:
        from supabase import create_client

        recorded = recorded_source_shas(create_client(f"https://{subdomain}.supabase.co", service_key), channel)
    except Exception as error:  # Never echo the client error: it can carry the project address.
        print(f"Error: could not read the published skills ({type(error).__name__})", file=sys.stderr)
        return 1
    if json_output:
        print(json.dumps({"channel": channel, "recorded": recorded}, sort_keys=True))
    else:
        for name, sha in sorted(recorded.items()):
            print(f"  {name}: {sha or 'unknown'}")
    return 0


def fetch_curated_skills_any(supabase, skill_names: list[str]) -> dict[str, dict]:
    """Return curated_skills rows by name (including unpublished rows). Returns {name: row}."""
    result = supabase.table("curated_skills").select("id, name, openai_skill_id, description, category, sort_order").execute()
    rows = result.data or []
    names_set = {canonical_repo_skill_name(name) for name in skill_names}
    by_name = {}
    for row in rows:
        canonical_name = canonical_repo_skill_name(row["name"])
        if canonical_name not in names_set:
            continue
        normalized = dict(row)
        normalized["name"] = canonical_name
        by_name[canonical_name] = normalized
    return by_name


def description_from_skill_md(skill_md: str | None, name: str) -> str:
    """Extract description from SKILL.md frontmatter or use default."""
    return _description_from_skill_md(skill_md, name)


def parse_skill_ids(flag_value: str) -> dict[str, str]:
    """Parse --skill-ids docx:skill_abc,pdf:skill_def into {name: id}."""
    out = {}
    for part in flag_value.split(","):
        part = part.strip()
        if ":" in part:
            name, sid = part.split(":", 1)
            out[name.strip()] = sid.strip()
    return out


def validated_access_metadata(
    name: str,
    skill_md: str | None,
) -> tuple[str | None, list[str]]:
    """Parse and validate access frontmatter before publishing a new version."""
    feature_flag = feature_flag_from_skill_md(skill_md)
    required_entitlements = required_entitlements_from_skill_md(skill_md)
    if feature_flag and (
        not validate_metadata_key(feature_flag)
        or feature_flag not in CURATED_SKILL_FEATURE_FLAGS
    ):
        raise ValueError(
            f"Invalid or unknown feature_flag in {name}/SKILL.md: {feature_flag}"
        )
    invalid_entitlements = [
        entitlement
        for entitlement in required_entitlements
        if not validate_metadata_key(entitlement) or not is_known_entitlement(entitlement)
    ]
    if invalid_entitlements:
        raise ValueError(
            f"Unknown required_entitlements in {name}/SKILL.md: "
            + ", ".join(invalid_entitlements)
        )
    return feature_flag, required_entitlements


async def push_skill(
    name: str,
    zip_path: str,
    skill_md: str | None,
    channel: str,
    supabase,
    dry_run: bool,
    source_sha: str | None,
    *,
    curated_row_id: str | None = None,
    openai_skill_id: str | None = None,
):
    """Update curated_skills in Supabase with a deterministic bundle version hash. Returns (success, version or None)."""
    feature_flag, required_entitlements = validated_access_metadata(name, skill_md)
    if dry_run:
        return True, None

    if not supabase:
        print(f"Error: Supabase client is required to publish curated skill '{name}'", file=sys.stderr)
        return False, None
    if not skill_md:
        print(f"Error: curated skill '{name}' has no SKILL.md content to publish", file=sys.stderr)
        return False, None

    version = skill_bundle_version(zip_path)

    update_fields = build_curated_skill_channel_update_fields(
        channel,
        skill_md=skill_md,
        openai_skill_version=version,
        source_sha=source_sha,
        mirror_legacy_production=True,
    )
    # Also sync category in case it was corrected
    if name in ANTHROPICS_SKILL_NAMES:
        update_fields["category"] = "Documents"
    elif name in OUR_SKILLS:
        update_fields["category"] = "Notis"
    update_fields["name"] = name
    extracted_description = _description_from_skill_md(skill_md, "")
    if extracted_description:
        update_fields["description"] = extracted_description
    # Frontmatter is the source of truth for independent visibility and
    # billing policy. Omitted entitlements normalize to no extra gate;
    # legacy `skills` entries are dropped because Skills are all-tier.
    update_fields["required_feature_flag"] = feature_flag
    update_fields["required_entitlements"] = required_entitlements
    query = supabase.table("curated_skills").update(update_fields)
    if curated_row_id:
        query = query.eq("id", curated_row_id)
    elif openai_skill_id:
        query = query.eq("openai_skill_id", openai_skill_id)
    else:
        query = query.eq("name", name)
    response = query.execute()
    updated_rows = getattr(response, "data", None)
    if not _has_confirmed_curated_rows(updated_rows, expected_id=curated_row_id, expected_name=name):
        print(f"Error: curated_skills update for '{name}' returned no valid matching row", file=sys.stderr)
        return False, None
    return True, version


def _has_confirmed_curated_rows(rows, *, expected_id: str | None = None, expected_name: str | None = None) -> bool:
    if not isinstance(rows, list) or len(rows) == 0:
        return False
    if not all(isinstance(row, dict) and (bool(row.get("id")) or bool(row.get("name"))) for row in rows):
        return False
    if expected_id:
        return any(row.get("id") == expected_id for row in rows)
    if expected_name:
        return any(row.get("name") == expected_name for row in rows)
    return True


_COMMIT_SHA = re.compile(r"^[0-9a-f]{40}$")


def skill_dir_unchanged_since(skill_path: str, recorded_sha: str | None, source_sha: str | None) -> bool:
    """True only when git proves the skill directory is identical at both commits.

    A missing, malformed or unreachable recorded commit means "changed", so the
    skill publishes as before.
    """
    if not (recorded_sha and source_sha and _COMMIT_SHA.match(recorded_sha) and _COMMIT_SHA.match(source_sha)):
        return False
    skill_path = os.path.realpath(skill_path)
    try:
        top = subprocess.run(
            ["git", "-C", skill_path, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        diff = subprocess.run(
            ["git", "-C", top, "diff", "--quiet", recorded_sha, source_sha, "--", os.path.relpath(skill_path, top)],
            capture_output=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return False
    # 0 = identical; 1 = changed; anything else (an unknown commit) is not proof.
    return diff.returncode == 0


def git_work_tree_available(path: str) -> bool:
    """True when git can answer history questions about path.

    A Render job has neither git nor history, so --skip-unchanged cannot be proven
    there: the caller passes the exact skill list instead.
    """
    if shutil.which("git") is None:
        return False
    try:
        inside = subprocess.run(
            ["git", "-C", path, "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
        )
    except OSError:
        return False
    return inside.returncode == 0 and inside.stdout.strip() == "true"


def download_anthropics_tarball(sha: str = ANTHROPICS_TARBALL_SHA) -> str:
    """Unpack the pinned anthropics/skills tarball into a temp dir. Returns the repo root.

    Only plain files and folders are unpacked, each inside the temp dir; links and
    special entries are dropped and any path that escapes the folder is refused.
    """
    import tarfile
    import urllib.request

    if not _COMMIT_SHA.match(sha):
        raise ValueError("The pinned anthropics/skills commit must be a 40-character SHA")
    root = tempfile.mkdtemp(prefix="anthropics_skills_")
    try:
        with tempfile.TemporaryFile() as archive:
            with urllib.request.urlopen(ANTHROPICS_TARBALL_URL.format(sha=sha), timeout=120) as response:
                size = 0
                while chunk := response.read(1 << 20):
                    size += len(chunk)
                    if size > ANTHROPICS_TARBALL_MAX_BYTES:
                        raise RuntimeError("The anthropics/skills tarball is larger than expected")
                    archive.write(chunk)
            archive.seek(0)
            with tarfile.open(fileobj=archive, mode="r:gz") as tar:
                for member in tar.getmembers():
                    # GitHub wraps the tree in one top-level folder: drop it.
                    _, _, inner = member.name.partition("/")
                    if not inner.strip("/"):
                        continue
                    relative = os.path.normpath(inner)
                    if os.path.isabs(relative) or relative == ".." or relative.startswith(".." + os.sep):
                        raise RuntimeError(f"Unsafe path in the anthropics/skills tarball: {member.name}")
                    target = os.path.join(root, relative)
                    if member.isdir():
                        os.makedirs(target, exist_ok=True)
                    elif member.isfile():
                        os.makedirs(os.path.dirname(target), exist_ok=True)
                        source = tar.extractfile(member)
                        if source is None:
                            continue
                        with source, open(target, "wb") as handle:
                            shutil.copyfileobj(source, handle)
        return root
    except BaseException:
        shutil.rmtree(root, ignore_errors=True)
        raise


def clone_repo_to_temp(repo_url: str, prefix: str = "skills_") -> str:
    """Shallow clone a git repo. Returns path to repo root."""
    tmp = tempfile.mkdtemp(prefix=prefix)
    subprocess.run(
        ["git", "clone", "--depth", "1", repo_url, tmp],
        check=True,
        capture_output=True,
    )
    return tmp


def clone_anthropics_to_temp() -> str:
    """Copy anthropics/skills to a temp dir. Returns path to repo root (contains skills/).

    A shallow clone when git exists; otherwise the pinned tarball.
    """
    if shutil.which("git") is None:
        return download_anthropics_tarball()
    return clone_repo_to_temp(ANTHROPICS_REPO_URL, "anthropics_skills_")


def collect_anthropics_skill(repo_root: str, skill_name: str) -> tuple[str, str | None]:
    """Zip skill from cloned repo. For upstream skill-creator, apply adapt_skill_md. Returns (zip_path, skill_md)."""
    skill_dir = os.path.join(repo_root, "skills", skill_name)
    if not os.path.isdir(skill_dir):
        raise FileNotFoundError(f"Skill directory not found: {skill_dir}")
    adapt = UPSTREAM_SKILL_CREATOR_NAME if skill_name == UPSTREAM_SKILL_CREATOR_NAME else None
    return zip_skill_dir(skill_dir, skill_name, adapt_content=adapt)


async def run_sync(
    skill_names: list[str] | None,
    from_claude: bool,
    skills_dir: str | None,
    dry_run: bool,
    skill_ids_flag: str | None,
    json_output: bool,
    bootstrap: bool,
    channel: str,
    source_sha: str | None,
    skip_unchanged: bool = False,
) -> int:
    """Run sync. Returns exit code.

    With skip_unchanged, a repo-maintained skill whose directory is identical at
    the source SHA last recorded for this channel is reported as skipped instead of
    publishing a new version (a new version changes every Space draft holding it).
    """
    if channel not in CURATED_SKILL_CHANNELS:
        print(f"Error: unsupported channel '{channel}'", file=sys.stderr)
        return 1

    if skip_unchanged and not git_work_tree_available(get_skills_dir(skills_dir)):
        # Without history nothing proves a skill unchanged, and a guess would either
        # skip a real change or republish every skill. Pass the exact list instead.
        print("Error: --skip-unchanged needs git and a work tree; pass the exact skill list instead", file=sys.stderr)
        return 1

    if skill_names:
        skill_names = [canonical_repo_skill_name(name) for name in skill_names]

    if skill_ids_flag and not dry_run:
        print("Error: --skill-ids is only supported with --dry-run (Supabase is required to publish curated skills)", file=sys.stderr)
        return 1

    supabase = None
    if not skill_ids_flag:
        try:
            from supabase import create_client
            subdomain = os.getenv("SUPABASE_SUBDOMAIN")
            service_key = os.getenv("SUPABASE_SERVICE_KEY")
            if not subdomain or not service_key:
                print("Error: SUPABASE_SUBDOMAIN and SUPABASE_SERVICE_KEY are required (or use --skill-ids with --dry-run)", file=sys.stderr)
                return 1
            supabase = create_client(f"https://{subdomain}.supabase.co", service_key)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

    # Build list of skills to sync
    skills_to_sync = list(OUR_SKILLS)
    if from_claude:
        skills_to_sync = skills_to_sync + list(ANTHROPICS_SKILL_NAMES)
    if skill_names:
        skills_to_sync = [s for s in skills_to_sync if s in skill_names]

    if not skills_to_sync:
        print("No skills to sync (no matching skills).", file=sys.stderr)
        return 0

    # Bootstrap: insert or update curated_skills rows directly in Supabase.
    if bootstrap and supabase:
        curated_by_name = fetch_curated_skills_any(supabase, skills_to_sync)
        curated = []
        for name in skills_to_sync:
            row = curated_by_name.get(name)
            curated.append({
                "name": name,
                "openai_skill_id": row.get("openai_skill_id") if row else None,
                "id": row["id"] if row else None,
                "bootstrap": True,
            })
    elif skill_ids_flag:
        id_map = parse_skill_ids(skill_ids_flag)
        id_map = {canonical_repo_skill_name(n): sid for n, sid in id_map.items()}
        curated = [{"name": n, "openai_skill_id": sid, "id": None} for n, sid in id_map.items() if n in skills_to_sync]
    else:
        curated = fetch_curated_skills(supabase, skill_names or None, channel)
        if not curated:
            print("No skills to sync (no published curated_skills rows). Use --bootstrap to create them.", file=sys.stderr)
            return 0
        # Filter to only skills we're syncing
        names_set = set(skills_to_sync)
        curated = [c for c in curated if c["name"] in names_set]

    if not curated:
        print("No skills to sync.", file=sys.stderr)
        return 0

    our_dir = get_skills_dir(skills_dir)
    results = []
    temp_zips = []
    anthropics_repo = None

    try:
        for row in curated:
            name = row["name"]
            openai_skill_id = row.get("openai_skill_id")
            zip_path = None
            skill_md = None

            if name in OUR_SKILLS:
                skill_path = os.path.join(our_dir, name)
                skill_md_path = os.path.join(skill_path, "SKILL.md")
                if not os.path.isfile(skill_md_path):
                    results.append({"name": name, "ok": False, "error": f"Missing {skill_md_path}"})
                    continue
                zip_path, skill_md = zip_skill_dir(skill_path, name, adapt_content=None)
                temp_zips.append(zip_path)
            elif name in ANTHROPICS_SKILL_NAMES:
                if from_claude or (skill_names and name in skill_names):
                    if anthropics_repo is None:
                        anthropics_repo = clone_anthropics_to_temp()
                    zip_path, skill_md = collect_anthropics_skill(anthropics_repo, name)
                    temp_zips.append(zip_path)
                else:
                    results.append({"name": name, "ok": False, "error": "Use --from claude to sync anthropics skills"})
                    continue
            else:
                results.append({"name": name, "ok": False, "error": f"Unknown skill: {name}"})
                continue

            if not isinstance(skill_md, str) or not skill_md.strip():
                results.append({"name": name, "ok": False, "error": "Missing SKILL.md content"})
                continue

            try:
                required_feature_flag, required_entitlements = validated_access_metadata(
                    name,
                    skill_md,
                )
            except ValueError as metadata_error:
                results.append({"name": name, "ok": False, "error": str(metadata_error)})
                continue

            # Validated first, so an unchanged skill still fails on metadata the
            # current catalog no longer accepts.
            recorded_sha = row.get(get_curated_skill_channel_field("openai_skill_source_sha", channel))
            if (skip_unchanged and name in OUR_SKILLS and not row.get("bootstrap")
                    and skill_dir_unchanged_since(skill_path, recorded_sha, source_sha)):
                results.append({"name": name, "ok": True, "version": None, "skipped": "unchanged", "recorded_source_sha": recorded_sha})
                continue

            if not row.get("bootstrap"):
                success, version = await push_skill(
                    name,
                    zip_path,
                    skill_md,
                    channel,
                    supabase,
                    dry_run,
                    source_sha,
                    curated_row_id=row.get("id"),
                    openai_skill_id=openai_skill_id,
                )
                results.append({"name": name, "ok": success, "version": version})
            else:
                # Bootstrap: insert or update curated_skills directly in Supabase.
                if dry_run:
                    results.append({"name": name, "ok": True, "version": None})
                    continue
                new_version = skill_bundle_version(zip_path)
                desc = description_from_skill_md(skill_md, name)
                if name in ANTHROPICS_SKILL_NAMES:
                    category = "Documents"
                    sort_order = ANTHROPICS_SKILL_NAMES.index(name) + 1
                else:
                    category = "Notis"
                    sort_order = OUR_SKILLS.index(name) + 10
                is_default = name in ANTHROPICS_SKILL_NAMES or name in DEFAULT_OUR_SKILLS
                channel_fields = build_curated_skill_channel_update_fields(
                    channel,
                    skill_md=skill_md or "",
                    openai_skill_version=new_version,
                    source_sha=source_sha,
                    mirror_legacy_production=True,
                )
                if row.get("id"):
                    bootstrap_response = supabase.table("curated_skills").update({
                        "name": name,
                        "description": desc,
                        "category": category,
                        "is_default": is_default,
                        "sort_order": sort_order,
                        "required_feature_flag": required_feature_flag,
                        "required_entitlements": required_entitlements,
                        **channel_fields,
                    }).eq("id", row["id"]).execute()
                else:
                    bootstrap_response = supabase.table("curated_skills").insert({
                        "name": name,
                        "description": desc,
                        "category": category,
                        "openai_skill_id": None,
                        "is_default": is_default,
                        "sort_order": sort_order,
                        "required_feature_flag": required_feature_flag,
                        "required_entitlements": required_entitlements,
                        # Base skill_md is NOT NULL; seed it on every channel so a
                        # brand-new skill can be bootstrapped beta-only (without
                        # this, a first-time non-production bootstrap fails). For
                        # --channel production this is redundant with the mirror.
                        "skill_md": skill_md or "",
                        **channel_fields,
                    }).execute()
                written_rows = getattr(bootstrap_response, "data", None)
                if not _has_confirmed_curated_rows(
                    written_rows,
                    expected_id=row.get("id"),
                    expected_name=name,
                ):
                    results.append({"name": name, "ok": False, "error": "curated_skills write returned no valid matching row"})
                else:
                    results.append({"name": name, "ok": True, "version": new_version})
    finally:
        for p in temp_zips:
            try:
                os.unlink(p)
            except OSError:
                pass
        if anthropics_repo and os.path.isdir(anthropics_repo):
            shutil.rmtree(anthropics_repo, ignore_errors=True)

    failed = [r for r in results if not r.get("ok")]
    if json_output:
        print(json.dumps({"results": results, "failed": len(failed)}))
    else:
        for r in results:
            if r.get("skipped"):
                print(f"  {r['name']}: skipped, unchanged since {r['recorded_source_sha']}")
            elif r.get("ok"):
                v = r.get("version", " (dry-run)" if dry_run else "")
                print(f"  {r['name']}: ok" + (f" version={v}" if v else ""))
            else:
                print(f"  {r['name']}: failed - {r.get('error', 'unknown')}", file=sys.stderr)
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Skills sync CLI: publish curated skills to Supabase")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sync_parser = subparsers.add_parser("sync", help="Publish curated skills to Supabase")
    sync_parser.add_argument(
        "skills",
        nargs="*",
        help=(
            "Skill names to sync (default: all matching skills for the selected source). "
            f"Repo-maintained: {', '.join(OUR_SKILLS) or 'none found'}. "
            "Anthropics: docx, pdf, pptx, xlsx (use --from claude for external)."
        ),
    )
    sync_parser.add_argument(
        "--from",
        dest="from_source",
        choices=("local", "claude"),
        default="local",
        help="For external skills (anthropics): use --from claude to clone repos and sync.",
    )
    sync_parser.add_argument("--json", action="store_true", help="Output JSON summary")
    sync_parser.add_argument("--skills-dir", help="Override skills directory path")
    sync_parser.add_argument("--dry-run", action="store_true", help="Do not publish, only show what would be synced")
    sync_parser.add_argument(
        "--channel",
        choices=CURATED_SKILL_CHANNELS,
        required=True,
        help="Curated skill channel to update in Supabase.",
    )
    sync_parser.add_argument(
        "--source-sha",
        help="Git SHA or other source identifier to store alongside the channel sync metadata.",
    )
    sync_parser.add_argument(
        "--skip-unchanged",
        action="store_true",
        help="Skip a skill whose directory is unchanged since the source SHA recorded for this channel.",
    )
    sync_parser.add_argument(
        "--skill-ids",
        metavar="name:id,...",
        help="Fallback: list skill names for dry-run preview when Supabase is unavailable",
    )
    sync_parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="Insert or update curated_skills rows directly when bootstrapping new skills",
    )
    recorded_parser = subparsers.add_parser(
        "recorded",
        help="Print the commit each published skill was last published from on a channel (read-only)",
    )
    recorded_parser.add_argument("--channel", choices=CURATED_SKILL_CHANNELS, required=True)
    recorded_parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()
    if args.command == "recorded":
        return run_recorded(args.channel, args.json)
    if args.command != "sync":
        return 0
    return asyncio.run(
        run_sync(
            skill_names=args.skills or None,
            from_claude=(args.from_source == "claude"),
            skills_dir=args.skills_dir,
            dry_run=args.dry_run,
            channel=args.channel,
            source_sha=args.source_sha,
            skill_ids_flag=args.skill_ids,
            json_output=args.json,
            bootstrap=args.bootstrap,
            skip_unchanged=args.skip_unchanged,
        )
    )


if __name__ == "__main__":
    sys.exit(main())

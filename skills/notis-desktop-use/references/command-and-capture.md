# Command and capture guide

For a flag or operation not in SKILL.md, check that command's help before loading the whole catalogue: `peekaboo <command> --help`, `peekaboo tools describe <name>`, then `peekaboo tools` or `peekaboo learn` if needed. Prefer `--json`.

## Command map (Peekaboo 4)

- **Capture:** `see` (element map), `see --no-elements` (pixels), `see --tree --no-screenshot` (AX text), `capture live`.
- **Discovery:** `app list`, `window list`, `screen list`, `menubar list`, `permissions status`.
- **Interaction:** `click --on|--at`, `type`, `press cmd+s`, `action AXPress --on`, `paste`, `scroll`, `drag --from --to`, `move`.
- **Windows, menus, apps:** `window`, `space`, `menu`, `menubar`, `app` (launch/quit/relaunch/hide/focus/list), `dock`, `dialog`. Focusing needs explicit `--foreground`.
- **Verification:** `verify` waits for a predicate; exit 0 satisfied, 1 unsatisfied, 2 unknown. Durations need units (`2s`); bare numbers are milliseconds.

Peekaboo 4 removed `run` and `.peekaboo.json` scripts, `hotkey`, `image` and CLI `inspect-ui`; do not use those spellings.

## Typing

Click the intended field by element ID, capture again, then `peekaboo type "text" --snapshot "<fresh id>" --json`. When background delivery is unsuitable and the task permits it, target the app/window explicitly with `--foreground`.

## Snapshots and hosts

A snapshot belongs to the host that produced it. Keep `--no-remote` or Bridge routing consistent within a flow (`--no-remote` for local TCC tests, Bridge for background or remote captures); if a host cannot reuse a reference, capture again.

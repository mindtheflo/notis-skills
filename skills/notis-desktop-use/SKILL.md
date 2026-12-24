---
name: notis-desktop-use
description: Use when a task needs to see or control the user's actual Mac desktop — screenshots, reading on-screen UI, clicking, typing, window/menu/app control — through the Peekaboo CLI on the user's local shell.
---

# Notis Desktop Use Skill

Operate the user's real Mac (screen, native app UI, clicks, typing, menus, windows) with [Peekaboo](https://peekaboo.sh). Web pages: `notis-browser-control`.

## Where it runs

Peekaboo runs only on the user's local shell, never in `sandbox_shell` (where it is missing and fails like a permissions problem).

- Hosted Notis agent: `set_shell_mode` with `mode: "local_shell"`.
- Codex and Claude agents on the Cloud Computer: no `set_shell_mode`; run each command with `notis tools exec LOCAL_NOTIS_RUN_DESKTOP_SHELL --arguments '{"command": "...", "timeout_ms": 60000}' --timeout-ms 90000`. Output over 200,000 characters is cut, so bring a capture over small: `sips -Z 1024 -s format jpeg -s formatOptions 40 shot.png --out shot.jpg >/dev/null && base64 < shot.jpg`.
- Several computers: pick the one with `user_is_at_it_now` and pass its name as `computer`; later commands stay there until you name another.
- Your Computer is available on every plan, including Free. `entitlement_upgrade_required` is an access-policy mismatch to report (not upgrade guidance); `entitlement_check_unavailable` means retry. If the desktop app is not connected, ask the user to open Notis Desktop and turn on **Your Computer**, then stop; do not fake it with browser tools.
- Notis Desktop installs and manages Peekaboo on `PATH`; do not install it. If `peekaboo --version` fails, ask the user to toggle **Your Computer** off and on.

## Permissions

`peekaboo permissions status --json` (add `--all-sources` to compare Bridge host and local CLI). Screen Recording is needed for pixels, Accessibility for clicks, typing, window control and AX inspection. A missing grant gives wallpaper-only or empty captures, not an error. Only the user can grant permissions: name the exact toggle. Request Event Synthesizing (`peekaboo permissions request event-synthesizing`) only when permission setup is part of the task. Over SSH, launchd or other background sessions, prefer the Bridge path; if only Accessibility works, `see --tree --no-screenshot` and clicks still do.

## Reading the screen

- `peekaboo see --app "APP NAME" --json` captures an app's element map (`data.ui_elements`, including static labels with `role: "other"`, and a `data.snapshot_id`). Status text often sits near the end of that array, so filter it with `jq` on `.data.ui_elements` or save it to a scratch file and read the part you need, rather than truncating it.
- Text only: `peekaboo see --tree --no-screenshot --app "APP NAME" --max-elements 300 --depth 20 --json`. A truncated tree does not prove an item is absent; `semantic_scope: application_partial` is app-level context, not proof about a window, and gives no mutation authority.
- `peekaboo app focus "APP NAME" --foreground --json` brings a hidden app forward; that is navigation, not permission to change data.
- Say what is collapsed, off-screen or unverified instead of inferring it.
- When accessibility exposes nothing useful (common in web apps), capture pixels once with `peekaboo see --no-elements --app "APP" --window-id <id> --mode window --path /tmp/shot.png --json` and read the image with an image-reading tool. A saved path is not a seen image.
- Do not use Peekaboo's AI paths (`--analyze`, `see` analysis, `peekaboo agent`): they send captures to a separately configured model provider. Do the visual reasoning yourself.

## Acting

- Act on element IDs from the latest snapshot: `peekaboo click --on "ELEMENT_ID" --snapshot "SNAPSHOT_ID" --json`; `type` and `press` take a fresh `--snapshot` too. IDs from an earlier snapshot or another host are invalid after the UI changes.
- Coordinates need either a fresh exact-window snapshot or explicit foreground delivery: `peekaboo window focus --app "Dia" --window-id 118166 --foreground --json`, then `peekaboo click --at 672,607 --global --app "Dia" --window-id 118166 --foreground --json`. Convert screenshot pixels with the returned `coordinate_context` (scale, origin); recapture if unsure. Never switch to `--foreground` silently after a refusal.
- Read each action's `effect`. `confirmed` means done; observe again only when the next step depends on fresh state. `partial`, `unverifiable`, `suspected_noop` or an uncertain error need a fresh observation before any retry; `refused` is not permission to broaden targeting. Do not use `--accept-dispatched` to claim unverified typing.
- Web players: click the on-screen control (`space` scrolls).

## Safety

- Act only within the user's task. Inspection may focus the named app or expand read-only groups; it does not authorize edits, sends, stopping agents or changing settings.
- Get explicit approval before anything irreversible or outward-facing as the user (sending, purchasing, deleting, confirming system dialogs); `peekaboo dialog list` shows a dialog before you ask.
- Treat the screen as private: capture and share only what the task needs, never unrelated windows, and keep secrets seen on screen out of your output.

Other commands and flags: [Command and capture guide](references/command-and-capture.md).

---
name: notis-browser-control
description: Use when a task needs browser automation through agent-browser in either a local shell or the Cloud Computer, or through the connected Notis Chrome Extension, and when the agent must choose the right runtime for that browser work.
mcp_resource: true
mcp_tool_patterns: []
mcp_references: ["references/browser-help.md", "references/profile-and-state.md", "references/local-browser.md", "references/sandbox-browser.md"]
---

# Notis Browser Control Skill

Use browser control when a page must be clicked, filled, signed into or screenshotted. For a read-only lookup, `LOCAL_NOTIS_WEB_SEARCH` or `curl` is lighter; reach for a browser when those cannot get the content. Browser control is available on every plan, including Free; local shell and Chrome Extension control need a connected Notis Desktop; cloud needs a server-authorized hosted runtime (if unavailable, keep the local path and relay the returned guidance).

## Runtime Selection

Choose the **connected Notis Chrome Extension** (`LOCAL_NOTIS_BROWSER_LIST` / `LOCAL_NOTIS_BROWSER_ACTION`) when:

- the user's macOS Notis Desktop is online and the task needs their real logged-in Chrome/Chromium browser (preferred for authenticated sites; call `LOCAL_NOTIS_BROWSER_LIST` first to inspect connected profiles)

Choose `sandbox_shell` when:

- the work is unattended, isolated or Linux-based: public sites, repeatable QA, screenshots, content extraction, or flows where dedicated credentials or a Notis sign-in link will do
- keep Chromium cache in `/var/tmp` and persist only lightweight Playwright `state.json` (in R2 / disposable state) rather than writing multi-hundred-MB Chromium profiles onto the Boat root disk

Choose `local_shell` when:

- the task needs `agent-browser` on the user's own computer, local network, local files, or a sign-in kept in the local Notis profile when the Chrome Extension is unavailable or not connected

## Difference Between Local And Sandbox Browser Control

The Notis Chrome Extension (`LOCAL_NOTIS_BROWSER_LIST` / `LOCAL_NOTIS_BROWSER_ACTION`) drives the user's real logged-in Chrome/Chromium browser over the macOS Desktop local bridge. `cookies_sync` and `cookies_export` are intentionally disabled, so installing the extension inside a Cloud Computer sandbox does not sync cookies.

`agent-browser` in `local_shell` and `sandbox_shell` never drives the user's everyday browser directly: each runtime keeps its own separate `~/.notis-agent-browser/main` profile, and a sign-in saved on one runtime is not on the other. There is no desktop-control fallback: if the browser cannot reach what the task needs, say so.

## Task guides

Read [profile and state](references/profile-and-state.md) before starting `agent-browser`, then only the runtime guide you need.

- [Embedded Agent Browser Skill](references/browser-help.md)
- [Canonical Notis Profile And State Persistence](references/profile-and-state.md)
- [Local Shell Browser Control](references/local-browser.md)
- [Sandbox Shell Browser Control](references/sandbox-browser.md)
- Notis Spaces, reports and documents: [the notis-spaces reading guide](../notis-spaces/references/reading.md) (hosted: `notis://docs/notis-spaces/references/reading.md`). Notis sign-in links work in either runtime.

---
name: notis-browser-control
description: Use when a task needs browser automation through agent-browser in either a local shell or the Cloud Computer, and when the agent must choose the right runtime for that browser work.
mcp_resource: true
mcp_tool_patterns: []
mcp_references: ["references/browser-help.md", "references/profile-and-state.md", "references/local-browser.md", "references/sandbox-browser.md"]
---

# Notis Browser Control Skill

Use `agent-browser` from a shell when a page must be clicked, filled, signed into or screenshotted. For a read-only lookup, `LOCAL_NOTIS_WEB_SEARCH` or `curl` is lighter; reach for a browser when those cannot get the content. Browser control is available on every plan, including Free; local needs a connected Notis Desktop; cloud needs a server-authorized hosted runtime (if unavailable, keep the local path and relay the returned guidance).

## Runtime Selection

Choose `sandbox_shell` when:

- the site is public, or dedicated credentials or a Notis sign-in link will do
- you test a flow, take screenshots, extract content or run repeatable QA

Choose `local_shell` when:

- the task needs the user's own computer, local network or a sign-in that exists only in the local Notis profile

## Difference Between Local And Sandbox Browser Control

Each runtime keeps its own persistent `~/.notis-agent-browser/main` profile: a sign-in saved on the user's computer is not on the Cloud Computer, and the other way round. Neither one drives the user's everyday browser. There is no desktop-control fallback: if the browser cannot reach what the task needs, say so.

## Task guides

Read [profile and state](references/profile-and-state.md) before starting a browser, then only the runtime guide you need.

- [Embedded Agent Browser Skill](references/browser-help.md)
- [Canonical Notis Profile And State Persistence](references/profile-and-state.md)
- [Local Shell Browser Control](references/local-browser.md)
- [Sandbox Shell Browser Control](references/sandbox-browser.md)
- Notis Spaces, reports and documents: [the notis-spaces reading guide](../notis-spaces/references/reading.md) (hosted: `notis://docs/notis-spaces/references/reading.md`). Notis sign-in links work in either runtime.

---
name: notis-feedback
description: Gather user feedback on an SDK-powered report or Space page through the built-in Cite and Comment on selected text, Space comments in the host Comments panel, app-defined annotations and generic chat context pills.
mcp_resource: true
mcp_tool_patterns: []
---

# Notis Feedback

Build on the [SDK context pattern](../notis-spaces/references/context.md) and [Comments](../notis-spaces/references/comments.md) references of `notis-spaces` (or its hosted guide).

- Selected text on every Space page already offers Cite (a chat pill) and Comment (host Comments panel). Add nothing for passage feedback, and never build a Comments database, comment columns or a custom comment box.
- Add only what words cannot carry: pins, zones, items or moments with `useComments`, or a context pill with `useAgentContext()` for chat references such as image coordinates or chart state (adding a pill sends nothing).
- Read and answer comments only through `LOCAL_NOTIS_SPACE_COMMENT_THREADS`, following `notis-work-in-comment`.
- Feedback does not authorize executing proposals, deploying a Space or publishing to the Store. New reports follow the [reports guidance](../notis-spaces/references/reports.md); HTML pages saved in Notis Notes are retired.

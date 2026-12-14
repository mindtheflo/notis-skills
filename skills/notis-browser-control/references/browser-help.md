## Embedded Agent Browser Skill

Agent Browser is a browser automation CLI for AI agents: Chrome/Chromium via CDP, accessibility-tree snapshots with compact `@eN` refs, sessions, state persistence and recording. Load the installed version's guidance once per session with `agent-browser skills get core --full`, and a command's `--help` for an unfamiliar flag. Outside normal web pages, `agent-browser skills list` shows specialized guides such as `agent-browser skills get electron`.

Loop (always with the canonical profile):

```bash
agent-browser --profile ~/.notis-agent-browser/main open <url>
agent-browser --profile ~/.notis-agent-browser/main snapshot -i
agent-browser --profile ~/.notis-agent-browser/main click @e3
```

Refs are valid for one snapshot: snapshot again after navigation, a submit, a dialog or dynamic rendering.

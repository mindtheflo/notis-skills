## Local Shell Browser Control

Runs on the user's computer through the Notis Desktop shell bridge. Setup: `command -v agent-browser >/dev/null 2>&1 || npm i -g agent-browser`, then `agent-browser install`.

### Authenticated Sites

Use the canonical `~/.notis-agent-browser/main` profile and the headed sign-in flow in [Canonical Notis Profile And State Persistence](profile-and-state.md). Do not fall back to reading the user's main Chrome profile.

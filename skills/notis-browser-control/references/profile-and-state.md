## Canonical Notis Profile And State Persistence

Notis browser automation uses one shared persistent profile per runtime, `~/.notis-agent-browser/main`, plus one state file per site, `~/.notis-agent-browser/<site>-state.json`.

- Pass `--profile ~/.notis-agent-browser/main` on every `agent-browser` command: a restarted daemon without it opens an empty profile and the user looks signed out.
- Sign-in: `agent-browser close --all`, then `agent-browser --headed --profile ~/.notis-agent-browser/main open <login-url>` so the user can sign in, then right away `agent-browser --profile ~/.notis-agent-browser/main state save ~/.notis-agent-browser/<site>-state.json`.
- Run that `agent-browser state save` again at the end of every automation run that used a sign-in, before `agent-browser close`, to keep rotated cookies. Runs on public pages need no state file.
- Landed on a login page despite the profile: `agent-browser state load` the site's state file (same `--profile`), then reopen the URL. If both are empty, ask the user to sign in once.
- Never drive, copy or attach CDP to the user's everyday Chrome profile: Chrome 136+ blocks it, it endangers their live session and triggers bot detection.
- `~/.notis-agent-browser/` is credential material: never commit it, copy it off the machine, or put secrets in shell history.

### Idle Shutdown

The daemon exits after 1 hour without a command (headed windows are exempt), losing a headless sign-in such as a Notis sign-in link session. For a longer check, start it with `--idle-timeout 4h` (or `AGENT_BROWSER_IDLE_TIMEOUT_MS=14400000`; `0` disables). The value is read only when the daemon starts, so `agent-browser close` (same `--session`, if any) and open again:

```bash
agent-browser --profile ~/.notis-agent-browser/main --idle-timeout 4h open https://www.example.com/
```

### 1Password Service Account Fallback

For a site reached from both runtimes, or any credential login, use a 1Password Service Account (`op` CLI, `OP_SERVICE_ACCOUNT_TOKEN` from the environment, scoped to the vault Notis needs):

```bash
EMAIL=$(op read "op://Notis/example.com/username")
PASSWORD=$(op read "op://Notis/example.com/password")
agent-browser --profile ~/.notis-agent-browser/main fill 'input[name=email]' "$EMAIL"
agent-browser --profile ~/.notis-agent-browser/main fill 'input[name=password]' "$PASSWORD"
```

Then submit and save state as above.

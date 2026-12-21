## Sandbox Shell Browser Control

For authenticated sites on the Cloud Computer, prefer `LOCAL_NOTIS_BROWSER_LIST` / `LOCAL_NOTIS_BROWSER_ACTION` with `browser_id: "cloud-chrome"` (`runtime: "cloud_computer"`), which automatically hydrates headless Chrome from the user's encrypted synced browser sessions even when their computer is sleeping.

Direct `agent-browser` runs on the user's Cloud Computer, isolated from their local profiles, cookies, tabs, extensions and keychain (so do not look for them there). Run Agent Browser through npm:

```bash
npm exec --yes --package agent-browser@latest -- agent-browser --profile ~/.notis-agent-browser/main open https://example.com
```

The profile lives on the Cloud Computer's disk, which is kept while the computer
sleeps, so lasting cookies survive between runs; a session-only cookie ends when the browser closes, so save state as in [profile and state](profile-and-state.md).

Auth: for Notis itself, use a sign-in link (see the `notis-spaces` reading guide). For other sites, use `cloud-chrome` via `LOCAL_NOTIS_BROWSER_ACTION`, the 1Password Service Account flow, dedicated per-task credentials, or a state file the user provisioned for the sandbox.

Keep Chromium cache in `/var/tmp` and persist only lightweight Playwright `state.json` in R2 / disposable state rather than multi-hundred-MB Chromium profiles on the Boat root disk. Agent-callable `cookies_sync` and `cookies_export` stay disabled, and do not install the Notis Chrome Extension in the sandbox to transfer cookies.

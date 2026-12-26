## Sandbox Shell Browser Control

For authenticated sites on the Cloud Computer, prefer `LOCAL_NOTIS_BROWSER_LIST` / `LOCAL_NOTIS_BROWSER_ACTION` with `browser_id: "cloud-chrome"` (`runtime: "cloud_computer"`), which automatically hydrates headless Chrome from the user's encrypted synced browser sessions even when their computer is sleeping.

### Working in cloud-chrome

- Other conversations use the same browser at the same time. Your actions run in your own current tab; open one with `tab_create` (or `navigate`) and pass its `tabId` when you use several. `tabs_list` marks yours with `openedByYou`. Leave the others alone.
- `tab_not_found` or `tab_required` means nothing was done. Open a tab again and re-check the page before repeating the action; never aim it at another tab. `browser_status` shows `lastRestart` if Chrome restarted after a failure. After 20 minutes without any browser activity Chrome also closes: every tab is gone and `lastRestart` is empty.
- The user's computer keeps syncing while you work. A site you use is left alone until 30 minutes after your last action there (sooner if Chrome closed), and a login you change there (such as a switched account) holds for about an hour. If the user signs out, signs in again after that or blocks the site, it applies at once.
- Other conversations use the same logins: switch an account back when you are done, and do not sign out, which can end the user's own session on that site.

### Direct agent-browser

Direct `agent-browser` runs on the user's Cloud Computer, isolated from their local profiles, cookies, tabs, extensions and keychain (so do not look for them there). Run Agent Browser through npm:

```bash
npm exec --yes --package agent-browser@latest -- agent-browser --profile ~/.notis-agent-browser/main open https://example.com
```

The profile lives on the Cloud Computer's disk, which is kept while the computer
sleeps, so lasting cookies survive between runs; a session-only cookie ends when the browser closes, so save state as in [profile and state](profile-and-state.md).

Auth: for Notis itself, use a sign-in link (see the `notis-spaces` reading guide). For other sites, use `cloud-chrome` via `LOCAL_NOTIS_BROWSER_ACTION`, the 1Password Service Account flow, dedicated per-task credentials, or a state file the user provisioned for the sandbox.

Keep Chromium cache in `/var/tmp` and persist only lightweight Playwright `state.json` in R2 / disposable state rather than multi-hundred-MB Chromium profiles on the Boat root disk. Agent-callable `cookies_sync` and `cookies_export` stay disabled, and do not install the Notis Chrome Extension in the sandbox to transfer cookies.

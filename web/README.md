# Raahat web demo

Raahat is a bilingual winter relief PWA. In the [hosted drill](https://3-6-47-62.sslip.io/), residents submit simulated reports and donors pledge supplies. The [coordinator board](https://3-6-47-62.sslip.io/#coordinator) uses Cognito sign-in. Coordinators review the Python planner’s recommendations, approve allocations, and record deliveries. Shared updates persist in DynamoDB. Use fictional details only.

For the complete local stack, follow the [Windows setup guide](../docs/SETUP_AND_TESTING.md#local-setup-on-windows). The standalone Vite commands below run the frontend with browser storage and a local planner by default. They do not start the API or DynamoDB Local.

## Run locally

Use Node.js 24 or later with npm.

```sh
npm ci
npm run dev
```

For a production preview, including the service worker and install manifest:

```sh
npm run build
npm run preview
```

Open the localhost address printed by Vite. To try the offline shell, visit the production preview online first and wait for the service worker to activate. Then switch the browser to offline and reload. Install from the browser menu if supported. The demo stores its language preference and local request and offer drafts in browser storage.

## Checks

```sh
npm run typecheck
node --test tests/demo.test.mjs
node --test tests/pwa.test.mjs
```

The PWA checks require a completed production build. They verify the manifest, PNG dimensions and generated precache list.

## Coordinator access

For real Cognito authentication, see `../infra/README.md`. Missing Cognito configuration locks the coordinator routes by default.

For the fictional local drill only, opt in to the loopback-only Vite server authentication with:

```powershell
$env:RAAHAT_LOCAL_AUTH = '1'
npm.cmd run dev -- --host 127.0.0.1
```

Open the control room and enter the one-time code printed to the terminal. The server keeps an expiring session in memory and sets an HttpOnly, SameSite=Strict cookie. Signing out generates a new code. Restarting Vite clears all sessions. The same environment variable works with `npm run preview -- --host 127.0.0.1`. Static hosting has no local session endpoint. Leave the variable unset for normal Cognito use.

On Windows PowerShell systems that block npm scripts, use `npm.cmd` in place of `npm`. When working in a restricted workspace, Vite's config loader and Workbox may also need a project-local temporary directory:

```powershell
New-Item -ItemType Directory -Force .npm-cache | Out-Null
$env:TEMP = (Resolve-Path .npm-cache).Path
$env:TMP = $env:TEMP
npm.cmd run build -- --configLoader runner
npm.cmd run preview -- --configLoader runner
```

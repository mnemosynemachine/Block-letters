# Cloudflare backend (v4.2 friends beta)

This alternative backend retains the v3.6 JSON `/game` protocol and Python self-hosting remains unchanged. It uses ES modules, not TypeScript: there is no transpilation or application npm runtime dependency. The `GameHub` Durable Object serializes mutations and uses private SQLite storage. The Worker accepts HTTP and WebSocket requests only on `/game`, `/healthz`, and `/ws`. The Worker serves the frontend from docs as static assets, with GitHub Pages supported as a fallback.

## Release gate

1. Keep this development branch out of production until both the existing Game tests and the Cloudflare Worker tests workflows pass. Local Node SQLite tests are not a substitute for `workerd` tests.
2. On the Workers Free plan, import this repository and use name `block-letters`, project root `/`, empty build command, `npx wrangler deploy`, preview builds off. The `wrangler.jsonc` migration creates the SQLite class automatically. No D1 database, paid plan, domain, or runtime secret is required. Never share the build API token.
3. After deployment, test `/healthz`, then enter the exact HTTPS Worker origin in `docs/index.html` as `SERVER_URL`. Do not change `CLIENT_ORIGIN` unless the frontend origin changes. GitHub Pages projects under the same account share that origin, so only trusted code should be published there.
4. On separate devices, test signup, login, 2–4 player games, challenges, turn deadlines, reconnect, standings, deploy persistence and responsive layout. Until validated, treat it as an invited-test beta, not a prize competition.
5. Monitor free-tier limits in the account dashboard; do not upgrade the plan automatically. The code bounds active rooms (1,000 total; 12 per account) and open WebSockets (128 per hub). These are defensive limits, not a benchmark or traffic guarantee.

## Persistence and security

- Salted scrypt (N=32768, r=8, p=3) and hashed 12-hour bearer sessions. Passwords and raw tokens are never stored. Sign-in attempts are rate-limited in SQLite by name and a hashed client IP. General request rate limits are in-memory and may reset after hibernation; they are not an edge DDoS defense. Authentication has one concurrent expensive hash per hub.
- Rooms, active games, members and standings persist in SQLite. Revision checks and a single atomic transaction prevent duplicate final results; a rejected move leaves a pending challenge intact. Rooms expire after 24 hours without a mutation, not simply on restart. Accounts and standings persist. There is no automated backup/export yet.
- The immutable 183,997-word independent house list is bundled with the Worker. Exact line matching avoids parsing a large Set on each invocation. No licensed NWL is bundled; online NWL games are unranked and use manual rulings. The existing Python server still supports a separately licensed list.
- The Worker validates origins and bounded request bodies; each seat sees its own rack only. WebSocket clients authenticate in their first message (no session in URLs); notifications contain only room/revision and trigger authenticated state fetches. The client polls every 30 seconds when connected, every 5 seconds if disconnected, and suspends when hidden. Alarms schedule real review/forfeit/cleanup deadlines, not a fixed heartbeat. One hub is intentionally simple for an initial small beta; shard rooms before a large launch.
- HTTPS/WSS only for the public frontend. No moderation, password recovery, deletion UI, anti-collusion guarantee, production load test or independent audit yet. Add abuse monitoring and backup strategy before unrestricted launch. Keep the Cloudflare account on Free: resource limits can interrupt service.
- `SERVER_URL` is configured for the published Worker and GitHub Pages hostnames. Local CI exercises the real Worker runtime; live resource consumption, physical-device behavior and deployment are not established by CI. The static _headers file applies only to static assets; JSON API security headers are set by the Worker.

## Tests

`npm test` exercises the rules and a Node SQLite storage adapter. `node worker/test-http-server.mjs` plus `node test-client.cjs` runs the existing DOM simulation against the new backend. Actual `workerd` integration requires installing the pinned Wrangler version and running `npx wrangler dev --local --port 8766` followed by `node worker/test-live.mjs`. The GitHub workflow performs a dry-run bundle and that smoke test. No production credentials are required for CI. The npm lockfile is not yet generated; network access is required to resolve and audit transitive dev dependencies.

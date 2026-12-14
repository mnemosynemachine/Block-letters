# Tile & Error

A public-source beta candidate for a server-backed word game for 2–4 friends. Includes solo and shared-device play, with no payments or prizes.

## Run the game

Extract the ZIP. Open a terminal in the folder containing this README. Use Python 3.10+ with SQLite and hashlib.scrypt. No third-party packages are needed.

```sh
python3 server.py
```

Open http://localhost:8080 on that computer. Sign up with a unique player name and a 15–128 character passphrase. Use a unique passphrase and save it securely. There is no email or recovery service. Each player signs in separately for online games. For testing, use different tabs. Choose Online, select host settings, create a room and give friends the room code. Rejoin using the same account and code. For shared-device play only the host signs in. Guests are local, and the game clears on reload.

## Upgrading to v3.6

Point BLOCK_LETTERS_DB at your existing SQLite file **before first startup** to retain your accounts and archived standings; v3.6 starts a separate house-list leaderboard. Docker keeps the same /data/game.sqlite3 path. Keep the original database backed up. Existing room codes can be re-entered after signing in while the original server is still running. Restarting ends in-memory games.

## Accounts and leaderboard

The server stores salted scrypt verifiers, hashed session tokens and completed results in SQLite. The default database is ~/.block-letters/game.sqlite3. Set BLOCK_LETTERS_DB to an absolute file path on a private persistent disk before starting. Protect the database and its backups. Never place it under docs or commit it to Git. Login sessions expire after 12 hours. Browser credentials are held in memory. A reload requires sign-in. Only the last room code is saved per player in tab storage. Sign out on shared devices.

Leaderboard ranks only completed online house-list games created with the Tournament preset by wins, then total final points, then highest game, then player name. A tie for first counts as a tie, not a win. Only the top 10 players are displayed. All other presets, including Custom set to 25 minutes, shared-device, incomplete and preview games are excluded. Older results remain in their previous tables and never enter the new house-list standings. The server calculates scores, binds seats to accounts and stores each result once. Rankings persist across restarts when the same disk is mounted. In-progress rooms are in memory. Rankings are intended for friendly games; collusion, multiple accounts and intentional acceptance of invalid words remain possible. Manual rulings are unranked.

## Hosting

### v3.6 beta candidate (Docker Compose)

From the extracted directory run `docker compose up -d --build`. The included Compose file binds only to localhost, keeps accounts and standings in the named `game-data` volume, drops Linux capabilities and restarts on failure. Check `docker compose ps` and open http://localhost:8080 on the host. `curl -fsS http://127.0.0.1:8080/healthz` checks the HTTP service and database connection. To allow friends to connect remotely, route an HTTPS reverse proxy or a private authenticated tunnel to port 8080. Do not expose plain HTTP publicly. No DNS or external service is provisioned by this package. Do not run `docker compose down -v` unless you intend to erase the stored accounts and rankings. The Docker build context is allowlisted; no private dictionary or database is included. If licensed NWL data is available, add a read-only mount from a private host path and set `BLOCK_LETTERS_NWL` to the mounted file path. The default uses the independent house dictionary for ranked and unranked games. NWL games are unranked.


Use a single Python process behind HTTPS with a reverse proxy or an HTTPS Python web service. Set PORT if needed. Browser sign-in requires HTTPS except for localhost. For Docker, mount a persistent volume at /data writable by UID 10001. Apply rate limits at the edge. The built-in sign-in limiter uses the direct peer address, so a shared proxy can group players together. Restrict access to invited testers until edge rate limiting, moderation and browser/load tests are verified. There is no account moderation, password recovery or public-abuse monitoring.

## GitHub Pages

1. Deploy the Python service first. GitHub Pages only serves the client. Both game modes need the account server.
2. Recommended: serve the frontend from the Python backend with SERVER_URL empty (same origin). Separate-origin deployment requires explicit CLIENT_ORIGIN and separate testing. Do not put secrets in the HTML.
3. Commit the extracted code with docs at repository root. Select Settings → Pages → Deploy from a branch → main → /docs. Publish the house dictionary and both license notices with the client. Keep private NWL files and databases outside the repository.
4. Check sign-in and create a room. Have a second account join. Use the leaderboard after a completed match. The server requires the same release of the client.

## NASPA Word List

Unranked games default to the independent [house dictionary](WORD-LIST.md) with automatic challenge rulings. Hosts can also select NWL2023. Tournament mode uses the independent house list. Optional unranked games may use [NWL2023](https://www.scrabbleplayers.org/w/NWL2023) only with appropriate permission. The game checks every word formed in a challenged play. The official file is separate. Request the appropriate [software license](https://www.scrabbleplayers.org/w/Licensing) from NASPA at info@scrabbleplayers.org. Ask for the NWL2023 plain text or JSON export for a multiplayer game. Keep it outside your repository, web root and Docker build context.

**Automatic online decisions.** Run the following with the private file. For hosted deployments, mount the file read-only and set BLOCK_LETTERS_NWL to its server path. Restart the process and check that the lobby reports automatic rulings.

```sh
python3 nwl.py /private/NWL2023.txt
BLOCK_LETTERS_NWL=/private/NWL2023.txt python3 server.py
```

The importer checks ASCII word lengths, 196,601 distinct entries and the edition label in NASPA JSON. These checks catch incomplete files but cannot prove authenticity. Only use a file obtained from NASPA. A configured invalid file stops startup. Online clients cannot override the dictionary or download it from the game. For pass-and-play, select the permitted file on the device under Game rules. It stays in memory on that device.

**Manual rulings.** When no list is supplied, the challenger opens [NASPA Word Judge](https://scrabbleplayers.org/cgi-bin/wj.pl) or uses another authorized NWL2023 reference. Confirm the edition, check all words formed in the challenged play together and record the agreed result. The game cannot independently verify a manual ruling. Manual games are not counted in the leaderboard.

## Challenge window

All words formed in a challenged play are checked together. Legal placement and rack ownership are always required. Every opponent can challenge immediately, regardless of whose turn comes next. One shared 60-second countdown starts when the server receives a valid placement. It ends sooner if the next player submits a valid move, passes or exchanges tiles. A draft or a rejected move leaves the window open. Accept waives only your own opportunity. If all opponents accept, the play is confirmed immediately. The previous player draws replacements on confirmation. The countdown also runs for a final play, with game clocks paused if no further play is possible.

Tap Challenge play to check every word formed by that move. No individual selection is needed in any game mode. In shared-device mode choose Review without showing tiles during handoff, select the actual challenger, and return the device to the active player afterward. Each opponent has one challenge per play. Only one ruling at a time is allowed. A challenge filed before the deadline can be resolved afterward. The challenge countdown never restarts or pauses. Online, the server processes submissions in order and rejects stale challenges. The countdown on the screen is an estimate subject to network latency.

 If any word formed in the challenged play is invalid, the whole play is withdrawn and the player loses that turn. Otherwise the host setting applies. Lose a turn queues a forfeit for the challenger. Free challenges have no penalty. The five-point option awards the maker 5 points per unsuccessfully challenged word. Earlier independent forfeits stand. A withdrawn play loses all provisional points.

## Draw, clocks and scoring

Draw without replacement from the full bag. Blank beats A. Return all drawn tiles, shuffle and repeat for tied leaders only. Deal seven after the draw. The starting player must cover H8 with at least two letters. Bonuses apply only on newly covered squares, in each word formed. Letter premiums precede multiplying word premiums. Using seven tiles adds 50 points once. Blanks stay at 0 points. A swap requires at least seven tiles left and ends the turn.

Standard is the default at 15 minutes per player. Blitz gives 5, Rapid 10, and Tournament 25. Custom allows 1–180 whole minutes. Casual has no timer. The active clock turns orange below five minutes and red below one. Sound is off by default. Use Sound on for optional alerts at five minutes, one minute, ten seconds and zero. Two uninterrupted rounds of passes end a non-tournament game. An exchange breaks the streak. Tournament play ends after six scoreless turns including swaps, failed plays and forfeits. The next active player’s clock runs during handoff and ordinary review. A challenge filed by another player never transfers the active clock. Manual adjudication pauses the clocks. The online server measures elapsed time even when the tab is closed. Every started minute of overtime measured in whole seconds deducts 10 points at settlement. At 10 minutes of overtime, Tournament alone ends automatically. The forfeiter is ineligible to win and the highest remaining adjusted score wins, with ties shared. Any pending play stands. These presets implement this game's chosen rules and are not certified tournament software.

An accepted play that empties a rack with an empty bag ends either format. A full board alone does not. Deduct each remaining rack and give the total to the player who went out, if any. Overtime deductions are separate and never transferred. The standings show starting score, net adjustment and final score.

Inactive rooms are pruned after 24 hours by the server watchdog or on create/join. A disconnected seat can stall play. A signed-in player can reclaim a seat by joining with the same room code.

## Tests

Run `python3 test.py` for HTTP and rule tests. For client logic, run `BLOCK_LETTERS_DB=:memory: PORT=8765 python3 server.py` and then `node test-client.cjs` with Node 22+ in another terminal. The client tests simulate DOM actions. They do not test visual rendering.

### Optional Cloudflare Workers Free backend (v3.7 beta candidate)

See [CLOUDFLARE.md](CLOUDFLARE.md) for the separate serverless implementation, release gates, test instructions, free-tier assumptions and deployment settings. The original Docker/Python backend is unchanged. Do not configure a production frontend URL until the Cloudflare build and runtime tests succeed.

## Solo play (Cloudflare)
Easy is practice. Signed-in players may submit self-reported personal bests for completed Medium or Hard games. Only one best score per account and difficulty is stored, together with the opponent score and game speed. Each category displays the top 10. Solo play runs locally and sends no move history. The Python backend does not support shared solo rankings.

## v4.0 interface
A whole-play challenge applies in all modes, including Tile & Error tournaments (house-rule adaptation). The existing 60-second window and host-selected penalties remain. The solo opponent pauses briefly before each move; turn feedback and tile reveals use CSS only, respect reduced-motion preferences, and need no assets. Move history is grouped client-side, with resolved proposals consolidated, no added server storage, and the release number visible in the footer.

## v4.1 human-style opponents
Easy, Medium and Hard use the top 4,500 / 12,000 / 30,000 legal spoken-English word forms from the independently licensed SUBTLEX-US frequency data, with different search budgets and preference for familiar words. Computer uses the full 183,997-word house dictionary and a larger bounded search. The full house list remains the authority for challenges at every difficulty. Vocabulary tiers are one static cached text download (~252 KB raw), no inference API. Easy is practice-only; Medium, Hard and Computer have personal-best rankings; existing Medium and Hard personal bests are preserved (scores across opponent versions are not directly comparable). See `docs/BOT-VOCABULARY-LICENSE.txt` for source, modifications and license.

## v4.2 reliability review
Solo games save one unfinished game locally in browser storage. Resume preserves submitted tiles, rack, bag, scores, review window and elapsed clocks at last save; unsent drafts return to rack. Closed-app time does not count. Starting a new solo game asks before replacing a saved game. No account credentials or server records are stored. A different account cannot resume the prior owner's save through the UI. This is device-local recovery, not a tamper-proof record or cloud sync. Hard/Computer consider rack balance; exchanges preserve blanks and reduce awkward duplicates. Static Cloudflare responses have security headers. The single-hub architecture and self-reported rankings remain intentional friends-beta trade-offs.

## v4.3
One category selector covers online Tournament and solo Medium, Hard and Computer Top 10 standings. Old SQLite scores migrate without deletion. Touch or mouse drag placement complements tap placement. Rematches retain settings and use a fresh bag; online players join the new room. Resigning ends the match and rolls back a pending play; group resignations are unranked. Fixed-size game counters track points per turn, best word and bingos. Personal totals are local to the browser with bounded recent-game deduplication. Page appearance supports Auto/Light/Dark, independent of board theme. Installable web app caches public assets only; no new sounds. Dictionary credits are linked in the footer. Older tournament lexicons are not bundled without redistribution permission.

## Version display and board finishes
The footer displays only the semantic version (for example `v4.3.3`); never append patch labels. Board-material settings appear only inside a match; page appearance is available everywhere. Local CC0 material textures are credited in `docs/credits.html`.

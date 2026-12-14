# Security and public deployment

Status: v4.2 friends-beta candidate. Not independently audited or ready for high-stakes competition.

- Run behind HTTPS on a single instance with a private persistent disk; do not expose the Python development HTTP port directly to the internet.
- Keep `BLOCK_LETTERS_DB` outside the web root. Back up SQLite with the SQLite backup API or while the service is stopped; include WAL state in any live backup strategy. Do not publish backups or licensed NWL files.
- Passwords use salted scrypt; sessions are random bearer tokens, hashed at rest and expire after 12 hours. No recovery flow or email is implemented.
- Server bounds connection workers, body size and authenticated request frequency, restricts cross-origin requests, and limits rooms per account. Set additional edge IP/request/connection limits, bot protection, monitoring and abuse controls before unrestricted access. The server uses the direct peer address for authentication throttling; proxies can cause shared limits.
- Only independent house-list Tournament games enter multiplayer standings. Medium/Hard solo records are self-reported and not suitable for prizes. Scores are calculated on the server. Manual rulings never rank. Collusion, multiple accounts, deliberate non-challenges and farming remain possible; do not award prizes.
- Python online games are in memory; Cloudflare online rooms persist in SQLite. Solo games have a local browser save. No account reset, account deletion UI, independent penetration test, moderation tools, or production load test yet.
- Report vulnerabilities privately through the repository's Security tab if private vulnerability reporting is enabled. Do not post secrets or exploit details in public issues.

Cloudflare static assets use frame denial, nosniff, referrer and permissions policies, and a restrictive CSP with inline script/style allowances required by the current single-file frontend. The CSP is defense in depth, not a complete XSS guarantee. Local saves contain game state only, are accessible to someone with access to the same browser profile, and do not contain bearer sessions or passwords. They cannot establish ranked integrity.

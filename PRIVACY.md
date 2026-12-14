# Privacy notice (beta draft)

The game stores player handles, salted password verifiers, hashed temporary session tokens and completed ranked match scores. Public standings display handles and aggregate scores. Active rooms and authentication throttling are held in server memory. The hosting provider may independently record connection and access metadata. No payments, real bitcoin, or email addresses are required. Do not reuse passwords or use identifying handles. Session tokens expire after 12 hours. The operator must establish retention, deletion requests, contact details and the hosting provider's privacy disclosures before unrestricted public registration. This is a draft, not a published final privacy policy.

For the optional Cloudflare backend, Cloudflare hosts account verifiers, hashed sessions, room state and rankings in its managed SQLite storage. Sign-in rate-limit records include a hash of the connecting IP, expiring from the rate-limit table on subsequent sign-in attempts. Games expire 24 hours after their last mutation. Account deletion and automated recovery are not yet implemented.

Signed-in players may choose to post their solo personal best. The Cloudflare backend stores at most one score per account and difficulty (Medium or Hard), with the computer's score and game speed. Top-ten public standings show the player's handle and those score fields. Guest solo play sends no game results or move history.

Solo autosave keeps one unfinished match on the browser/device, including the board, both racks, bag, scores and clock/review state. No password or session token is saved. A new game replaces the saved game after confirmation; finishing removes it. Clear browser site data to remove the local save. Other people with access to the browser profile may inspect local storage. No server sync is performed.

Computer solo scores use the same one-best-per-difficulty storage as Medium/Hard. Appearance preferences and aggregate personal statistics are stored on the device, not synced. Offline cache contains public static assets only, never account responses or tokens. Clear site data to remove local preferences, statistics and cache.

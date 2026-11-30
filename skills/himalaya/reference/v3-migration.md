# himalaya v2 → v3 (3.0.0, 2026-11-26)

Source: upstream MIGRATION.md + CHANGELOG, **re-verified on 3.0.0 against real mailboxes**. A 2.x config loads unchanged unless it holds a key v3 no longer knows or several `default = true` accounts (tested with a real 3-account config: load + `account check` pass).

## Config
- No wizard; start from `config.sample.toml` (`share/doc/himalaya/`). Unknown key → load fails naming the line (2.2.1 ignored them silently — fix typos now).
- `HIMALAYA_CONFIG` is **silently ignored**: pass `-c "$HIMALAYA_CONFIG"`. `-c` is one path per flag (no `:` split); every default path is deep-merged.
- Several `default = true` refused. `-a default` now means an account *named* default.
- Removed: m2dir backend, `table`/`*-color`/`datetime-relative` options, `-w/--max-width`.
- New: account-level `tls` table (+ mTLS), `maildir.layout`, `message.reply|forward.posting-style`.

## Search (rewrite every query; old syntax returns 0 results, exit 0)
| v2 | v3 |
|---|---|
| `from alice` | `from:alice` (also `to: cc: bcc: with:`) |
| `subject "weekly report"` | `subject:"weekly report"` |
| `body invoice` | `body:invoice` or bare `invoice` |
| `flag seen` / `not flag seen` | `is:read` / `is:unread` (`is:flagged|answered|draft`) |
| `flag <kw>` | `tag:<kw>` |
| `attachment` | `has:attachment` — **advertised but refused by IMAP (rc 1)**; filter on `hasAttachment` in JSON |
| `message-id <id>` | `mid:<id>` |
| `after 2026-11-14` / `before …` | `date:2026-11-15..` / `date:..2026-11-13`; `date:2d`, `date:5h` |
| `a and b`, `a or b`, `not a` | `a b`, `a or b`, `not a` or `-a` |
| `order by date desc` | `--sort newest-first` (`oldest-first`, `title`, `sender`) |

Text matches whole words on local stores; Gmail refuses prefix `repo*`; Graph refuses `date:2d`.

## Output
- Text: header-less columns under `Account:`; `Error:` lines for items not served. Script against `--json`.
- JSON keys camelCase (`nextPage`, `messagesTotal`, `threadId`); absent = `null` (not `""`/`0`); flags `{raw,iana}`; addresses `{name,email}`; `--raw` → `{data(base64),size,mime}`; lists carry `total`, `nextPage`, `errors`.
- Writes print receipts, not `{"message":...}`: send/save `{id,saved,sent,queued,errors}`, move/copy `{count,queued}`, delete `{action,count,ids,queued,errors}`. Read `queued` before `sent`.
- **Text output of a failed write can still read "Successfully added flags to 0 message(s)"** while exiting 3 — trust the exit code/`errors[]`.

## Exit codes / errors
0 ok · 1 no answer (network, TLS, local) · 2 bad command line (`usage-invalid`) · 3 server refusal or partial result with `errors[]`. JSON failures carry a stable `code` (`json-schema himalaya-error` lists ~57; bad auth is `code: null`). Notables: `mailbox-not-found`, `message-not-found`, `capability-missing`, `search-unsupported`, `rate-limited`, `page-token-invalid`, `mailbox-duplicate` (treat as success in create-if-missing scripts).
- `account check` exits 3 when a backend fails (v2: 0). `flag|message` ops on a stale id exit 3 (v2: 0, silent).

## Command changes
- `-f/--flag` once per value; `message read --seen` marks seen (reading alone never does); `--no-save` needs `--send`; reading on JMAP/Gmail/Graph is scoped to `-m`.
- `attachment download` skips inline parts unless `--inline`; files created 0600.
- `maildir|mbox message save` → `add`; `pimdir queue` row/handle shapes changed.
- Unified `mailbox create|rename|delete` on every backend; `vacation get|set` (JMAP/Gmail; IMAP refuses, naming `sieve`); `message parse [EML]` works offline with no account.

## Build note
Homebrew's 3.0.0 includes `+vendored`; the upstream release tarball does not. Behaviour tested on the tarball; the CLI grammar is the same.

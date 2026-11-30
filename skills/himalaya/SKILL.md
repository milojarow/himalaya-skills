---
name: himalaya
description: Use when reading, searching, organizing or composing email from the terminal via the himalaya CLI (IMAP/SMTP, v2 and v3) — listing/searching messages, managing folders/flags/attachments, sending/replying/forwarding, HTML mail with inline images/tables/attachments via mml or a python builder, cross-account sending, or setting up an account against Gmail, Google Workspace, Migadu, iCloud, Outlook, Yahoo or generic IMAP/SMTP.
---

# Himalaya — terminal email (IMAP / SMTP) — v3 verified, v2 compatible

Drive the [himalaya](https://github.com/pimalaya/himalaya) CLI to read, search, organize and compose email. Everything marked **verified** was run against real mailboxes (Gmail, Google Workspace, Migadu) on **2.2.1 and 3.0.0** in the 2026-11-30 test campaign; see [reference/verified-recipes.md](reference/verified-recipes.md).

> **📬 ACTIVE-SKILL MARKER:** Prefix your reply with 📬 **only on turns where the work touches the `himalaya` / email-CLI domain** — listing, reading, searching, moving or flagging mail; composing/replying/forwarding or building MIME/HTML mail; account setup against an IMAP/SMTP box. On turns that do NOT touch it, **omit 📬** even if the skill loaded earlier. If other active skills also apply to the same turn, **stack their emojis** in the prefix.

## Overview

`himalaya` is a single-binary CLI email client (IMAP/SMTP; v3 also JMAP, Gmail API, Graph, Maildir, mbox, Sieve). One config (`~/.config/himalaya/config.toml`) defines named accounts; everything else is subcommands on those accounts. **v3 is a low-level CLI**: plain text for a glance, `--json` for scripts/agents. It does **not** open editors, render tables or compile MML.

## When to use

- Listing, searching, reading mail from the terminal (any IMAP provider).
- Managing mailboxes, flags, attachments; sending, replying, forwarding.
- Rich email (HTML + tables + inline images + attachments) — via `mml` or the bundled python builder.
- Cross-account sending/verification between your own mailboxes.
- Setting up an account for a fresh box.

**Not for:** running a mail server (see `posteio-skills`).

## Prerequisites

- `himalaya` on `$PATH` (install: [reference/installation.md](reference/installation.md)); `mml` (`~/.local/bin/mml`) for MML compilation; `python3` for the rich-mail builder.
- A configured account. **There is no wizard** (`account configure` does not exist on 2.2.1 or 3.0.0): copy `config.sample.toml` or see [reference/configuration.md](reference/configuration.md).

## ⚠️ Check the major version first

**`himalaya --version` before assuming syntax.** v1/v2/v3 differ; the commands below are **v3 / v2** where they diverge.

- **v2 → v3 breaking changes** (details: [reference/v3-migration.md](reference/v3-migration.md)): search syntax (`from alice` → `from:alice`; the old syntax **silently returns 0 results, exit 0**, on v3), camelCase JSON keys, `null` instead of `""`/`0`, `--raw` JSON is `{data(base64),size,mime}`, an unknown config key **fails the load**, `HIMALAYA_CONFIG` is **ignored silently**, `-w/--max-width` is gone, text output is header-less columns, a failure exits **3** with an `errors[]`/`code` where v2 exited 0.
- **v1 → v2** ([reference/v2-migration.md](reference/v2-migration.md)): flags renamed (`--folder`→`--mailbox`, `--output json`→`--json`), transport is a URL, `template`/`message write`/`--preview`/`message export` gone.

## ⚠️ Yahoo IMAP throttling — read this first

**Chained IMAP commands against Yahoo trigger a silent, IP-level block** that lasts 25+ minutes and starts rejecting even `LOGIN` (`IMAP4rev1 Server logging out`) despite correct credentials. The fastest trigger is **chained `SEARCH`/fetch across non-INBOX folders** (`Archive`, `Sent`, `Junk`, `Bulk`). Aggressive retries reset/extend the block.

**Minimum rules for Yahoo:** one command at a time (no loops/parallel), `sleep 30`+ between commands, avoid chained searches on non-INBOX folders, and if blocked **stop and wait out the full window** — don't retry. For bulk work, snapshot once (`himalaya envelope list --json --page-size 50`) and operate on the cached output.

This severity is Yahoo-specific; Gmail, iCloud, Outlook and own-domain IMAP apply softer limits — keep them civilized but reserve the heavy pacing for Yahoo. Full detail and per-provider notes: [reference/provider-quirks.md](reference/provider-quirks.md).

**himalaya opens one IMAP login per command** — fine interactively, dangerous in bulk. For anything massive against a rate-limited provider, **use `himalaya repl` first** ([reference/repl.md](reference/repl.md)): one login for the whole session. Untested against Yahoo; if it is not enough (several folders, many bodies, N moves), step out of himalaya and use **one raw IMAP session with `FETCH` by sequence range and no `SEARCH`**. Validated pattern: [reference/provider-quirks.md](reference/provider-quirks.md) §Bulk sweeps.

## Quick reference

`-a <account>` goes **AFTER** the subcommand (`himalaya envelope list -a personal`).

| Want to… | v3 | v2 (2.2.1) |
|---|---|---|
| List inbox | `envelope list` | same |
| Specific mailbox / page | `envelope list -m Sent --page 1 --page-size 20` (`-s` = `--page-size`; `--page 0` refused) | same |
| **Search** | `envelope search from:alice subject:report is:unread date:2d --sort newest-first` | `envelope search "from alice and subject report"` |
| Read | `message read 42 -a acct [-m Sent]` | same |
| Raw MIME | `message read 42 --raw` (JSON: base64 `data`) | same (plain text) |
| Mark seen while reading | `message read 42 --seen` | same |
| List mailboxes | `mailbox list` | same |
| Create / rename / delete mailbox | `mailbox create\|rename\|delete` | `imap create\|...` |
| Move / copy | `message move --to "Archive" 42` / `message copy --to X 42` | same |
| Delete | `message delete 42` (trash-first; needs a correct `mailbox.alias.trash`) | same |
| Flags | `flag add\|remove\|set --flag seen 42` (v3 also `important`,`junk`) | same; stale id exits **0** "Successfully…" |
| Attachments | `attachment list 42`, `attachment download 42 --dir D` (v3: `--inline` for inline parts) | same |
| Send plain | `message compose --from "N <a@x>" -t b@y -s S --body B --send` | same |
| Reply / forward | `message reply 42 --body B --send`, `message forward 42 -t b@y --send` | same |
| Reply-all | `message reply 42 -A --send` | **no `--all`**: `reply 42 -t SENDER --cc OTHERS` |
| Send ready .eml (any MIME) | `message send < f.eml` | same |
| Save a copy to Sent | `message add -m Sent -f seen < f.eml` (Gmail auto-saves SMTP sends — don't) | same |
| Accounts | `account list`, `account check -a X` (v3: exit 3 on failure; `account capability`) | check exits 0 even if dead |
| JSON | append `--json` | same, kebab-case keys |
| Debug | `RUST_LOG=debug himalaya <cmd>` | same |

- **`--from` is only needed when the account has no sender identity.** Set `email = "..."` and `display-name = "..."` per account (valid on 2.2.1 and 3.0.0) and From is filled automatically. Without either, compose fails `No From header found` and sends nothing.
- **A nonexistent mailbox is an ERROR, not an empty list** — v2: rc 1 `IMAP SELECT failed: NO … does not exist`; v3: rc 1, code `mailbox-not-found`. (Older skill versions claimed otherwise; it was wrong.)
- **`envelope list from x subject y` is rejected** — searching is `envelope search`. v2 syntax on v3 returns **0 results with exit 0**; always re-test a search you rewrote.
- **`message read` does not mark mail seen** on either version (`--seen` does). Don't add a "flag remove seen" step after reading.
- **`flag add --flag deleted` is rejected on v2** (`deleted` is not an allowed flag value there). Use `message delete`; for the raw IMAP route: `imap store <uid> -f '\Deleted'` then `imap expunge "<box>"` — **folder-wide** (see provider-quirks).
- **Message IDs are scoped to the mailbox.** Re-list after moving between mailboxes; don't cache Gmail Sent ids (re-appending a Message-ID changes the UID).
- **After any write, re-search to confirm.** A write can fail with rc 1 and still take effect (`message delete` on Workspace returned "System Error" yet had moved the mail), and v2 reports success for stale ids.
- **Gmail trash alias:** the real folder may be `[Gmail]/Bin` (UK/AU/KE locales) — `mailbox.alias.trash` must match `mailbox list`, or `message delete` fails rc 1.
- `imap expunge` / `message delete` timing: attachment ops on large messages took 27–40 s; allow 60 s+ timeouts.

Rich mail, **HTML replies with a real quoted original** (`scripts/build_reply.py`), MML, inline images, tables: **[reference/composing-messages.md](reference/composing-messages.md)** (verified recipes). Per-backend groups (`imap`, `jmap`, `gmail`, `msgraph`, `maildir`, `smtp`, `sieve`) hold protocol-specific verbs.

## New in v3 (all verified on 3.0.0)

- `himalaya mcp` — MCP server over stdio. Default tools (read-only): `account_capability, mailbox_list, envelope_list, envelope_search, message_read, message_compose, message_reply, message_forward, attachment_list, attachment_download`. `--allow-write` adds mailbox/flag/message writes; `--allow-send` adds `message_send`. Arguments are kebab-case (`page-size`). Attachment cap `--max-attachment-size` (10 MiB).
- `himalaya repl -a ACC` — one command per line over a **single connection** (verified 8.9 s → 3.6 s for 5 commands; removes the per-command login behind the throttling below; not tested against Yahoo itself). Pass `--json` per line for one-value-per-line framing; `message send` takes a **file path**, not stdin; `-a`/`-c` lines are refused; exit code is always 0, so check each answer's `code`. Recipes: [reference/repl.md](reference/repl.md).
- Stable error `code` in JSON failures (`json-schema himalaya-error` lists them), `--page-token`/`nextPage`, `total`, `account capability`, `message parse`, `json-schema <name>`.
- Exit codes: 0 ok, 1 no answer (network/TLS/local), 2 bad command line, 3 server refusal or partial result (`errors[]`).

## Scripting himalaya

**himalaya prints failures to stdout** (`Error: … Suggestions:`) on both versions with stderr empty, so a wrapper that slices `stdout` without checking the exit code forwards error text as if it were mail. Read `returncode` first; prefer `--json` and the v3 `code`. `mml compile` **exits 0 on parse errors** and prints them to stdout — check the output starts with `MIME-Version` before piping to `message send`. Full rules and bulk-read patterns: [reference/scripting.md](reference/scripting.md). **After any send that "timed out" or "failed", verify before retrying** (a slow Sent-copy append can outlast your timeout and a retry double-sends to a real recipient): [reference/troubleshooting-send.md](reference/troubleshooting-send.md), which also covers raw-send attachment traps and SMTP port/IPv6 faults.

## Configuration (one-line)

No wizard. Hand-write `~/.config/himalaya/config.toml` per [reference/configuration.md](reference/configuration.md). v3 refuses unknown keys (naming the line); 2.2.1 ignores them silently, so a 2.x config can be wrong and still "work". Validate with `himalaya account check -a <acct>`. `mailbox.alias.inbox` is optional on both (falls back to the inbox role).

## Common mistakes

- **`-a` before the subcommand** — put it after.
- **Stale message IDs** after moves; **bulk-move loops** shift IDs — snapshot once (`envelope list --json --page-size 100`) and key on Message-ID, or re-list before each move.
- **Assuming a syntax from another major version** — check `--version`.
- **Plaintext password in config** — use `password.command`.
- **Using `message write`/`template send`/`message export --full`/`-H`** — they do not work on 2.2.1/3.0.0 (`write` is just an alias of `compose`, prints a template, opens no editor).
- **Sending MML through `message send` directly** — himalaya does **not** compile MML; it goes out as literal text. Pipe through `mml compile` first.
- **MML `<#part disposition=inline id=...>`** for inline images — mml 1.1.1 rejects `id=`, `content-id=`, `cid=`. Use the python builder (`scripts/build_email.py`).
- **Parsing 2.x JSON as a bare array / reusing 2.x key names on v3** — lists wrap (`{"envelopes":[...]}`), v3 keys are camelCase.
- **Comparing Message-IDs unnormalised** — list gives them without `<>`, the raw header with.
- **Assuming a missing delivery is lost** — check the recipient's Spam; 3/6 hand-built Migadu→Workspace mails landed there despite SPF/DKIM/DMARC pass.
- **Retrying a send after a timeout** — check Sent and the recipient first ([troubleshooting-send.md](reference/troubleshooting-send.md)).
- **Raw `message send` for attachments** — it sends exactly the bytes given; use `compose --attach` or the builder.
- **Hammering Yahoo** — see throttling section.


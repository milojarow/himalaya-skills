# Test campaign 2026-11-30 — what was verified, how, and what was not

**Setup.** himalaya 2.2.1 (upstream tarball) and 3.0.0 (upstream tarball) against three real accounts: Gmail, Google Workspace and Migadu. Every call went through a logging wrapper (cmd, rc, stdout, stderr, duration). Test mail was tagged `[HML-1130 …]`, sent only between the three owned accounts, and cleaned up. Evidence mined from ~35 prior sessions showed real use: read/search on the Migadu account, `message send < eml`, `message add -m Sent`, attachment download, `--raw` reads, bulk read loops.

**Area map (MECE):** A read · B organize · C compose · D cross-account delivery (6 directions) · E account/config · F output/exit codes · G failures/stale syntax · H v3-new (mcp, repl, capability, schema, page-token, parse, vacation, mailbox ops). ~420 case records across both versions: ABE 238 (203 pass), CD 45 pass/5 fail + 20 skill-claim probes (15 contradicted the old skill), FGH 130. An independent Opus audit re-checked 14 headline claims (10 confirmed, 2 with caveats, 2 corrected) and cross-checked them with jev-mcp (Gemini Decisions): 13/14 agreement; the one disagreement was arithmetic on a count.

## Old-skill claims corrected
| Old claim | Reality (2.2.1 and 3.0.0) |
|---|---|
| Wrong mailbox returns empty list, exit 0 | rc 1 error; v3 code `mailbox-not-found` |
| `message delete` removed in 2.x | exists on both (trash-first) |
| `account configure` wizard | does not exist (rc 2) |
| `mailbox.alias.inbox` mandatory | optional; falls back to inbox role |
| `message write -H …`, `template send`, `message export --full` | all fail; use `compose`, `message send`, `message read --raw` |
| MML compiled by himalaya | not compiled; use `mml compile` |
| MML inline image `<#part … id=…>` | parse error in mml 1.1.1; use python builder |
| `reply --all` | v3 only (`-A`); v2 has none |
| `envelope list from x subject y` | rejected; search is `envelope search` |
| delete = `flag add --flag deleted` + expunge | `deleted` rejected on v2; use `message delete` or `imap store -f '\Deleted'` |
| config header: v2 dropped `email`/`display-name` | still valid; setting them removes the `--from` requirement |
| Duplicate Sent copy risk with Gmail --save | none observed |

## Confirmed
`imap expunge` folder-wide; positional v1 args fail (rc 2); `imap create` for v2 mailboxes; attachment sha256 intact; stdout carries failure text on both versions; JSON shapes (2.2.1 kebab, 3.0.0 camel); reply threading headers set; unicode/emoji subjects; 20 MiB attachment OK, 30 MiB refused.

## Not covered (be careful)
Organizing mail on the Workspace account; MCP write/send tools (read tool only); parallel himalaya calls on one account; one delivery sample per pair/version only for some cases; Yahoo/iCloud/Outlook/JMAP/Gmail-API/Graph backends; v2 `envelope list` hangs seen in older sessions did not reproduce (p50 1.6 s, max 1.7 s; calls of 10–17 s were seen on Gmail searches and `imap store`; a 10-message read loop on the Migadu account took ~29 s).

# himalaya-skills

**Drive [himalaya](https://github.com/pimalaya/himalaya), the terminal email client, from Claude Code.**

## What is this?

A plugin marketplace with one skill, `himalaya`, for Claude Code and omp. It teaches the agent to use the `himalaya` CLI (**v3 first, v2 compatible**) to read, search, organize and compose email over IMAP/SMTP — including rich HTML mail with tables and inline images — and how to install and configure himalaya on a fresh box. Everything marked *verified* in the skill was run against real mailboxes on himalaya 2.2.1 and 3.0.0.

### Why this skill exists

- **Yahoo (and other strict-IMAP) servers will hard-block your IP** if you fire chained IMAP commands at non-INBOX folders. The block rejects subsequent LOGIN attempts and persists 25+ minutes. The skill encodes the "1 IMAP command at a time, sleep between calls" discipline as a top-of-page warning.
- **himalaya does not compile MML or open an editor** (2.2.1 and 3.0.0): rich mail is built with the bundled stdlib builder (`scripts/build_email.py`: HTML + inline `cid:` images + attachments) and sent with `message send`; the skill ships verified recipes and a table template.
- **v2 → v3 breaks silently:** the old search syntax returns 0 results with exit 0; JSON keys are camelCase; an unknown config key fails the load. The skill has a v2/v3 quick-reference and a migration page.
- **A send that "timed out" may have gone out.** Retrying double-sends; the skill says what to check first.
- **The `--account` (`-a`) flag goes AFTER the subcommand**, not before. Easy to get wrong; the skill spells it out.
- **Message IDs are scoped to the current folder** — re-list after moving between folders or you'll act on the wrong message.
- **Passwords come from a `cmd` (or system keyring), not raw text** in the config. The skill nudges toward `pass` / keyring even though `raw` is technically allowed.

## The skill

| Skill | Description |
|-------|-------------|
| **himalaya** | Read, search, organize and compose email via the himalaya CLI (IMAP/SMTP). v3 + v2 quick reference, multi-provider configuration (Gmail/Workspace/Migadu/iCloud/Outlook/Yahoo), flags/attachments/folders, rich HTML email recipes, `repl` and `mcp`, scripting and send-safety rules. |

## Installation

Add this marketplace in Claude Code:

```
/plugin → Marketplaces → Add Marketplace → milojarow/himalaya-skills
```

Then install:

```
/plugin → Discover → himalaya-skills → Install
```

Or in omp:

```
omp plugin marketplace add milojarow/himalaya-skills
omp plugin install himalaya-skills@himalaya-skills
```

## Requirements

- The **himalaya** CLI on `$PATH` (see `skills/himalaya/reference/installation.md` for Linux / macOS / Windows install paths). The skill explains how to install it if missing.
- An IMAP/SMTP account (any provider). For Gmail, iCloud, Outlook, Yahoo: an app-specific password is usually required.
- Optional: `python3` (rich-mail builder), the `mml` CLI (only if you prefer MML).

## License

MIT

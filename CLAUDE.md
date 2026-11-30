# CLAUDE.md

This file provides guidance to Claude Code when working with this repository.

## Project Overview

This is the **himalaya-skills** repository — a Claude Code marketplace that ships one skill for driving the [himalaya](https://github.com/pimalaya/himalaya) terminal email client over IMAP/SMTP.

**Repository**: https://github.com/milojarow/himalaya-skills

## Repository Structure

```
himalaya-skills/
├── .claude-plugin/          # marketplace.json + plugin.json
├── CLAUDE.md                # This file
├── README.md                # Project overview
├── LICENSE                  # MIT
├── evaluations/             # Test scenarios for the skill
└── skills/
    └── himalaya/
        ├── SKILL.md          # Entry point (lean) — includes the Yahoo throttling warning
        ├── reference/        # configuration, composing-messages, scripting, troubleshooting-send, repl, v3-migration, v2-migration, provider-quirks, verified-recipes, installation
        └── scripts/          # build_email.py, build_reply.py, template-report.html
```

## The skill

### himalaya
Drive the himalaya CLI for email. `SKILL.md` is the lean entry point with a prominent Yahoo throttling warning, a quick-reference table, and cross-links to:
- `reference/installation.md` — how to get himalaya on a fresh box (cargo, brew, pacman, prebuilt).
- `reference/configuration.md` — `config.toml` layout for Gmail, iCloud, Outlook, Yahoo, generic IMAP, OAuth2, notmuch.
- `reference/composing-messages.md` — compose/reply/forward recipes, rich HTML (python builder), MML limits, cross-account delivery.
- `reference/scripting.md` / `reference/troubleshooting-send.md` — unattended wrappers, bulk reads, never-retry-blind sends, SMTP faults.
- `reference/repl.md`, `v3-migration.md`, `v2-migration.md`, `provider-quirks.md`, `verified-recipes.md`.

## Skill Activation

Activates when reading, searching, organizing or composing email from the terminal via the himalaya CLI — listing/searching messages, managing folders/flags/attachments, writing/replying/forwarding, account setup, MML composition.

## Updating this skill

After any session that discovers a new wall, gotcha or provider quirk. State the version a claim was verified on (2.2.1 / 3.0.0) or mark it untested. Keep entries **generic** — placeholder addresses, hostnames and paths only; never real accounts, hosts or credentials. The git log of this repo is the diary.

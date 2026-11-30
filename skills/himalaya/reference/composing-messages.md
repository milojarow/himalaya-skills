# Composing email with himalaya (verified on 2.2.1 and 3.0.0)

Reading/searching/flags: see `SKILL.md`. Every recipe below was sent between three real accounts (Gmail, Google Workspace, Migadu), received, and checked by reading the raw message from the receiving side.

## What himalaya does and does not do

- `compose`, `reply`, `forward` are **non-interactive**: they never open `$EDITOR`. `message write` is just an alias of `compose` that prints a template. `template send`, `message export`, `-H "Header:value"` do not exist.
- himalaya **does not compile MML**. Raw MML given to `message send` is sent as literal text. Compile with the separate `mml` CLI (pimalaya/mml), or build the MIME yourself.
- **Sender identity:** set `email` and `display-name` on the account and From is automatic; otherwise pass `--from "Name <addr>"` or the send fails `No From header found` (nothing is sent).

## Recipes

```bash
# plain send (same on v2 and v3)
himalaya message compose -a ACC --from "KN <me@x.com>" -t you@y.com --cc c@y.com \
  -s "Subject" --body "text" --send
# body from stdin / file: pipe or --body "$(cat f.txt)"

# attachments (repeatable)
himalaya message compose -a ACC -t you@y.com -s S --body B --attach a.pdf --attach b.zip --send

# reply (threads correctly: In-Reply-To + References set), forward
himalaya message reply   42 -a ACC --body "ok" --send
himalaya message forward 42 -a ACC -t other@y.com --body "fyi" --send   # v3 re-attaches source attachments; v2 DROPS them

# reply-all
himalaya message reply 42 -A -a ACC --body "ok" --send                  # v3 only
himalaya message reply 42 -a ACC -t SENDER --cc OTHER1 --cc OTHER2 --body "ok" --send   # v2: no --all flag

# any ready-made MIME from a file/stdin
himalaya message send -a ACC < mail.eml
```

- v3: `--no-save` needs `--send`; `-f/--flag` takes one value per occurrence; v3 sets `\Answered` on the original after replying (v2 doesn't).
- **Sent copies:** Gmail/Workspace auto-save SMTP sends (one copy; `--save` or `message add` of the same Message-ID adds no duplicate). **Migadu saves nothing** — use `--save sent` or `himalaya message add -a ACC -m Sent -f seen < mail.eml`.
- Message-ID/Date: v3 builds the Message-ID from the sender's domain and Date in local time; v2 uses the machine hostname and UTC.
- Unicode/emoji subject+body survive on both (RFC 2047). 20 MiB attachment OK to Gmail (sha256 intact); 30 MiB rejected `552 5.3.4` (v2 truncates that error text).

## Rich HTML email (tables, inline images, button) that looks like a real email

**Recommended path: python builder + `message send`.** MIME produced: `multipart/mixed > multipart/alternative(text/plain, multipart/related(text/html, image/* Content-ID)) + attachments`. Verified end-to-end: received HTML byte-identical, image sha256 identical, headless-Chromium render shows table, both inline images and the button.

```bash
S=${CLAUDE_SKILL_DIR:-~/.claude/plugins/marketplaces/himalaya-skills/skills/himalaya}/scripts
cp $S/template-report.html report.html            # edit {{placeholders}}, add rows
python3 -I $S/build_email.py --from "KN <me@x.com>" --to you@y.com --subject "Q4 report" \
  --text report.txt --html report.html \
  --inline logo@mail=logo.png --inline chart@mail=chart.png --attach full-report.pdf > out.eml
himalaya message send -a ACC < out.eml
```

**Design rules so it renders like a designed email everywhere** (Gmail, Workspace, Outlook, Apple Mail):
1. Table layout, fixed 600 px wrapper, **inline CSS only** — no `<style>`, JS, web fonts, flexbox/grid, external CSS. Always include a plain-text alternative.
2. Inline images by `cid:` (`<img src="cid:logo@mail" width height alt>`), always with explicit width/height, `display:block;border:0`, real `alt` text. Match `--inline CID=path` to the cid in the HTML exactly.
3. Data tables: header row with background, zebra rows, 1 px borders, right-aligned numbers, colour + sign for deltas (don't rely on colour alone).
4. Button = table cell with `bgcolor` + link with the same background. Keep contrast ≥ 4.5:1 (white on orange #ff9900 is ~2.1:1 and fails; white on #113c78 is ~9:1).
5. Charts as PNG: label axes and values inside the image (unlabeled charts are decoration, not information).
6. Never hot-link remote images for essentials (blocked by default in many clients) — inline them.

**Verify before trusting it:** (a) `himalaya message read ID --raw -a RECEIVER` (v3: JSON `data` is base64) and check the nesting, `Content-ID`s and that the cid refs match; (b) compare `sha256` of the downloaded images (`attachment download`) with the sources; (c) render: replace `cid:` with the extracted files and screenshot (agent-browser/playwright) — a headless render is not a real mail client, so also eyeball it once in Gmail web.

## HTML reply with a real quoted original (verified on 3.0.0)

`message reply` is text/plain only: Gmail/Outlook show no blockquote styling, tables don't align. Keep himalaya's own preview (threading headers stay correct, never hand-build them) and rebuild the body: `multipart/mixed > alternative(text/plain, text/html with nested <blockquote> per quote depth) + attachments`.

```bash
S=${CLAUDE_SKILL_DIR:-~/.claude/plugins/marketplaces/himalaya-skills/skills/himalaya}/scripts
echo "short plain note" > body.txt
himalaya message reply 42 -a ACC --from "Bob <bob@example.com>" --body-file body.txt > preview.txt   # dry run, nothing sent
python3 -I $S/build_reply.py --preview preview.txt --body-html mine.html --attach report.pdf \
  --expect-to alice@example.com --out reply.eml    # or --body-text mine.txt; runs the asserts
himalaya message send -a ACC reply.eml
```

- Without `email` in the account config the preview has no `From`: pass `--from` to `reply` (or to the script).
- The script keeps From/To/Cc/Subject/Message-ID/In-Reply-To/References from the preview, sets a fresh `Date`, and asserts: To/Cc equal `--expect-to`/`--expect-cc`, no Bcc, In-Reply-To in References, structure, attachment sha256 equals the file, balanced `<blockquote>`, no `&gt;` quote markers or double-escaped entities in the visible text, quoted words unchanged.
- Checked after delivery (reply read back with `message read ID --raw --json`, v3 JSON `data` is base64): tree matched, headers matched the seed's Message-ID, attachment sha256 identical, 3-level quote rendered as 3 nested blockquotes with a numbered list as `<ol>`, headless-Chrome light-scheme render looked right.
- Limits: top-posting preview only; hard-wrapped quote lines are unwrapped heuristically (list markers `1.` `-` `*` start items, lines ending `wrote:` stay alone); **untested:** `-P bottom`, `-Q` headline, `-A` reply-all, a multipart preview (reply `--attach`: pass attachments to the script instead), Outlook/Apple Mail rendering, Gmail web thread grouping (headers only).

## MML (for simple cases)

```bash
cat > m.mml <<'EOF'
From: you@x.com
To: them@y.com
Subject: MML

<#multipart type=alternative>
plain text version
<#part type=text/html>
<html><body><h1>HTML version</h1></body></html>
<#/multipart>
EOF
mml compile < m.mml > m.eml
head -1 m.eml | grep -q '^MIME-Version\|^From' || { echo "mml failed:"; cat m.eml; exit 1; }   # mml exits 0 even on parse errors!
himalaya message send -a ACC < m.eml
```

- Attachment: `<#part filename=/abs/path.pdf><#/part>` works; `name=` does **not** change the filename the receiver sees (rename the file instead).
- **Inline images via MML do not work**: mml 1.1.1 rejects `id=`, `content-id=`, `cid=` on `<#part>` (parse error), and a part without an id has no Content-ID so `cid:` refs break. Injecting `Content-ID:` lines into the compiled .eml works but leaves empty text/plain filler parts — use the builder instead.
- Multipart types: `alternative` (plain+HTML), `mixed` (body+attachments), `related` (HTML+embedded images).

## Cross-account delivery (your own mailboxes)

All six directions between Gmail, Google Workspace and Migadu delivered in 8–40 s (v2 and v3). To verify: search the receiving account by a unique tag in the subject, then `message read --raw`. **Check the recipient's Spam** if it doesn't show: 3 of 6 hand-built Migadu→Workspace mails landed in Workspace Spam despite SPF/DKIM/DMARC pass.

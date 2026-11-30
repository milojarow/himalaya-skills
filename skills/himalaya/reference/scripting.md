# Scripting himalaya — exit codes, stdout, unattended runs

Everything below matters the moment a himalaya call stops being interactive and
starts running under a wrapper, a timer or a cron job. Interactively a broken
command is obvious — a human sees the error. Unattended, the same failure is
silent unless the script is built to make noise.

## 1. himalaya writes to stdout even when the command FAILS

On failure the error goes to stderr — but **stdout is not empty**. It carries
the help block (`Usage:`, `Suggestions: - Run with --log-level to enable more
verbose logs`, …). Any wrapper that slices `stdout` without looking at the exit
code will happily treat that help text as message content.

The broken shape — no `returncode` check:

```python
out = run(["himalaya", "message", "read", "-a", acct, str(mid)]).stdout
i = out.find("\n\n")
body = out[i+2:] if i != -1 else out          # ⚠️ may be the error help block
```

This does not crash and does not log. It forwards garbage that looks like an
email. A wrapper doing auto-forwarding will relay the CLI's own usage text to
the recipient.

The fix — read `returncode` **before** touching `stdout`, and return `None` so
the caller decides (retrying beats sending the error):

```python
r = run([...], capture_output=True, text=True)
if r.returncode != 0:
    log(f"read {mid} FAIL: {r.stderr.strip()[:160]}")
    return None
```

**Test helpers against a failing input, not by reading them.** Call the wrapper
with an id that does not exist. Code review does not surface this class of bug;
one deliberate failed call does, immediately.

## 2. A wrapper that swallows errors and exits 0 makes the outage invisible

The failure mode: a script under a systemd timer catches himalaya's errors,
writes them to its own `.log`, and returns without propagating anything. `main()`
never yields a non-zero code, so the process always exits 0.

What the operator sees after an upgrade breaks every call to the binary:

- systemd: `Finished …` on every cycle, green.
- `systemctl --failed`: clean.
- Any down-unit monitor: nothing to report.
- The only trace: hundreds of `FAIL` lines in a log nobody reads.

An outage can run for many hours this way. With a correct exit code the alert
fires on the second cycle.

Propagate — one broken rule should not abort the others, but it **must** show up
in the exit status:

```python
def main():
    ok = True
    for rule in rules:
        try:
            if not run_rule(rule):     # run_rule returns False on failure
                ok = False
        except Exception as ex:
            log(f"EXCEPTION: {ex!r}")
            ok = False
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
```

**The general rule:** if a himalaya script runs under systemd/cron and its only
health signal is its own log file, it has no health signal. Detailed logging is
good; the *exit code* is what the monitor reads. Every `except` that does not
end up influencing the exit status is a blind spot with an expiry date — the day
the CLI changes, it fails silently.

## 3. Parsing traps introduced by 2.x

### `message read --raw` returns the WHOLE RFC 5322 message

1.x had `message read --header <H>`, which printed *only* that header — so
"take the first line containing `@`" was a working way to grab a sender. 2.x
dropped `--header`; the replacement is `--raw`, which hands back the complete
message: envelope headers, `Received:` chain, body, MIME parts.

Over the full message, **the first line containing `@` is a `Received:` header**,
not the sender. The extraction still "works", it just returns a relay hostname.

Parse properly: match the header **by name** at the start of a line, honour
continuation lines (leading whitespace), and **stop at the first blank line** —
everything after it is body, and a quoted email address in the body will
otherwise be mistaken for a header value.

### `message-id` is spelled differently in the two places you can get it

- From `envelope list --json`: **bare**, no angle brackets — `abc@example.com`.
- From the raw header (`message read --raw`): **with** them —
  `<abc@example.com>`.

Any code that cross-references the two must normalise (strip `<>` on both sides)
before comparing, or every lookup misses.

### A renamed positional flag fails *silently* inside `try/except`

`flag add`, `message move` and `message copy` turned positional arguments into
named ones on 2.x (see [v2-migration.md](v2-migration.md) §3). The v1 invocation
now dies with:

```
error: the following required arguments were not provided
```

That is an ordinary non-zero exit — which a wrapper with a bare `except` around
the call swallows completely. The mail is never moved, never flagged, and
nothing anywhere says so. This is exactly the class of bug §1 and §2 exist to
catch: check `returncode`, and let failures reach the exit status.

## 4. Checklist for any unattended himalaya wrapper

- Check `returncode` before parsing `stdout` on **every** invocation.
- Return a sentinel (`None`) on failure instead of a best-effort string.
- Aggregate per-item failures into a single non-zero exit at the end.
- Log stderr (truncated) so the *why* survives, but never rely on the log as the
  alerting mechanism.
- Pin/verify the CLI version the wrapper was written against — a major upgrade
  changes flags, subcommands and JSON shape (see
  [v2-migration.md](v2-migration.md)).
- Treat an **empty result as suspect, not as truth**: a mailbox name that does
  not exist returns zero envelopes with exit 0. Validate mailbox ids against
  `himalaya mailbox list` at startup.
- Exercise the wrapper's failure path in tests: bad id, bad mailbox name, bad
  account.

## 5. Reading mail in bulk (JSON and text)

Status: **v3 verified** unless marked.

- **`--json` position.** v3 accepts it before or after the query. **v2 breaks when it follows the query:** `envelope search "from bob" --json` fails `cannot parse search emails query` because the flag is swallowed by the search parser. Rule that works on both: all flags first, query last.
- **Cc is not in `envelope list/search --json`** (keys: `id, messageId, inReplyTo, flags, subject, from, to, date, size, hasAttachment`). For exact Cc recipients (reply-all, allowlists, anything that must not be guessed) read the message: `message read ID --json` has `headers.to/cc/bcc/replyTo`, or `--raw` and read the `Cc:` header. Never infer recipients from context.
- **`hasAttachment` is `null` in list/search output** (unknown without fetching the structure); `message read --json` returns a real boolean. Don't filter on the list value; `attachment list ID` is the explicit check. A Drive/Sheets link in a body is not an attachment and cannot be fetched without auth (HTTP 401); ask for the content.
- **Text output is short on v3**: `message read ID` prints only Date/From/To/Subject, then the part list and body, no `Received`/DKIM wall (v2 printed ~80 header lines; strip with `awk 'f{print} /^$/{f=1}'`). It shows the first body part (often `text/html`), so for a summary prefer `--json` and your own parsing.
- **Transient `Resource temporarily unavailable (os error 35)`** on search/list (observed on 2.2.x): retry 3–4 times with a short sleep before deciding the search is broken. Treat an empty result as suspect: confirm with a plain `envelope list --json`.
- **Parallel reads:** put the per-message command in a **script file** and call it with `xargs -P 5` — an `awk`/quote program inside `sh -c '...'` is mangled by the second shell and every output file ends up 0 bytes. Verified on v3 against Gmail: 5 messages (≈146 KB) in 7 s with `-P 5`. Check **file sizes** right away; a zero-byte dump looks like an empty mailbox. Rate-limited providers: don't, use `himalaya repl` ([repl.md](repl.md)) or go sequential with pauses.
  ```bash
  cat > fetch_one.sh <<'EOF'
  #!/bin/sh
  himalaya message read "$1" -a ACC -m INBOX > "out/$1.txt" 2>&1
  EOF
  chmod +x fetch_one.sh; mkdir -p out
  printf '%s\n' 101 102 103 | xargs -P 5 -I{} ./fetch_one.sh {}
  ls -la out/ | awk '{print $5, $9}'
  ```
- **Order for "summarise mail from X about Y":** `account list` → `mailbox list -a ACC` (Gmail folders are `[Gmail]/…`, not `Archive`/`Sent`) → `envelope search … --json` + `jq` for an id/date/subject table → read only the hits → `attachment list`/`download` only if the body is not enough. Search the Sent folder before drafting a reply: it shows whether the user already answered and how they write.

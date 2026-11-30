# `himalaya repl` — one connection, many commands (3.0+, verified on 3.0.0)

`himalaya repl -a ACCOUNT` reads one command per line (no `himalaya` prefix) and runs each over clients connected **once** for the whole session. Ends on `quit`, `exit` or EOF. Use it for anything that would otherwise be a loop of `himalaya …` calls: it removes the per-command IMAP login (the thing that gets Yahoo-style providers angry).

**Measured (Migadu, 5 read commands):** separate processes 8.9 s → one repl session 3.6 s. Gmail/Migadu sessions survived 150 s idle with no reconnect error.

## Rules
- Account/backend/config are the **session's**: `repl -a X [-c F] [-b B]`. A line that sets `-a`, `-c`, `-b`, `--log-level` is **refused** (`Cannot set -a inside a session`); the session continues.
- A line that reads stdin is refused (`message send < f` / `message add` from stdin). **Pass a file path instead:** `message send /path/mail.eml` (works; this is the way to send built .eml files).
- `--json` on a line switches **that line only** to JSON; without it the line prints text. Piped, every line gets exactly one answer. JSON answers are **one value per line**, so for scripting always append `--json` and read one line per command. Text answers are multi-line (no framing).
- Errors don't end the session; a JSON error is an object on one line: `{"code":"message-not-found","error":"…"}`. Process exit is 0 even if lines failed — **check each answer's `code`/`errors`**.
- Unified commands only run against the session's account; other accounts need another session.

## Shell: batch from a file/printf
```bash
printf '%s\n' 'envelope list -s 5 --json' 'mailbox list --json' 'quit' | himalaya repl -a ACC
```

## Keep one session across steps (python, verified)
```python
import subprocess, json
p = subprocess.Popen(['himalaya','repl','-a','ACC'], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
def q(line):                       # one command -> one JSON line
    p.stdin.write(line + ' --json\n'); p.stdin.flush()
    return json.loads(p.stdout.readline())
env = q('envelope search subject:"invoice" -s 5')['envelopes']
q('flag add --flag flagged ' + env[0]['id'])
q('message delete ' + env[0]['id'])        # trash-first
q('quit')
```
Verified in one session (3.6 s send, ~0.5–1.6 s per other command): `message send /path/mail.eml` → `{"sent":true,…}`; `envelope search`; `flag add`; `message read ID --seen`; `message delete` → `{"action":"moved-to-trash",…}`.

## When NOT to use it
One-off commands (no benefit), multiple accounts in one go, anything needing stdin redirection, or when you want an exit code per command (repl always exits 0).

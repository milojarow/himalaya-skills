# Sending: verify, don't retry blind (and network faults)

Lessons from real sends. **Status per item:** "v3 verified" = run on 3.0.0 in the test campaign; "observed on 2.2.x" = seen in real use on 2.2.x, not re-tested on 3.0.0 (the mechanism is not version-specific, treat as likely).

## 1. A "timed out" / "failed" report is not proof the mail did not go out (observed on 2.2.x)

A send is two steps: SMTP delivery, then (optionally) an IMAP APPEND of the Sent copy. The APPEND can be slow. A wrapper, wait-tool or bash timeout can then report **failure while the message was already delivered**, and the process finishes on its own afterwards. Retrying on that report **double-sends to a real recipient, with no way to un-send**.

Before ANY retry, in this order:
1. Is the process gone? `ps aux | grep -i himalaya | grep -v grep` — empty means it finished; your wait window expired, the command did not hang.
2. Look for the copy: `himalaya envelope list -a ACC -m Sent -s 5` (Gmail: the Sent folder is `[Gmail]/Sent Mail`; Migadu keeps no copy unless you passed `--save`).
3. Read the copy back: `himalaya message read ID -a ACC -m Sent --json` and check `headers.to`, `headers.cc`, `subject`.
4. If delivery is the question, check the **recipient's** mailbox (and its Spam) — that is the only ground truth.

Conclude "failed" only when the message is absent from Sent **and** the process itself errored (non-zero exit with an error text), not merely when your observer gave up. Only trust success for the attempt that printed the success line / exit 0. v3 exit codes: 1 = no answer (network/TLS/local), 3 = server refusal or partial result; an exit 1 mid-send is still "unknown", not "not sent".

Cheap guard for scripts: write a `.sent_<id>` marker after a confirmed send and refuse a second send while it exists.

## 2. `message send` sends exactly the bytes you give it (v3 verified, same on 2.x)

Nothing is built or attached. A raw file with no attachment parts sends **no attachment**, even if the body says "see attached" (a real incident: a mail claimed an attachment that was never there). For attachments use `message compose --attach` / `reply --attach`, or build the MIME (`scripts/build_email.py`) and send the .eml.

- The raw file needs its own `From:`, `To:`, `Subject:`; the envelope sender comes from `From:`, recipients from `To:`/`Cc:`/`Bcc:`. No `From:` → `No From header found`, nothing sent. `compose`/`reply` also fail this way when the account has no `email` set and no `--from` is given.
- **Verify attachments landed**, not just the exit code: `himalaya attachment list ID -a ACC -m Sent` (names and sizes) — or on the receiving side.
- **Preview before sending:** `compose` and `reply` without `--send` print the full MIME and send nothing: check recipients, subject, `In-Reply-To`/`References` and that a `From:` line exists.- Don't pipe the send through `tail`/`head` and trust `$?`: that is the pipe's exit code. Read himalaya's own output or use `set -o pipefail`.

## 3. Deleting a message you sent by mistake

`message delete ID -m Sent` is trash-first; `flag add --flag deleted` is rejected on 2.x. A stray copy in Sent is harmless. Note which id is the real one before deleting. See provider-quirks.md for Gmail's trash name.

## 4. Connection errors on SMTP (observed on 2.2.x)

`No route to host (os error 65)` or a hang on SMTP connect does not automatically mean "network down". The tell for flakiness: **the identical command, rerun unchanged, sometimes succeeds instantly.** Then it is not credentials or config.

1. **Is IMAP fine?** `himalaya envelope list -a ACC -s 1 --json` instant → network OK, problem is outbound SMTP only.
2. **Probe SMTP alone:** v3 `himalaya smtp raw -a ACC -- NOOP` (v3 verified; `--json` gives `{"code":250,...}`; the `--` is required on v3, v2 used `smtp raw NOOP`).
3. **Probe both ports directly**, bypassing himalaya:
   ```python
   import socket
   for host, port in [("smtp.example.com", 465), ("smtp.example.com", 587)]:
       s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(6)
       try: s.connect((host, port)); print(host, port, "OK")
       except Exception as e: print(host, port, "FAIL", e)
       finally: s.close()
   ```
   Sandboxed/corporate networks often block 465 (implicit TLS) and leave 587 (STARTTLS) open. If 465 fails and 587 works, switch the account to **both** lines: `smtp.server = "smtp://HOST:587"` **and** `smtp.starttls = true` (the `smtp://` scheme alone does not turn STARTTLS on).
4. **Same port flips between success and failure** → suspect broken IPv6 egress with IPv6-first resolution (dual-stack SMTP hosts return A and AAAA; the client picks one per call). Confirm: connect an `AF_INET6` socket to the host's AAAA address — `No route to host` there proves it. Fix without sudo: a bounded retry loop (3–8 attempts, `sleep 1`) around the send — **only for connection errors**, never for an unclear timeout (see §1). Fix with sudo: pin the hostname to its IPv4 address in `/etc/hosts`; never put a bare IP in `smtp.server` (TLS hostname validation fails).

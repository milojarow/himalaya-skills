#!/usr/bin/env python3
"""Build a MIME email (text + HTML + inline images + attachments) for `himalaya message send`.

himalaya does not compile MML and mml 1.1.1 cannot emit Content-ID, so inline
images need this. Verified: byte-identical HTML and image sha256 after delivery
through Gmail, Google Workspace and Migadu, on himalaya 2.2.1 and 3.0.0.

  build_email.py --from "N <a@x>" --to b@y --subject S --text t.txt --html h.html \
      --inline logo@x=logo.png --inline chart@x=chart.png --attach report.pdf > out.eml
  himalaya message send -a ACCOUNT < out.eml

HTML references inline images as <img src="cid:logo@x">. Use inline styles and
table layout only (email clients strip <style>/JS). Put a text alternative in --text.
"""
import argparse, mimetypes, sys
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

p = argparse.ArgumentParser()
p.add_argument("--from", dest="frm", required=True)
p.add_argument("--to", action="append", required=True)
p.add_argument("--cc", action="append", default=[])
p.add_argument("--subject", required=True)
p.add_argument("--text", required=True, help="plain-text file")
p.add_argument("--html", help="HTML file; omit for text-only")
p.add_argument("--inline", action="append", default=[], metavar="CID=PATH")
p.add_argument("--attach", action="append", default=[], metavar="PATH")
p.add_argument("--in-reply-to")
a = p.parse_args()

m = EmailMessage()
m["From"], m["To"], m["Subject"] = a.frm, ", ".join(a.to), a.subject
if a.cc: m["Cc"] = ", ".join(a.cc)
m["Date"] = formatdate(localtime=False)
m["Message-ID"] = make_msgid(domain=parseaddr(a.frm)[1].split("@")[-1] or "localhost")
if a.in_reply_to:
    m["In-Reply-To"] = m["References"] = a.in_reply_to
m.set_content(open(a.text, encoding="utf-8").read())

def ctype(path):
    t = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return t.split("/", 1)

if a.html:
    m.add_alternative(open(a.html, encoding="utf-8").read(), subtype="html")
    html_part = m.get_payload()[1]  # type: ignore[index]
    for spec in a.inline:
        cid, path = spec.split("=", 1)
        mt, st = ctype(path)
        html_part.add_related(open(path, "rb").read(), mt, st, cid=f"<{cid}>",  # type: ignore[union-attr]
                              disposition="inline", filename=path.rsplit("/", 1)[-1])
elif a.inline:
    sys.exit("--inline needs --html")
for path in a.attach:
    mt, st = ctype(path)
    m.add_attachment(open(path, "rb").read(), maintype=mt, subtype=st, filename=path.rsplit("/", 1)[-1])
sys.stdout.buffer.write(bytes(m))

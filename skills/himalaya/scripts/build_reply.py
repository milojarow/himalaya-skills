#!/usr/bin/env python3
"""Turn `himalaya message reply ID --body-file f` (dry run) into an HTML reply with a real quoted original.

himalaya's reply preview is text/plain only: Gmail/Outlook show no blockquote styling. This keeps the
preview's headers (From/To/Cc/Subject/Message-ID/In-Reply-To/References stay himalaya-correct), replaces the
body by multipart/alternative[text/plain, text/html with nested <blockquote> per quote depth], adds
attachments (then multipart/mixed) and a fresh Date. Verified on himalaya 3.0.0 (see reference/composing-messages.md).

  himalaya message reply 42 -a ACC --from "N <a@x>" --body-file body.txt > preview.txt   # dry run, nothing sent
  build_reply.py --preview preview.txt --body-html mine.html --attach report.pdf \
      --expect-to alice@example.com --out reply.eml
  himalaya message send -a ACC reply.eml

Limits (shortcut): top-posting preview only (quote below your text; `-P bottom`/`-Q` headline untested);
list items = lines starting "1." / "1)" / "-" / "*" (indented lines continue the item); other quoted lines
of one paragraph are unwrapped with a space; a quoted line that itself starts with ">" reads as a deeper level.
"""
import argparse, hashlib, html, mimetypes, re, sys
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formatdate, getaddresses, make_msgid
from html.parser import HTMLParser

QUOTE = re.compile(r"^((?:>[ ]?)+)(.*)$")
ITEM = re.compile(r"^(?:(\d+)[.)]|[-*\u2022])\s+(.*)$")
BQ = '<blockquote style="margin:0 0 0 .8ex;padding-left:1ex;border-left:2px solid #ccc;color:#555">'


class Text(HTMLParser):
    """Visible text of an HTML fragment; cells joined by ' | ', block ends by newline."""
    def __init__(self):
        super().__init__(convert_charrefs=True); self.out = []
    def handle_data(self, data):
        if data.strip() or "\n" not in data: self.out.append(data)  # drop source-indentation whitespace
    def handle_starttag(self, tag, attrs):  # noqa: ARG002 (signature fixed by HTMLParser)
        if tag == "br": self.out.append("\n")
    def handle_endtag(self, tag):
        self.out.append(" | " if tag in ("td", "th") else "\n" if tag in ("tr", "p", "div", "li", "h1", "h2", "h3", "blockquote") else "")
    def text(self):
        t = re.sub(r"[ \t]*\|[ \t]*(?=\n)", "", "".join(self.out))
        return re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"


def plain_to_html(t):
    return "\n".join("<p>%s</p>" % html.escape(p).replace("\n", "<br>\n") for p in re.split(r"\n\s*\n", t.strip()))


def quote_to_html(lines):
    """lines: preview body lines from the first quoted one on -> nested blockquotes."""
    rows = []  # (depth, text)
    for l in lines:
        m = QUOTE.match(l)
        rows.append((m.group(1).count(">"), m.group(2).rstrip()) if m else (0, l.rstrip()))
    out, depth, i = [], 0, 0
    while i < len(rows):
        d, t = rows[i]
        while depth < d: out.append(BQ); depth += 1
        while depth > d: out.append("</blockquote>"); depth -= 1
        if not t.strip(): i += 1; continue
        if ITEM.match(t):  # list: consecutive items at this depth
            m = ITEM.match(t); assert m; tag = "ol" if m.group(1) else "ul"
            start = ' start="%s"' % m.group(1) if m.group(1) and m.group(1) != "1" else ""
            items = []
            while i < len(rows) and rows[i][0] == d and rows[i][1].strip():
                m = ITEM.match(rows[i][1])
                if m: items.append(m.group(2))
                elif rows[i][1][:1].isspace(): items[-1] += " " + rows[i][1].strip()
                else: break
                i += 1
            out.append("<%s%s>%s</%s>" % (tag, start, "".join("<li>%s</li>" % html.escape(x) for x in items), tag))
            continue
        para = [t.strip()]; i += 1
        while (i < len(rows) and rows[i][0] == d and rows[i][1].strip() and not ITEM.match(rows[i][1])
               and not para[-1].endswith("wrote:")):
            para.append(rows[i][1].strip()); i += 1
        out.append("<p>%s</p>" % html.escape(" ".join(para)))
    out.append("</blockquote>" * depth)
    return "\n".join(out)


def sha(b): return hashlib.sha256(b).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--preview", required=True, help="output of 'himalaya message reply ID --body-file f' (no --send)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--body-html", help="your reply as an HTML fragment (plain part derived)")
    g.add_argument("--body-text", help="your reply as plain text (html part derived)")
    p.add_argument("--attach", action="append", default=[], metavar="PATH")
    p.add_argument("--expect-to", action="append", required=True, metavar="ADDR", help="intended To list; asserted")
    p.add_argument("--expect-cc", action="append", default=[], metavar="ADDR")
    p.add_argument("--from", dest="frm", help="only if the preview has no From header")
    p.add_argument("--out", required=True)
    a = p.parse_args()

    pv = BytesParser(policy=policy.default).parse(open(a.preview, "rb"))
    if pv.get_content_type() != "text/plain": sys.exit("preview must be a single text/plain message")
    lines = pv.get_content().replace("\r\n", "\n").replace("\r", "\n").split("\n")
    first = next((i for i, l in enumerate(lines) if QUOTE.match(l)), len(lines))
    quote = lines[first:]
    while quote and not quote[-1].strip(): quote.pop()

    if a.body_html:
        body_html = open(a.body_html, encoding="utf-8").read()
        t = Text(); t.feed(body_html); body_text = t.text()
    else:
        body_text = open(a.body_text, encoding="utf-8").read(); body_html = plain_to_html(body_text)
    plain = body_text.rstrip() + ("\n\n" + "\n".join(quote) if quote else "") + "\n"
    page = '<div style="font-family:Arial,sans-serif;font-size:14px;color:#222">\n%s\n%s\n</div>' % (
        body_html, quote_to_html(quote) if quote else "")

    m = EmailMessage()
    for h in ("From", "To", "Cc", "Subject", "Message-ID", "In-Reply-To", "References"):
        if pv[h]: m[h] = str(pv[h])
    if not m["From"]:
        if not a.frm: sys.exit("preview has no From: pass --from (himalaya 3 needs 'email' in the account config or --from)")
        m["From"] = a.frm
    if not m["Message-ID"]: m["Message-ID"] = make_msgid(domain=getaddresses([m["From"]])[0][1].split("@")[-1])
    m["Date"] = formatdate(localtime=True)  # preview Date is the dry-run time; send time is what counts
    m["MIME-Version"] = "1.0"
    m.set_content(plain)
    m.add_alternative(page, subtype="html")
    files = {}
    for path in a.attach:
        data = open(path, "rb").read(); files[path.rsplit("/", 1)[-1]] = sha(data)
        mt, st = (mimetypes.guess_type(path)[0] or "application/octet-stream").split("/", 1)
        m.add_attachment(data, maintype=mt, subtype=st, filename=path.rsplit("/", 1)[-1])
    raw = bytes(m); open(a.out, "wb").write(raw)

    # ---- asserts on what was actually written
    r = BytesParser(policy=policy.default).parsebytes(raw)
    addrs = lambda h: sorted(x[1].lower() for x in getaddresses([str(r[h])])) if r[h] else []
    assert addrs("To") == sorted(x.lower() for x in a.expect_to), ("To", addrs("To"))
    assert addrs("Cc") == sorted(x.lower() for x in a.expect_cc), ("Cc", addrs("Cc"))
    assert r["Bcc"] is None, "Bcc present"
    assert r["In-Reply-To"] and r["References"] and str(r["In-Reply-To"]) in str(r["References"]), "threading headers"
    assert r["Message-ID"] and r["Date"] and r["From"], "From/Message-ID/Date"
    assert r.get_content_type() == ("multipart/mixed" if files else "multipart/alternative"), r.get_content_type()
    alt = r if not files else r.get_payload()[0]  # type: ignore[index]
    assert [x.get_content_type() for x in alt.get_payload()] == ["text/plain", "text/html"], "alternative parts"  # type: ignore[union-attr]
    got = {x.get_filename(): sha(x.get_payload(decode=True)) for x in r.iter_attachments() if x.get_filename()}
    assert got == files, ("attachment sha256", got, files)
    h = alt.get_payload()[1].get_content()  # type: ignore[index,union-attr]
    assert h.count("<blockquote") == h.count("</blockquote>") and ("<blockquote" in h) == bool(quote), "blockquote balance"
    assert "&amp;gt;" not in h and "&amp;amp;" not in h, "double-escaped HTML"
    t = Text(); t.feed(h); vis = t.text()
    assert not re.search(r"(?m)^\s*>", vis) and "&gt;" not in vis and "&amp;" not in vis, "stray quote marker in visible text"
    qm = [(QUOTE.match(l), l) for l in quote]
    src = [w for m_, l in qm for w in (m_.group(2) if m_ else l).split() if not re.fullmatch(r"\d+[.)]|[-*\u2022]", w)]
    assert not src or vis.split()[-len(src):] == src, "quoted words changed"
    depth = max([m_.group(1).count(">") for m_, _ in qm if m_] or [0])
    print("OK %s | To %s Cc %s | quote depth %d, %d blockquote(s) | attachments %s | structure %s" % (
        a.out, addrs("To"), addrs("Cc"), depth, h.count("<blockquote"), files or "none", r.get_content_type()))


main()

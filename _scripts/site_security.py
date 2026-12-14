"""Build the policy from the exact inline markup that the browser will receive."""

import base64
import re
from hashlib import sha256
from html import escape
from html.parser import HTMLParser

SECURITY_START = "<!-- site-security:start -->"
SECURITY_END = "<!-- site-security:end -->"
REFERRER_POLICY = "strict-origin-when-cross-origin"
SCRIPT_TYPES = {"", "module", "text/javascript", "application/javascript", "importmap"}


def source_hash(text):
    digest = base64.b64encode(sha256(text.encode("utf-8")).digest()).decode("ascii")
    return f"'sha256-{digest}'"


class InlineContent(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.hashes = {"script": set(), "style": set(), "attribute": set()}
        self.tag = None
        self.text = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "style" in attributes:
            self.hashes["attribute"].add(source_hash(attributes["style"]))
        if tag == "style" or (tag == "script" and "src" not in attributes
                              and attributes.get("type", "").lower() in SCRIPT_TYPES):
            self.tag = tag
            self.text = []

    def handle_data(self, data):
        if self.tag:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == self.tag:
            self.hashes[tag].add(source_hash("".join(self.text)))
            self.tag = None


def content_security_policy(html):
    hashes = InlineContent(html).hashes
    attributes = ["'unsafe-hashes'", *sorted(hashes["attribute"])] if hashes["attribute"] else ["'none'"]
    directives = (
        "default-src 'self'",
        "base-uri 'none'",
        "object-src 'none'",
        "form-action 'none'",
        "frame-src 'none'",
        "worker-src 'none'",
        "connect-src 'self'",
        "img-src 'self' data:",
        "font-src 'self'",
        " ".join(("script-src", "'self'", *sorted(hashes["script"]))),
        "script-src-attr 'none'",
        " ".join(("style-src", "'self'", *sorted(hashes["style"]))),
        " ".join(("style-src-attr", *attributes)),
    )
    return "; ".join(directives)


def add_security_metadata(html, preview):
    tags = [SECURITY_START]
    if not preview:
        policy = escape(content_security_policy(html), quote=True)
        tags.append(f'<meta http-equiv="Content-Security-Policy" content="{policy}">')
    tags.extend((f'<meta name="referrer" content="{REFERRER_POLICY}">', SECURITY_END))
    return re.sub(r'(<meta charset="utf-8">\n)', lambda m: m[1] + "\n".join(tags) + "\n", html, count=1)

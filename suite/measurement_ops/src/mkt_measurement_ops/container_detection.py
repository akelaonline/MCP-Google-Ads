"""Collect installation signals without running supplied HTML or assuming a CMS."""

import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

PUBLIC = re.compile(r"\bGTM-[A-Z0-9]+\b", re.I)


class _Signals(HTMLParser):
    def __init__(self):
        super().__init__()
        self.external = []
        self.inline = []
        self.fallback = []
        self.in_script = False
        self.in_template = 0

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.in_template += 1
        if self.in_template or tag not in ("script", "iframe"):
            return
        fields = dict(attrs)
        if tag == "script":
            self.in_script = False
            mime = (fields.get("type") or "").lower().split(";")[0].strip()
            if mime not in ("", "text/javascript", "application/javascript", "module"):
                return
        src = fields.get("src")
        self.in_script = tag == "script" and not src
        if not src:
            return
        try:
            url = urlsplit(src)
            if url.hostname not in ("www.googletagmanager.com", "googletagmanager.com"):
                return
        except ValueError:
            return
        for value in parse_qs(url.query).get("id", []):
            if not PUBLIC.fullmatch(value):
                continue
            if tag == "script" and url.path == "/gtm.js":
                self.external.append(value.upper())
            if tag == "iframe" and url.path == "/ns.html":
                self.fallback.append(value.upper())

    def handle_endtag(self, tag):
        if tag == "template":
            self.in_template = max(0, self.in_template - 1)
        if tag == "script":
            self.in_script = False

    def handle_data(self, data):
        if self.in_script and not self.in_template and "googletagmanager.com/gtm.js" in data:
            self.inline.extend(v.upper() for v in PUBLIC.findall(data))


def inspect_container(html: str) -> dict:
    signals = _Signals()
    signals.feed(html)
    signals.close()
    # A rendered bootstrap injects an external script with the same ID.
    scripts = set(signals.external + signals.inline)
    ids = sorted(scripts.union(signals.fallback))
    if len(ids) > 1:
        status = "multiple_containers"
    elif any(len(group) > 1 for group in (signals.external, signals.inline, signals.fallback)):
        status = "possible_duplicate"
    elif signals.external:
        status = "script_observed"
    elif signals.inline:
        status = "inline_only"
    elif signals.fallback:
        status = "fallback_only"
    else:
        status = "not_observed"
    return {
        "status": status,
        "ids": ids,
        "external_scripts": len(signals.external),
        "inline_loaders": len(signals.inline),
        "fallback_frames": len(signals.fallback),
        "delivery_verified": False,
    }

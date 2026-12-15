#!/usr/bin/env python3
"""Published versions of the b4 Companion browser extension in the Firefox and Chrome stores.

Appends a line to dpi-feeds/stores.jsonl only when a store shows a version not seen before:
{store, version, seen, url, baseline}. baseline=true marks the first line for a store (not news).
The digest reports lines with seen inside its window; the changelog is extensions/browser/CHANGELOG.md in b4.
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

OUT = sys.argv[1] if len(sys.argv) > 1 else "dpi-feeds/stores.jsonl"
UA = "claude-feeds (+https://github.com/DanielLavrushin/claude-feeds)"
CHROME_ID = "kjbongobknnnepbmahpllnaikijlmplb"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def firefox():
    d = json.loads(get("https://addons.mozilla.org/api/v5/addons/addon/b4companion/"))
    return d["current_version"]["version"], "https://addons.mozilla.org/firefox/addon/b4companion/"


def chrome():
    # the update protocol Chrome itself uses - stable, unlike the store page markup
    x = get("https://clients2.google.com/service/update2/crx?response=updatecheck&acceptformat=crx2,crx3"
            f"&prodversion=131.0&x=id%3D{CHROME_ID}%26uc")
    m = re.search(r'<updatecheck[^>]*\bversion="([0-9.]+)"', x)
    if not m:
        raise ValueError("no version in update response")
    return m.group(1), f"https://chromewebstore.google.com/detail/b4-companion/{CHROME_ID}"


last = {}
try:
    with open(OUT) as f:
        for line in f:
            if line.strip():
                e = json.loads(line)
                last[e["store"]] = e["version"]
except FileNotFoundError:
    pass

now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
failed = False
with open(OUT, "a") as f:
    for store, fn in (("firefox", firefox), ("chrome", chrome)):
        try:
            version, url = fn()
        except Exception as e:  # noqa: BLE001 - report and go on with the other store
            print(f"store failed: {store} ({e})", file=sys.stderr)
            failed = True
            continue
        print(store, version)
        if last.get(store) != version:
            f.write(json.dumps({"store": store, "version": version, "seen": now, "url": url,
                                "baseline": store not in last}) + "\n")
sys.exit(1 if failed else 0)

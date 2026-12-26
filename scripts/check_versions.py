"""Checks that every tool card on the home page shows the same version as the tool's own page and its latest.json.

    py -3 scripts/check_versions.py

Run it before pushing any tool update. The home page's card chip ("v1.2") is written by hand and nothing else
updates it: a tool page rebuilt by its repo's build_landing.py moves to the new version, the card stays behind.
That happened twice (Paperboy 1.2, 2026-10-19, and before it). latest.json, where a tool has one, is what the app
reads to say an update is out. Exits 1 and names each card that disagrees, or whose version cannot be read.

It also checks the "Most downloaded" badge (the `top` class, 2026-11-08): among the free tools on the home page, the
one with the most confirmed people on our own email list must be the card wearing it, or this exits 1 and names the
one that passed it. The numbers are the dashboard's, read from the Time Tracker (Kit's, until the forms left it in
2026-12). Its key is TT_API_KEY, never printed; with no key or no network, that check says it was skipped and does not
fail.
"""
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
# One block per card: its classes and all that is in it
blocks = re.findall(r'<a class="card([^"]*)"[^>]*>(.*?)</a>', home, re.S)
if not blocks:
    sys.exit("no tool cards found on index.html: the card markup changed, so update this check")

bad = []
for _, block in blocks:
    name = re.search(r"<h2>([^<]+)</h2>", block).group(1)
    chip = re.search(r'<span class="chip">([^<]*)<', block)
    if not chip or not re.fullmatch(r"v[0-9]+\.[0-9]+", chip.group(1)):
        bad.append(f"{name}: its home card says {chip.group(1)!r}, not a version like v1.2" if chip
                   else f"{name}: no version chip on its home card")
        continue
    card = chip.group(1)[1:]
    latest = os.path.join(ROOT, name.lower(), "latest.json")
    page = os.path.join(ROOT, name.lower(), "index.html")
    if not os.path.exists(page):
        bad.append(f"{name}: no {name.lower()}/index.html to compare with")
        continue
    m = re.search(r'class="chip">v([0-9.]+)<', open(page, encoding="utf-8").read())
    if not m:
        bad.append(f"{name}: no version chip on its page")
    elif m.group(1) != card:
        bad.append(f"{name}: home card says v{card}, its page says v{m.group(1)}")
    elif os.path.exists(latest) and json.load(open(latest, encoding="utf-8")).get("version") != card:
        bad.append(f"{name}: its page says v{card}, {name.lower()}/latest.json does not")
    else:
        print(f"ok  {name} v{card}")


def tt_key():
    key = os.environ.get("TT_API_KEY")   # set but empty: no key, on purpose
    if key is None and sys.platform == "win32":
        import winreg
        try:
            key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "TT_API_KEY")[0]
        except OSError:
            pass
    return key


def signups(key, tools):
    # Confirmed people per tool, as the dashboard counts them. Nothing else in the answer is kept or printed.
    req = urllib.request.Request("https://time-tracker-production-0a32.up.railway.app/api/desk/stats",
                                 headers={"x-api-key": key, "Accept": "application/json",
                                          "User-Agent": "avp-check-versions"})
    with urllib.request.urlopen(req, timeout=60) as r:
        answer = json.load(r)
    if answer.get("listSource") != "ours":
        return {}
    return {name.lower(): n for name, n in answer.get("byTag") or [] if name.lower() in tools}


free = [re.search(r"<h2>([^<]+)</h2>", b).group(1) for c, b in blocks if '<p class="price">Free</p>' in b]
badged = [re.search(r"<h2>([^<]+)</h2>", b).group(1) for c, b in blocks if " top" in f" {c} "]
if len(badged) > 1:
    bad.append("Most downloaded: on " + " and ".join(badged) + ", one card only")
elif badged:
    key = tt_key()
    if not key:
        print(f"skip  Most downloaded ({badged[0]}): no TT_API_KEY here to check it with")
    else:
        try:
            counts = signups(key, [n.lower() for n in free])
        except Exception as e:  # noqa: BLE001 - no network, server down: say so, never fail the push on it
            counts = None
            print(f"skip  Most downloaded ({badged[0]}): the Time Tracker did not answer ({e.__class__.__name__})")
        if counts == {}:
            print(f"skip  Most downloaded ({badged[0]}): the Time Tracker had no counts from our own list")
        elif counts:
            lead = max(counts, key=counts.get)
            mine = counts.get(badged[0].lower(), 0)
            if lead != badged[0].lower():
                bad.append(f"Most downloaded: {lead.capitalize()} has {counts[lead]:,} signups, {badged[0]} {mine:,}; "
                           "move the `top` class to its card")
            else:
                runner = sorted(counts.values())[-2] if len(counts) > 1 else 0
                print(f"ok  Most downloaded: {badged[0]} {mine:,} signups (next {runner:,})")

for b in bad:
    print("MISMATCH  " + b)
sys.exit(1 if bad else 0)

"""ad_queue - pick the next organic ad to post, and run the weekly YouTube cover batch.

The posting order comes from Time Tracker (GET /api/ads/order), the same order its Posts tab shows: the rules are in
time-tracker src/lib/ad-order.ts, in words in the marketing plan ("Which ad posts next"). This script adds what the tab
doesn't know: the files in Organic Ads\\1 - Ready to post, the covers and the YouTube picks, in
Organic Ads\\Posting queue.json. The posting itself is Claude's runbook: avp-landing README, "Posting the daily ad".

Commands
  status          every Ready card: its two cuts, its three covers, its YouTube upload and cover pick
  next [-n 5]     the Ready cards in posting order: the day each goes up, why, and what a later one waits for
  youtube-batch   build "<ad> (covers).mp4" (covers a, b, c, half a second each, then the ad) for the next ads and
                  upload each to YouTube PRIVATE, so Anthony can pick a thumbnail in the app. --dry-run first.
  picks           read back which cover Anthony picked on each uploaded video, and record it
  hold <Tool> "why" [--unhold]   keep a tool's ads out of the order (Sidekick, 2026-12-17: no ad did well)
  set <card> <key> <value>   record something by hand. In the queue file: ad, instagram, link, covers, pick, youtube.
                  On the card: poston (2027-01-26: not before it, first on it), cutfrom (the ad it repeats); "none" clears

Windows: run with `py -3 -u`. Needs Pillow and requests, and ffmpeg on PATH for youtube-batch.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GITHUB = REPO.parent                                   # the folder holding every tool repo


def dropbox_root() -> Path:
    info = Path(os.environ.get("LOCALAPPDATA", "")) / "Dropbox" / "info.json"
    try:
        return Path(json.loads(info.read_text(encoding="utf-8"))["personal"]["path"])
    except Exception:
        return Path.home() / "Dropbox"


TOOLS = dropbox_root() / "AVP Tools"
ADS = TOOLS / "Organic Ads"
READY = ADS / "1 - Ready to post"
FINISHED = ADS / "0 - Ad Production" / "2 - Finished ads"   # one folder per card: "<card> - <Tool> - <title>"
LOG =ADS / "Organic ads log.csv"
QUEUE = ADS / "Posting queue.json"
TT = "https://time-tracker-production-0a32.up.railway.app"

NO_YOUTUBE = {"trawler"}                                # Trawler never goes on YouTube (channel warning 2026-10-08)


# ------------------------------------------------------------------------------------------------- data ----
def tt_key() -> str:
    k = os.environ.get("TT_API_KEY")
    if not k and sys.platform == "win32":
        import winreg
        try:
            k = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "TT_API_KEY")[0]
        except OSError:
            pass
    if not k:
        sys.exit("TT_API_KEY is not set on this machine (time-tracker README, 'Auth Flow')")
    return k


def tt_ads() -> list[dict]:
    import requests
    r = requests.get(f"{TT}/api/ads", headers={"x-api-key": tt_key()}, timeout=30)
    if r.status_code != 200:
        sys.exit(f"Time Tracker /api/ads answered {r.status_code}: {r.text[:200]}")
    return r.json()


def is_carousel(card: dict) -> bool:
    return bool(re.search(r"carousel", card.get("title") or "", re.I))


def load_queue() -> dict:
    if QUEUE.is_file():
        q = json.loads(QUEUE.read_text(encoding="utf-8"))
    else:
        q = {}
    q.setdefault("ads", {})
    return q


def save_queue(q: dict) -> None:
    QUEUE.write_text(json.dumps(q, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def log_rows() -> list[dict]:
    if not LOG.is_file():
        return []
    with LOG.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def slug(tool: str) -> str:
    return re.sub(r"[^a-z0-9]", "", tool.lower())


# ------------------------------------------------------------------------------------- one card's files ----
def ad_number(card: dict, entry: dict, rows: list[dict]) -> int | None:
    """The tool's own ad number (file names use it), which is not the card number."""
    if entry.get("ad"):
        return int(entry["ad"])
    # The receipt AVP Dashboard leaves when it copies an approved render into Ready to post names the file it wrote,
    # so it is the truth. A "(ad N" in a card's title can be the Prompter script's number instead: Trawler cards 61
    # and 62 said "ad 9" and "ad 10" and became ads 11 and 12 (2026-12-18).
    if FINISHED.is_dir():
        for folder in FINISHED.glob(f"{card['number']} - *"):
            receipt = folder / "Copied to Ready to post.txt"
            if receipt.is_file():
                m = re.search(rf"{re.escape(card['tool'])} - Organic ad (\d+) - ", receipt.read_text(encoding="utf-8",
                              errors="replace"), re.I)
                if m:
                    return int(m.group(1))
    m = re.search(r"\((?:ad|post) (\d+)", card.get("title") or "", re.I)
    if m:
        return int(m.group(1))
    for r in rows:
        if r.get("Tool", "").lower() != card["tool"].lower():
            continue
        if re.search(rf"\b[Cc]ard #?{card['number']}\b", (r.get("Notes") or "") + " " + (r.get("Ad") or "")):
            m = re.match(r"Ad (\d+)", r.get("Ad") or "")
            if m:
                return int(m.group(1))
    return None


def cuts(card: dict, n: int | None, entry: dict) -> dict:
    """{"instagram": Path|None, "link": Path|None}: the 🔥 cut and the YouTube TikTok (link in bio) cut."""
    out = {"instagram": None, "link": None}
    for key in out:
        if entry.get(key):
            p = Path(entry[key])
            out[key] = p if p.is_absolute() else READY / p
    if n is None or not READY.is_dir():
        return out
    prefix = f"{card['tool']} - Organic ad {n} - ".lower()
    for f in READY.iterdir():
        name = f.name.lower()
        if not name.startswith(prefix) or f.suffix.lower() not in (".mp4", ".mov"):
            continue
        if out["instagram"] is None and re.search(r"instagram|_ig", name):
            out["instagram"] = f
        elif out["link"] is None and re.search(r"youtube tiktok|_link|link\.", name):
            out["link"] = f
    return out


def on_this_pc(saved: str) -> Path:
    """A path from the queue file, as this PC has it. Both PCs share the file, and each has its Dropbox elsewhere."""
    p = Path(saved)
    _, under_dropbox, rest = saved.partition("\\Dropbox\\")
    return dropbox_root() / rest if under_dropbox and not p.is_file() else p


def covers(card: dict, n: int | None, entry: dict) -> list[Path]:
    """The three drawn covers a, b, c, in order: the ones saved with the upload, if this PC has them. Otherwise looked
    for in avp-landing art/covers, then the tool's Dropbox folder, then the tool's repo."""
    saved = [on_this_pc(c) for c in entry.get("covers") or []]
    if saved and all(p.is_file() for p in saved):
        return saved
    if n is None:
        return []
    s = slug(card["tool"])
    found = {}
    places = [REPO / "art" / "covers", TOOLS / card["tool"], GITHUB / s / "marketing"]
    for place in places:
        if not place.is_dir():
            continue
        for x in "abc":
            if x in found:
                continue
            hits = sorted(place.rglob(f"{s}-ad{n}{x}.jpg")) if place != REPO / "art" / "covers" \
                else [p for p in [place / f"{s}-ad{n}{x}.jpg"] if p.is_file()]
            if hits:
                found[x] = hits[0]
    return [found[x] for x in "abc"] if len(found) == 3 else [found[x] for x in "abc" if x in found]


def off_youtube(card: dict, entry: dict) -> bool:
    """An ad that shows Trawler stays off YouTube, whatever tool its card is under (Anthony, 2026-12-23, on AVP ad 1,
    whose first tip is Trawler). Read from the card's title and notes; `set <card> noyoutube yes|no` decides by hand."""
    if slug(card["tool"]) in NO_YOUTUBE:
        return True
    if entry.get("noyoutube"):
        return entry["noyoutube"] == "yes"
    words = f"{card.get('title') or ''} {card.get('notes') or ''}".lower()
    return any(t in words for t in NO_YOUTUBE)


def describe(card: dict, q: dict, rows: list[dict]) -> dict:
    entry = q["ads"].get(str(card["number"]), {})
    n = ad_number(card, entry, rows)
    c = cuts(card, n, entry)
    cv = covers(card, n, entry)
    yt = entry.get("youtube") or {}
    missing = []
    if n is None:
        missing.append("ad number (set <card> ad <N>)")
    if not c["instagram"]:
        missing.append("Instagram cut")
    if not c["link"]:
        missing.append("YouTube TikTok cut")
    if len(cv) < 3:
        missing.append(f"covers ({len(cv)} of 3)")
    needs_yt = not off_youtube(card, entry)
    pick = entry.get("pick")
    if not pick:
        missing.append("cover pick" + ("" if not needs_yt else " (in the YouTube app)" if yt.get("id")
                                       else " (not on YouTube yet)"))
    return {"card": card, "entry": entry, "ad": n, "cuts": c, "covers": cv, "youtube": yt,
            "needs_youtube": needs_yt, "pick": pick, "missing": missing}


# -------------------------------------------------------------------------------------------- ordering ----
def posting_plan() -> dict:
    """The order, as the Posts tab shows it. The rules live in time-tracker src/lib/ad-order.ts and nowhere else
    (2026-12-19: this script had its own copy and missed that Trawler 61 and 62 were the same video)."""
    import requests
    r = requests.get(f"{TT}/api/ads/order", headers={"x-api-key": tt_key()}, timeout=30)
    if r.status_code != 200:
        sys.exit(f"Time Tracker /api/ads/order answered {r.status_code}: {r.text[:200]}")
    return r.json()


def ranked_cards(ads: list[dict], plan: dict) -> list[tuple[dict, dict]]:
    """(card, its line in the plan), in posting order."""
    by_number = {a["number"]: a for a in ads}
    return [(by_number[p["number"]], p) for p in plan["order"] if p["number"] in by_number]


def recent_posts(ads: list[dict]) -> list[dict]:
    posted = [a for a in ads if a["status"] == "posted" and a.get("postedAt") and not is_carousel(a)]
    return sorted(posted, key=lambda a: a["postedAt"], reverse=True)


# -------------------------------------------------------------------------------------------- commands ----
def print_held(plan):
    for h in plan["held"]:
        print(f"(held, not posted: {h['tool']}: {h['why']})")


def fmt_card(card):
    return f"#{card['number']} {card['tool']}" + (f" - {card['title']}" if card.get("title") else "")


def cmd_status(a) -> int:
    ads, q, rows, plan = tt_ads(), load_queue(), log_rows(), posting_plan()
    print_held(plan)
    for card, _ in ranked_cards(ads, plan):
        d = describe(card, q, rows)
        print(fmt_card(card))
        print(f"   ad {d['ad'] or '?'} | IG cut: {d['cuts']['instagram'].name if d['cuts']['instagram'] else '-'}"
              f" | link cut: {d['cuts']['link'].name if d['cuts']['link'] else '-'}")
        yt = d["youtube"].get("id") or ("not needed (no YouTube)" if not d["needs_youtube"] else "-")
        print(f"   covers {len(d['covers'])}/3 | YouTube {yt} | pick {d['pick'] or '-'}")
        print("   READY TO POST" if not d["missing"] else "   missing: " + ", ".join(d["missing"]))
    return 0


def cmd_next(a) -> int:
    ads, q, rows, plan = tt_ads(), load_queue(), log_rows(), posting_plan()
    print_held(plan)
    print("last posts: " + ", ".join(f"{p['tool']} {p['postedAt'][:10]}" for p in recent_posts(ads)[:3]))
    print(f"proven share of the last 10: {plan['provenShare']:.0%} (target 70%)")
    if plan["emptyOn"]:
        print(f"first day with nothing fresh to post: {plan['emptyOn']}")
    for s in plan["sales"]:
        print(f"{s['tool']} sale {s['from']} to {s['to']}: {s['linedUp']} of {s['need']} ads lined up, {s['inWork']} in the works")
    print()
    for i, (card, p) in enumerate(ranked_cards(ads, plan)[: a.n], 1):
        d = describe(card, q, rows)
        state = "ready" if not d["missing"] else "NOT ready: " + ", ".join(d["missing"])
        # A card planned for a later day is not the one to post today, however near the top it sits.
        wait = f" | WAIT until {p['notBefore']}: {p['wait']}" if p["notBefore"] else ""
        print(f"{i}. {p['day'] or 'no day yet'}  {fmt_card(card)}\n   {'; '.join(p['why'])}{wait}\n   {state}")
    return 0


def match_pick(image_path: Path, cover_paths: list[Path]) -> tuple[str | None, list[float]]:
    from PIL import Image, ImageChops, ImageStat
    def small(p):
        return Image.open(p).convert("L").resize((90, 160))
    yt = small(image_path)
    diffs = [ImageStat.Stat(ImageChops.difference(yt, small(c))).mean[0] for c in cover_paths]
    best = min(range(len(diffs)), key=diffs.__getitem__)
    others = [d for i, d in enumerate(diffs) if i != best]
    # a clear match: close to one cover and far from the others (Ramper ad 55: 2.8 vs 19.0 and 19.2)
    if diffs[best] < 8 and all(o > 2 * diffs[best] + 4 for o in others):
        return "abc"[best], diffs
    return None, diffs


def cmd_youtube_batch(a) -> int:
    ads, q, rows = tt_ads(), load_queue(), log_rows()
    ranked = ranked_cards(ads, posting_plan())
    todo = []
    for card, _ in ranked:
        d = describe(card, q, rows)
        if not d["needs_youtube"] or d["youtube"].get("id") or d["pick"]:
            continue
        if not d["cuts"]["link"] or len(d["covers"]) < 3 or d["ad"] is None:
            print(f"skip {fmt_card(card)}: missing " + ", ".join(m for m in d["missing"] if "pick" not in m))
            continue
        todo.append(d)
        if len(todo) == a.n:
            break
    if not todo:
        print("nothing to upload")
        return 0
    sys.path.insert(0, str(HERE))
    import avp_youtube as yt
    print(f"{len(todo)} to upload, PRIVATE:")
    for d in todo:
        print(f"- {fmt_card(d['card'])}: {d['cuts']['link'].name} + {', '.join(c.name for c in d['covers'])}")
    if a.dry_run:
        print("[dry] nothing built or uploaded")
        return 0
    c = yt.read_creds()
    token = yt.access_token(c)
    yt.assert_channel(token, c["channel_handle"], False)
    work = Path(tempfile.mkdtemp(prefix="ad_queue_"))
    for d in todo:
        card = d["card"]
        out = work / f"{card['tool']} - Organic ad {d['ad']} - covers.mp4"
        r = subprocess.run([sys.executable, "-u", str(REPO / "art" / "covers" / "cover_frame.py"),
                            *map(str, d["covers"]), str(d["cuts"]["link"]), "--out", str(out)])
        if r.returncode or not out.is_file():
            print(f"cover_frame failed on {fmt_card(card)}; skipped")
            continue
        title = f"{card['tool']} ad {d['ad']} (cover pick, private)"
        vid = yt.upload({"file": str(out), "title": title, "description": "", "visibility": "private"}, token)
        token = yt.access_token(c)
        entry = q["ads"].setdefault(str(card["number"]), {})
        entry["ad"] = d["ad"]
        entry["covers"] = [str(p) for p in d["covers"]]
        entry["youtube"] = {"id": vid, "uploaded": datetime.now().isoformat(timespec="minutes"),
                            "cover_frames": 3, "trimmed": False, "public": False}
        save_queue(q)
        out.unlink(missing_ok=True)
        print(f"   {fmt_card(card)} -> https://studio.youtube.com/video/{vid}/edit (private)")
    print("\nNext: Anthony opens each in the YouTube app and sets the thumbnail to the cover he likes. "
          "Then run `picks`.")
    return 0


def thumbnail_9x16(vid: str, token: str, dest: Path) -> Path | None:
    """The video's current thumbnail, cropped to its 9:16 middle. The API's URLs work for private videos too (signed
    i9.ytimg.com links; the public i.ytimg.com/vi/<id>/... paths 404 until the video is public). maxres is 1280x720
    with the vertical frame pillarboxed in its centre."""
    import requests
    from PIL import Image
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "snippet", "id": vid},
                     headers={"Authorization": "Bearer " + token}, timeout=30).json()
    items = r.get("items") or []
    if not items:
        return None
    thumbs = items[0]["snippet"].get("thumbnails", {})
    for key in ("maxres", "standard", "high"):
        if key in thumbs:
            img = requests.get(thumbs[key]["url"], timeout=30)
            if img.status_code == 200:
                dest.write_bytes(img.content)
                im = Image.open(dest).convert("RGB")
                w, h = im.size
                cw = round(h * 9 / 16)
                if cw < w:
                    im = im.crop(((w - cw) // 2, 0, (w - cw) // 2 + cw, h))
                im.save(dest)
                return dest
    return None


def cmd_picks(a) -> int:
    sys.path.insert(0, str(HERE))
    import avp_youtube as yt
    c = yt.read_creds()
    token = yt.access_token(c)
    q = load_queue()
    work = Path(tempfile.mkdtemp(prefix="ad_picks_"))
    for num, entry in q["ads"].items():
        vid = (entry.get("youtube") or {}).get("id")
        if not vid or entry.get("pick") or not entry.get("covers"):
            continue
        drawn = [on_this_pc(c) for c in entry["covers"]]
        gone = [p for p in drawn if not p.is_file()]
        if gone:
            print(f"#{num}: skipped, this PC does not have {gone[0]}")
            continue
        img = thumbnail_9x16(vid, token, work / f"{vid}.jpg")
        if not img:
            print(f"#{num}: no thumbnail yet (still processing?)")
            continue
        pick, diffs = match_pick(img, drawn)
        shown = " ".join(f"{x}={d:.1f}" for x, d in zip("abc", diffs))
        if pick:
            entry["pick"] = pick
            save_queue(q)
            print(f"#{num}: picked {pick.upper()} ({shown})")
        else:
            print(f"#{num}: no clear pick yet ({shown})")
    return 0


def tt_write(method: str, path: str, body: dict) -> dict:
    import requests
    r = requests.request(method, f"{TT}{path}", json=body, headers={"x-api-key": tt_key()}, timeout=30)
    if r.status_code != 200:
        sys.exit(f"Time Tracker {path} answered {r.status_code}: {r.text[:200]}")
    return r.json()


def cmd_hold(a) -> int:
    held = tt_write("PUT", "/api/ads/held", {"tool": a.tool, "why": None if a.unhold else a.why or "held"})
    print(f"{a.tool} back in the posting order" if a.unhold else f"{a.tool} held: {held[a.tool]}")
    return 0


def cmd_set(a) -> int:
    if a.key in ("poston", "cutfrom"):                  # on the card itself, in Time Tracker ("none" clears it)
        card = next((c for c in tt_ads() if str(c["number"]) == a.card), None)
        if not card:
            sys.exit(f"no card {a.card}")
        value = "" if a.value.lower() == "none" else a.value
        tt_write("PATCH", f"/api/ads/{card['id']}", {{"poston": "postOn", "cutfrom": "cutFrom"}[a.key]: value})
        print(f"{fmt_card(card)}: {a.key} = {a.value}")
        return 0
    q = load_queue()
    entry = q["ads"].setdefault(a.card, {})
    if a.key == "covers":
        entry["covers"] = [s.strip() for s in a.value.split(",")]
    elif a.key == "youtube":
        entry.setdefault("youtube", {})["id"] = a.value
    elif a.key == "noyoutube":
        if a.value.lower() not in ("yes", "no"):
            sys.exit("noyoutube takes yes or no")
        entry["noyoutube"] = a.value.lower()
    elif a.key == "ad":
        entry["ad"] = int(a.value)
    else:
        entry[a.key] = a.value
    save_queue(q)
    print(f"#{a.card} {a.key} = {a.value}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    p = sub.add_parser("next"); p.add_argument("-n", type=int, default=5); p.set_defaults(fn=cmd_next)
    p = sub.add_parser("youtube-batch"); p.add_argument("-n", type=int, default=7)
    p.add_argument("--dry-run", action="store_true"); p.set_defaults(fn=cmd_youtube_batch)
    sub.add_parser("picks").set_defaults(fn=cmd_picks)
    p = sub.add_parser("hold", help="keep a tool's ads out of the posting order (--unhold to bring them back)")
    p.add_argument("tool"); p.add_argument("why", nargs="?"); p.add_argument("--unhold", action="store_true")
    p.set_defaults(fn=cmd_hold)
    p = sub.add_parser("set"); p.add_argument("card"); p.add_argument("key",
        choices=["ad", "instagram", "link", "covers", "pick", "youtube", "noyoutube", "poston", "cutfrom"]); p.add_argument("value")
    p.set_defaults(fn=cmd_set)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

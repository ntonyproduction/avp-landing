"""ad_queue - pick the next organic ad to post, and run the weekly YouTube cover batch.

Anthony's rules for which ad goes next are in the marketing plan ("Which ad posts next", 2026-12-17). This script reads
the Time Tracker Ads tab (cards in Ready to post), the files in Organic Ads\\1 - Ready to post, and the queue file
Organic Ads\\Posting queue.json, and applies them. The posting itself is Claude's runbook: avp-landing README,
"Posting the daily ad".

Commands
  status          every Ready card: its two cuts, its three covers, its YouTube upload and cover pick
  next [-n 5]     the Ready cards in posting order, with why each sits where it does
  youtube-batch   build "<ad> (covers).mp4" (covers a, b, c, half a second each, then the ad) for the next ads and
                  upload each to YouTube PRIVATE, so Anthony can pick a thumbnail in the app. --dry-run first.
  picks           read back which cover Anthony picked on each uploaded video, and record it
  hold <Tool> "why" [--unhold]   keep a tool's ads out of the order (Sidekick, 2026-12-17: no ad did well)
  set <card> <key> <value>   record something by hand (key: ad, instagram, link, covers, pick, youtube, pinned)

The queue file holds what the Ads tab doesn't: per card number, its files, covers, the YouTube video id, the cover
pick, and a "pinned" map of card number -> date for pieces that must post on a given day.

Selling weeks (marketing plan 12a/section 5, Anthony 2026-12-17): while a paid or freemium release on the Time Tracker
Releases calendar is selling (its launch beat to its last-day beat), the day's FIRST post goes to that tool (tools
sharing the week alternate); the second post of the day follows the usual rules. No dated ad items on the calendar.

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
from datetime import date, timedelta, datetime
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

PROVEN = re.compile(r"new hook|re-?hook|app tour|split screen", re.I)
NO_YOUTUBE = {"trawler"}                                # Trawler never goes on YouTube (channel warning 2026-10-08)
PRIORITY = {"P1": 0, "P2": 1, "P3": 2}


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
    q.setdefault("pinned", {})
    q.setdefault("held", {})                            # tool -> why it is not promoted for now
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
    m = re.search(r"\(ad (\d+)", card.get("title") or "", re.I)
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


def covers(card: dict, n: int | None, entry: dict) -> list[Path]:
    """The three drawn covers a, b, c, in order. Looked for in avp-landing art/covers, then the tool's Dropbox folder,
    then the tool's repo."""
    if entry.get("covers"):
        return [Path(c) for c in entry["covers"]]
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
    needs_yt = slug(card["tool"]) not in NO_YOUTUBE
    pick = entry.get("pick")
    if not pick:
        missing.append("cover pick" + ("" if not needs_yt else " (in the YouTube app)" if yt.get("id")
                                       else " (not on YouTube yet)"))
    return {"card": card, "entry": entry, "ad": n, "cuts": c, "covers": cv, "youtube": yt,
            "needs_youtube": needs_yt, "pick": pick, "missing": missing}


# -------------------------------------------------------------------------------------------- ordering ----
def recent_posts(ads: list[dict]) -> list[dict]:
    posted = [a for a in ads if a["status"] == "posted" and a.get("postedAt") and not is_carousel(a)]
    return sorted(posted, key=lambda a: a["postedAt"], reverse=True)


BASE_GAP = 21   # days between two ads cut from the same base video (Anthony, 2026-12-17)
TWO_A_DAY_FROM = date(2027, 1, 1)   # marketing plan section 3: two posts a day from January


def per_day(d: date) -> int:
    return 2 if d >= TWO_A_DAY_FROM else 1


def slot_at(i: int, today: date, done_today: int) -> tuple[date, bool]:
    """The day the i-th next post goes up, and whether it is that day's first post. done_today = posted already today."""
    n, d = i + done_today, today
    while n >= per_day(d):
        n -= per_day(d)
        d += timedelta(days=1)
    return d, n == 0


def selling_weeks() -> list[tuple[date, date, str]]:
    """(first day, last day, tool) for every paid or freemium release on the Releases calendar that has a launch beat.
    Read-only; an unreachable calendar just means no sale-week rule today."""
    import requests
    try:
        r = requests.get(f"{TT}/api/releases", headers={"x-api-key": tt_key()}, timeout=30)
        rel = r.json()
        rel = rel.get("releases", rel) if isinstance(rel, dict) else rel
    except Exception as e:  # noqa: BLE001
        print(f"(Releases calendar not read, no sale-week rule: {e})")
        return []
    out = []
    for x in rel:
        if x.get("kind") not in ("paid", "freemium") or x.get("status") in ("parked", "released"):
            continue
        starts = sorted(b["date"] for b in x.get("beats", []) if b["kind"] == "launch")
        ends = sorted(b["date"] for b in x.get("beats", []) if b["kind"] == "lastday")
        if starts and ends and (x.get("tool") or x.get("name")):
            out.append((date.fromisoformat(starts[0]), date.fromisoformat(ends[-1]), (x.get("tool") or x["name"]).lower()))
    return out
HOOK_ON = re.compile(r"(?:new hook|re-?hook)\s+on\s+(?:ad\s*)?(\d+)", re.I)
OWN_AD = re.compile(r"\(ad\s*(\d+)", re.I)


def base_of(card: dict) -> tuple[str, str] | None:
    """The video an ad is cut from: 'new hook on ad 5' is ad 5; otherwise the ad itself, when its number shows."""
    t = card.get("title") or ""
    m = HOOK_ON.search(t) or OWN_AD.search(t)
    return (card["tool"].lower(), m.group(1)) if m else None


def rank(ready: list[dict], posted: list[dict], q: dict, today: date,
         sales: list[tuple[date, date, str]] | None = None) -> list[tuple[dict, list[str]]]:
    sales = sales or []
    done_today = sum(1 for p in posted if p["postedAt"][:10] == today.isoformat())
    sale_turns: dict[tuple[date, date], int] = {}      # tools sharing a selling week take the mornings in turn
    base_last = {}
    for p in posted:
        b = base_of(p)
        if b and b not in base_last:
            base_last[b] = date.fromisoformat(p["postedAt"][:10])
    last_tools = [p["tool"].lower() for p in posted[:2]]
    window = list(posted[:10])
    proven_share = (sum(bool(PROVEN.search(p.get("title") or "")) for p in window) / len(window)) if window else 0.7
    want_proven = proven_share < 0.7

    def key(card):
        nonlocal want_proven
        why = []
        pin = q["pinned"].get(str(card["number"]))
        pinned_today = pin == today.isoformat()
        if pin and not pinned_today:
            why.append(f"pinned to {pin}")
        if pinned_today:
            why.append("pinned to today")
        tool = card["tool"].lower()
        repeat = 2 if last_tools and tool == last_tools[0] else 1 if tool in last_tools else 0
        if repeat == 2:
            why.append("same tool as the last post")
        elif repeat == 1:
            why.append("tool posted two ago")
        proven = bool(PROVEN.search(card.get("title") or ""))
        lane_ok = proven == want_proven
        why.append(("proven" if proven else "new") + (" (the side that's behind)" if lane_ok else ""))
        pr = PRIORITY.get(card.get("priority") or "P3", 2)
        why.append(card.get("priority") or "P3")
        why.append(f"ready since {card['updatedAt'][:10]}")
        future_pin = 1 if (pin and pin > today.isoformat()) else 0
        b = base_of(card)
        day, first = slot_at(len(order), today, done_today)  # the day this slot would post, and if it opens the day
        on_sale = 1
        if first:
            weeks = [w for w in sales if w[0] <= day <= w[1]]
            if weeks:
                span = (weeks[0][0], weeks[0][1])
                tools = sorted(w[2] for w in weeks if (w[0], w[1]) == span)
                turn = tools[sale_turns.get(span, 0) % len(tools)]
                if tool == turn or (tool in [w[2] for w in weeks] and not any(c["tool"].lower() == turn for c in left)):
                    on_sale = 0
                    why.insert(0, f"{day}: first post of a {tool} selling day")
        too_soon = 0
        if b in base_last and (day - base_last[b]).days < BASE_GAP:
            too_soon = 1
            why.insert(0, f"WAIT: same video as ad {b[1]}'s cut posted {base_last[b]}, not before {base_last[b] + timedelta(days=BASE_GAP)}")
        return (0 if pinned_today else 1, on_sale, too_soon, future_pin, repeat, pr, 0 if lane_ok else 1, card["updatedAt"]), why

    # One pick at a time, as if each were posted, so a week's lineup alternates tools and lanes too.
    order, left = [], list(ready)
    while left:
        scored = sorted(((key(c), c) for c in left), key=lambda t: t[0][0])
        (_, why), best = scored[0]
        order.append((best, why))
        left.remove(best)
        day, first = slot_at(len(order) - 1, today, done_today)
        for w in sales:
            if first and w[0] <= day <= w[1] and best["tool"].lower() == w[2]:
                sale_turns[(w[0], w[1])] = sale_turns.get((w[0], w[1]), 0) + 1
                break
        if base_of(best):
            base_last[base_of(best)] = today + timedelta(days=len(order) - 1)
        last_tools[:] = [best["tool"].lower()] + last_tools[:1]
        window.insert(0, best)
        del window[10:]
        share = sum(bool(PROVEN.search(p.get("title") or "")) for p in window) / len(window)
        want_proven = share < 0.7
    return order, proven_share


# -------------------------------------------------------------------------------------------- commands ----
def ready_cards(ads, q=None):
    held = {t.lower() for t in (q or load_queue())["held"]}
    return [a for a in ads if a["status"] == "ready" and not is_carousel(a) and a["tool"].lower() not in held]


def print_held(q):
    for tool, why in q["held"].items():
        print(f"(held, not posted: {tool}: {why})")


def fmt_card(card):
    return f"#{card['number']} {card['tool']}" + (f" - {card['title']}" if card.get("title") else "")


def cmd_status(a) -> int:
    ads, q, rows = tt_ads(), load_queue(), log_rows()
    print_held(q)
    for card in ready_cards(ads, q):
        d = describe(card, q, rows)
        print(fmt_card(card))
        print(f"   ad {d['ad'] or '?'} | IG cut: {d['cuts']['instagram'].name if d['cuts']['instagram'] else '-'}"
              f" | link cut: {d['cuts']['link'].name if d['cuts']['link'] else '-'}")
        yt = d["youtube"].get("id") or ("not needed (no YouTube)" if not d["needs_youtube"] else "-")
        print(f"   covers {len(d['covers'])}/3 | YouTube {yt} | pick {d['pick'] or '-'}")
        print("   READY TO POST" if not d["missing"] else "   missing: " + ", ".join(d["missing"]))
    return 0


def cmd_next(a) -> int:
    ads, q, rows = tt_ads(), load_queue(), log_rows()
    posted = recent_posts(ads)
    ranked, share = rank(ready_cards(ads, q), posted, q, date.today(), selling_weeks())
    print_held(q)
    print("last posts: " + ", ".join(f"{p['tool']} {p['postedAt'][:10]}" for p in posted[:3]))
    print(f"proven share of the last 10: {share:.0%} (target 70%)\n")
    for i, (card, why) in enumerate(ranked[: a.n], 1):
        d = describe(card, q, rows)
        state = "ready" if not d["missing"] else "NOT ready: " + ", ".join(d["missing"])
        print(f"{i}. {fmt_card(card)}\n   {'; '.join(why)}\n   {state}")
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
    ranked, _ = rank(ready_cards(ads, q), recent_posts(ads), q, date.today(), selling_weeks())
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
        img = thumbnail_9x16(vid, token, work / f"{vid}.jpg")
        if not img:
            print(f"#{num}: no thumbnail yet (still processing?)")
            continue
        pick, diffs = match_pick(img, [Path(c) for c in entry["covers"]])
        shown = " ".join(f"{x}={d:.1f}" for x, d in zip("abc", diffs))
        if pick:
            entry["pick"] = pick
            print(f"#{num}: picked {pick.upper()} ({shown})")
        else:
            print(f"#{num}: no clear pick yet ({shown})")
    save_queue(q)
    return 0


def cmd_hold(a) -> int:
    q = load_queue()
    if a.unhold:
        q["held"] = {t: w for t, w in q["held"].items() if t.lower() != a.tool.lower()}
        print(f"{a.tool} back in the posting order")
    else:
        q["held"][a.tool] = a.why or "held"
        print(f"{a.tool} held: {q['held'][a.tool]}")
    save_queue(q)
    return 0


def cmd_set(a) -> int:
    q = load_queue()
    if a.key == "pinned":
        q["pinned"][a.card] = a.value
    else:
        entry = q["ads"].setdefault(a.card, {})
        if a.key == "covers":
            entry["covers"] = [s.strip() for s in a.value.split(",")]
        elif a.key == "youtube":
            entry.setdefault("youtube", {})["id"] = a.value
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
        choices=["ad", "instagram", "link", "covers", "pick", "youtube", "pinned"]); p.add_argument("value")
    p.set_defaults(fn=cmd_set)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

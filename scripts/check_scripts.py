"""Checks the Python scripts of this folder, as check_scripts.js does for the site's own.

    py -3 scripts/check_scripts.py

Run it before pushing a change to avp_instagram.py, avp_threads.py, avp_facebook.py, avp_x.py, avp_youtube.py,
ad_queue.py or check_versions.py. Nothing is posted and nothing leaves the computer: the answers of Instagram, Threads,
Facebook, X, YouTube and the Time Tracker are written here, and the queue file and git checkouts it uses are its own.
Exits 1 and names each check that fails.
"""
import argparse
import contextlib
import io
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import time
import types
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ad_queue as queue  # noqa: E402
import avp_facebook as facebook  # noqa: E402
import avp_instagram as ig  # noqa: E402
import avp_threads as threads  # noqa: E402
import avp_x as x_com  # noqa: E402
import avp_youtube as youtube  # noqa: E402

bad = 0


def check(what, ok, got):
    global bad
    bad += not ok
    print(f"ok  {what}" if ok else f"FAIL  {what}: got {got!r}")


# ---------------- avp_instagram.py, avp_threads.py: a post that is live but cannot be read back ----------------

live, removed, asked, waits = [], [], [], []
# What goes wrong. "publish" and "read" answer 500. "cut": the post goes up and its answer never comes. "error": it goes up
# and a 500 comes back. "garbled": it goes up and the answer cannot be read. "status": its container cannot be read then either.
broken = set()


class Answer:
    content = b"{}"

    def __init__(self, body, code=200):
        self.body, self.status_code, self.ok, self.text = body, code, code < 400, str(body)

    def json(self):
        if self.body is None:
            raise ValueError("Expecting value: line 1 column 1 (char 0)")
        return self.body


def request(method, url, data=None, **_):
    last = url.split("/")[-1]
    asked.append(last)
    down = Answer({"error": {"message": "Please retry your request later."}}, 500)
    if last in ("video_reels", "video_stories") and data["upload_phase"] == "start":
        return Answer({"video_id": "888", "upload_url": "https://example.test/upload"})
    if last in ("media_publish", "threads_publish", "video_reels", "video_stories", "tweets"):
        if "publish" in broken:
            return down
        if last == "threads_publish" and live:      # Meta: the same container sent again posts nothing and gives the id
            return Answer({"id": "777"})
        live.append(last)
        if "cut" in broken:
            raise OSError("Read timed out.")
        if "garbled" in broken:
            return Answer(None)
        return down if "error" in broken else Answer({"id": "777", "success": True, "data": {"id": "777"}})
    if last == "777":
        return down if "read" in broken else Answer({"id": "777", "permalink": "https://example.test/post/abc"})
    if last in ("media", "threads"):
        return Answer({"id": "55"})
    if last == "55":
        code = "PUBLISHED" if live else "FINISHED"
        return down if live and "status" in broken else Answer({"status_code": code, "status": code})
    if last == "888":
        return Answer({"status": {"uploading_phase": {"status": "complete"}}, "permalink_url": "/reel/888", "published": bool(live)})
    if last == "2":
        return Answer({"id": "2", "name": facebook.PAGE_NAME})
    if "x.com" in url:
        return Answer({"data": {"id": "1", "username": x_com.PINNED_USERNAME}})
    return Answer({"id": "1", "username": "audiovisionproductions"})


class Net:
    RequestException = OSError
    request = staticmethod(request)
    post = staticmethod(lambda url, **_: Answer({}))


ig.requests = threads.requests = facebook.requests = x_com.requests = Net
ig.time = types.SimpleNamespace(sleep=waits.append, time=time.time, strftime=time.strftime)
ig.load = lambda: {"ig_user_id": "1", "page_token": "t", "page_id": "2"}
threads.load = lambda: {"token": "t", "saved_at": time.time()}
x_com.load = lambda: dict.fromkeys(("consumer_key", "consumer_secret", "access_token", "access_secret"), "k")
x_com.x_copy, x_com.upload_video = (lambda video: video), (lambda *_: "m1")
ig.stage_reel = lambda video: ("https://example.test/a.mp4", "a.mp4")
ig.unstage_reel = removed.append
ig.url_live = ig.probe_video = lambda _: None
staging = ig.require_main, ig.check_cover, ig.stage_cover
ig.require_main, ig.check_cover, ig.stage_cover = (lambda: None), (lambda _: (1080, 1920)), (lambda *_: "https://example.test/c.jpg")

folder = tempfile.TemporaryDirectory()
video = os.path.join(folder.name, "a.mp4")
open(video, "wb").close()
common = dict(video=video, caption="c", text="c", caption_file=None, cover=None, slug=None, trial=None, timeout=5,
              dry_run=False, stop_before_publish=False, keep_asset=False, item=None, at=None, image=None)
posts = (("an Instagram reel", ig.cmd_post_reel, {}),
         ("an Instagram reel with a cover", ig.cmd_post_reel, {"cover": video}),
         ("an Instagram story", ig.cmd_post_story, {}),
         ("a Threads video", threads.cmd_post, {}),
         ("a Threads carousel", threads.cmd_post, {"item": [video, video]}))


def run(post, extra, *down):
    broken.clear()
    broken.update(down)
    for seen in (live, removed, asked, waits):
        seen.clear()
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            post(argparse.Namespace(**{**common, **extra}))
        return None, said.getvalue()
    except SystemExit as e:
        return str(e.code), said.getvalue()
    except ValueError as e:  # a script that stops on its own error says none of its own words
        return repr(e), said.getvalue()


for name, post, extra in posts:
    failed, said = run(post, extra)
    check(f"{name} goes out and shows its link", not failed and len(live) == 1 and "example.test/post/abc" in said, (failed, said))

    failed, said = run(post, extra, "read")
    check(f"{name} that is live but cannot be read back does not end as a failure", not failed and len(live) == 1, failed)
    check("  it says not to post it again, and its id", "do not post it again" in said and "777" in said and "retry" not in said, said)
    check("  and the staged copy is removed", "a.mp4" in removed, removed)

    failed, said = run(post, extra, "publish")
    check(f"{name} that did not go out still ends as a failure", bool(failed) and not live, failed)
    check("  after asking for a minute whether it went up", sum(waits) == 60, waits)

    for how in ("cut", "error", "garbled"):
        failed, said = run(post, extra, how)
        check(f"{name} that is live but whose answer was lost ({how}) does not end as a failure", not failed and len(live) == 1 and
              "a.mp4" in removed and "" not in asked, (failed, live, removed, asked))
        check("  it says not to post it again, and where it is", "do not post it again" in said and "retry" not in said and
              ("example.test/post/abc" in said if "Threads" in name else "on the profile" in said), said)

    failed, said = run(post, extra, "cut", "status")
    check(f"{name} that went up where nobody can say so ends as a failure, and says to look first",
          "It may be live all the same: look at the profile before posting it again" in str(failed) and
          "without re-uploading" not in said, (failed, said))

# Facebook and X cannot be asked afterwards, so a lost answer ends as a failure that says where to look.
for name, post, where in (("a Facebook reel", facebook.cmd_post_reel, "Look at the Page before posting it again"),
                          ("a Facebook story", facebook.cmd_post_story, "Look at the Page before posting it again"),
                          ("an X post", x_com.cmd_post, "before posting it again")):
    failed, said = run(post, {})
    check(f"{name} goes out", not failed and len(live) == 1, (failed, said))
    for how in ("cut", "error", "garbled"):
        failed, said = run(post, {}, how)
        check(f"{name} whose answer was lost ({how}) says it may be live, and to look before posting it again",
              where in str(failed) and "live" in failed and len(live) == 1 and
              ("published=True" in said or name == "an X post"), (failed, said))
ig.require_main, ig.check_cover, ig.stage_cover = staging

broken.add("read")
try:
    with contextlib.redirect_stdout(io.StringIO()):
        ig.cmd_verify(argparse.Namespace(media_id="777"))
    failed = None
except SystemExit as e:
    failed = e.code
check("verify still fails when the post cannot be read", bool(failed), failed)

# ---------------- avp_instagram.py: staging a cover when main moved on GitHub ----------------

# Three git checkouts of its own: GitHub's side, this computer's, and another session's.
site = Path(folder.name) / "site"


def g(where, *cmd):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.test", "-c", "core.autocrlf=false", *cmd],
                       cwd=site / where, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"git {' '.join(cmd)}: {r.stderr}")
    return r.stdout.strip()


def commit(where, path, text):
    (site / where / path).parent.mkdir(parents=True, exist_ok=True)
    (site / where / path).write_text(text)
    g(where, "add", ".")
    g(where, "commit", "-qm", f"{where}: {path}")


def other_session(text):
    g("other", "pull", "-q", "--ff-only")
    commit("other", "index.html", text)
    g("other", "push", "-q")


def stage(name):
    """What commit_folder answers for this folder: its commit, or why it stopped."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return ig.commit_folder(f"art/ig/{name}", name), None
    except SystemExit as e:
        return None, str(e.code)


site.mkdir()
g(".", "init", "-q", "--bare", "-b", "main", "github")
g(".", "clone", "-q", "github", "other")
commit("other", "index.html", "1")
g("other", "push", "-q", "-u", "origin", "HEAD:main")
g(".", "clone", "-q", "github", "here")
for key, value in (("user.name", "t"), ("user.email", "t@example.test")):
    g("here", "config", key, value)
real, ig.REPO = ig.REPO, site / "here"

other_session("2")
(site / "here/art/ig/one").mkdir(parents=True)
(site / "here/art/ig/one/cover.jpg").write_text("a cover")
sha, stopped = stage("one")
check("main behind GitHub: it asks for a pull, and does not blame unpushed work",
      stopped and "1 commit behind" in stopped and "git pull --ff-only" in stopped and "unpushed" not in stopped, stopped)
check("  before committing anything", g("here", "rev-list", "--count", "@{u}..HEAD") == "0", g("here", "log", "--oneline"))
g("here", "pull", "-q", "--ff-only")
sha, stopped = stage("one")
check("  and after the pull the cover goes up", sha and g("github", "rev-parse", "main") == sha, stopped)
other_session("3")
check("a cover already on GitHub is used as it is, behind or not", stage("one") == (sha, None), stage("one"))
(site / "github").rename(site / "away")
check("  and with GitHub out of reach", stage("one") == (sha, None), stage("one"))
(site / "away").rename(site / "github")

(site / "here/art/ig/one/cover.jpg").write_text("a new cover")
g("here", "commit", "-qam", "a cover whose push was refused")
sha, stopped = stage("one")
check("with a commit of its own waiting, it asks for the pull that can work", stopped and "git pull --rebase" in stopped, stopped)
g("here", "reset", "-q", "--hard", "@{u}")
commit("here", "launch/index.html", "a page held back")
sha, stopped = stage("one")
check("work held back on main still stops it, and is named", stopped and "unpushed" in stopped and "here: launch/index.html" in stopped, stopped)
ig.REPO = real

# ---------------- ad_queue.py: covers saved by the other computer ----------------

# The queue file is shared through Dropbox, and each computer has its Dropbox somewhere else.
Image = ig.Image
dropbox = Path(folder.name) / "here" / "Dropbox"
drawn = dropbox / "AVP Tools" / "Ramper" / "Ads" / "Covers"
drawn.mkdir(parents=True)
queue.dropbox_root = lambda: dropbox
queue.QUEUE, queue.TOOLS, queue.REPO, queue.GITHUB = Path(folder.name) / "queue.json", dropbox / "none", Path(folder.name), Path(folder.name)
queue.READY = queue.FINISHED = Path(folder.name) / "none"
colours = dict(a=(200, 30, 30), b=(30, 200, 30), c=(240, 240, 240))
for ad in (5, 6, 7):
    for x, colour in colours.items():
        Image.new("RGB", (90, 160), colour).save(drawn / f"ramper-ad{ad}{x}.jpg")


def saved(ad, home):
    return {"ad": ad, "youtube": {"id": f"VIDEO{ad}"}, "covers": [f"{home}\\AVP Tools\\Ramper\\Ads\\Covers\\ramper-ad{ad}{x}.jpg" for x in "abc"]}


def thumbnail(video, token, dest):
    Image.new("RGB", (90, 160), colours["b"]).save(dest)
    return dest


queue.thumbnail_9x16 = thumbnail
sys.modules["avp_youtube"] = types.SimpleNamespace(read_creds=dict, access_token=lambda c: "t")
other = r"C:\Users\someone-else\Dropbox"
queue.save_queue({"ads": {"5": saved(5, dropbox), "6": saved(6, other), "8": saved(8, other), "7": saved(7, other)}})
said = io.StringIO()
try:
    with contextlib.redirect_stdout(said):
        queue.cmd_picks(None)
    failed = None
except Exception as e:  # noqa: BLE001
    failed = repr(e)
picks = {k: e.get("pick") for k, e in queue.load_queue()["ads"].items()}
check("the picks are read whichever computer saved the covers", not failed and picks == {"5": "b", "6": "b", "7": "b", "8": None}, (failed, picks))
check("an ad whose covers are nowhere is skipped, by name", "#8" in said.getvalue(), said.getvalue())

ads = queue.load_queue()
found = {ad: queue.describe({"number": ad, "tool": "Ramper", "title": ""}, ads, [])["covers"] for ad in (5, 6, 8)}
check("status counts the covers this computer can open", {k: (len(v), all(p.is_file() for p in v)) for k, v in found.items()}
      == {5: (3, True), 6: (3, True), 8: (0, True)}, found)


def stops(img, covers):
    if any("ad6" in str(c) for c in covers):
        raise OSError("the disk went away")
    return "b", [9.0, 0.0, 9.0]


queue.save_queue({"ads": {"5": saved(5, dropbox), "6": saved(6, dropbox)}})
real, queue.match_pick = queue.match_pick, stops
with contextlib.suppress(OSError), contextlib.redirect_stdout(io.StringIO()):
    queue.cmd_picks(None)
queue.match_pick = real
check("a pick already read is kept when a later one goes wrong", queue.load_queue()["ads"]["5"].get("pick") == "b", queue.load_queue()["ads"]["5"].get("pick"))
del sys.modules["avp_youtube"]

# ---------------- avp_youtube.py: an upload on a bad line ----------------

PART = youtube.CHUNK = 1000


class YouTube:
    """YouTube's side of one upload in parts. `plan` says what goes wrong and when: {number of the request: "cut" (no
    answer, and the part did not arrive), "deaf" (it arrived, the answer is lost) or "busy" (as deaf, with a 503)}."""

    def __init__(self, plan):
        self.plan, self.asked, self.got, self.finished = plan, 0, 0, False

    def post(self, url, **_):
        answer = Answer({})
        answer.headers = {"Location": "https://example.test/session"}
        return answer

    def put(self, url, data=b"", headers=None, **_):
        self.asked += 1
        wrong = self.plan.get(self.asked)
        if wrong == "cut":
            raise OSError("connection lost")
        span, size = headers["Content-Range"].removeprefix("bytes ").split("/")
        refused = self.finished and data                # the session is over: there is nothing left to send
        if data and not refused:
            assert int(span.split("-")[0]) == self.got, f"part from {span}, {self.got} had arrived"
            self.got += len(data)
            self.finished = self.got == int(size)
        if wrong == "deaf":
            raise OSError("timed out")
        answer = Answer({"id": "REAL"}, 503 if wrong == "busy" else 400 if refused else 200 if self.finished else 308)
        answer.headers = {"Range": f"bytes=0-{self.got - 1}"} if self.got else {}
        return answer


clip = os.path.join(folder.name, "upload.mp4")
with open(clip, "wb") as fh:
    fh.write(b"x" * (3 * PART))


def upload(plan):
    """What upload() gives back, how many times it asked YouTube, and how long it waited in all."""
    tube, waits = YouTube(plan), []
    youtube._requests = lambda: tube
    real, youtube.time = youtube.time, types.SimpleNamespace(sleep=waits.append, time=time.time)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return youtube.upload({"file": clip, "title": "t"}, "token"), tube, sum(waits)
    except SystemExit as e:
        return f"stopped: {e.code}", tube, sum(waits)
    except Exception as e:  # noqa: BLE001
        return f"crashed: {e!r}", tube, sum(waits)
    finally:
        youtube.time = real


got, tube, waited = upload({})
check("an upload in parts gives its video", got == "REAL" and tube.asked == 3 and not waited, (got, tube.asked, waited))
got, tube, waited = upload({2: "cut", 3: "cut", 4: "cut"})
check("a line that stays down for a few tries does not end the upload", got == "REAL", got)
check("  and it waits between tries, a little longer each time", waited == 2 + 4 + 8, waited)
got, tube, _ = upload({1: "cut"})
check("a cut before anything arrived starts from the first byte", got == "REAL" and tube.got == 3 * PART, got)
for name, how in (("lost", "deaf"), ("a passing error", "busy")):
    got, tube, _ = upload({3: how})
    check(f"when the answer to the last part is {name}, the finished video is not sent again", got == "REAL" and tube.asked == 4, (got, tube.asked))
got, tube, waited = upload(dict.fromkeys(range(2, 40), "cut"))
check("a line that never comes back ends it, after about two minutes", got.startswith("stopped: upload failed") and 60 < waited < 240, (got, waited))

# ---------------- check_versions.py: the "Most downloaded" badge ----------------

HERE = os.path.dirname(os.path.abspath(__file__))
home = open(os.path.join(HERE, "..", "index.html"), encoding="utf-8").read()
cards = re.findall(r'<a class="card([^"]*)"[^>]*>(.*?)</a>', home, re.S)
name_of = {body: re.search(r"<h2>([^<]+)</h2>", body).group(1) for _, body in cards}
badge = next(name_of[body] for css, body in cards if " top" in css)
other = next(name_of[body] for css, body in cards if " top" not in css and '<p class="price">Free</p>' in body)
paid = next(name_of[body] for _, body in cards if '<p class="price">Free</p>' not in body)


def versions(answer, key="a-key"):
    """check_versions.py with the Time Tracker answering `answer`: its exit code, its lines, what it asked."""
    asked = []

    def urlopen(req, timeout=0):
        asked.append((req.full_url, req.headers))
        if answer is None:
            raise OSError("no network")
        return contextlib.nullcontext(io.StringIO(json.dumps(answer)))

    real, before = urllib.request.urlopen, {k: os.environ.get(k) for k in ("TT_API_KEY", "KIT_API_KEY")}
    urllib.request.urlopen = urlopen
    os.environ.update({k: key for k in before})
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            runpy.run_path(os.path.join(HERE, "check_versions.py"), run_name="__main__")
        code = 0
    except SystemExit as e:
        code = e.code
    finally:
        urllib.request.urlopen = real
        for k, v in before.items():
            os.environ.pop(k) if v is None else os.environ.update({k: v})
    return code, [line for line in said.getvalue().splitlines() if "Most downloaded" in line], asked


def ours(**counts):
    return {"listSource": "ours", "byTag": [[name.lower(), n] for name, n in counts.items()], "confirmed": 98765}


code, said, asked = versions(ours(**{badge: 3000, other: 2000, paid: 9000}))
check("the badge is judged on our own list, free tools only",
      code == 0 and len(said) == 1 and said[0].startswith(f"ok  Most downloaded: {badge} 3,000 signups (next 2,000)"), (code, said))
check("  one read, of the Time Tracker", len(asked) == 1 and "/api/desk/stats" in asked[0][0], [a for a, _ in asked])
check("  and nothing else in its answer is shown", "98" not in "".join(said), said)

code, said, _ = versions(ours(**{badge: 3000, other: 3001}))
check("a free tool that passes the badged one fails the check, by name", code == 1 and other in "".join(said), (code, said))

for why, answer, key in (("without a key", ours(**{badge: 1, other: 2}), ""),
                         ("without a network", None, "a-key"),
                         ("when the counts come from Kit", {**ours(**{badge: 1, other: 2}), "listSource": "kit"}, "a-key"),
                         ("when the list could not be read", {"emailError": "Could not read the email list"}, "a-key")):
    code, said, asked = versions(answer, key)
    check(f"{why}, it says it was skipped and does not fail",
          code == 0 and len(said) == 1 and said[0].startswith("skip") and (key or not asked), (code, said, len(asked)))

print(f"{bad} failed" if bad else "all good")
sys.exit(1 if bad else 0)

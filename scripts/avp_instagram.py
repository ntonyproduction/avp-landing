"""avp_instagram - publish photos and carousels to the Audio Vision Productions Instagram.

ONE credential store for every repo. Nothing secret lives in a project folder.

  store:  %AVP_IG_HOME%  or  <home>/.avp/instagram
  file:   credentials.json  {app_id, app_secret, page_id, page_token, ig_user_id, ig_username}

Commands
  auth      one-time: trade a short-lived token for a Page token that does not expire
  whoami    print which Instagram account the stored token posts to, and today's quota
  post      one image or a carousel, from files or a folder
  post-reel one vertical video, staged as a GitHub release asset and removed after;
            --cover sets the reel's cover image (staged like a post's JPEGs)
  publish   publish a container left behind by `post --stop-before-publish`
  verify    read a published post back by id

Instagram only accepts JPEG, so PNG slides are converted on the way out. The API never
takes the bytes: it fetches a public URL, so `post` stages the JPEGs into this repo,
commits that folder alone on main, pushes, waits for GitHub to serve them at URLs pinned
to that commit, and only then publishes.

Every post re-reads the token's account and REFUSES if it is not the pinned username:
this browser profile is signed in as a personal account too, and a post cannot be moved
between accounts afterwards.

Windows: run with `py -3 -u`. Needs `requests` and `Pillow`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests
from PIL import Image

try:
    sys.stdout.reconfigure(errors="replace", line_buffering=True)
    sys.stderr.reconfigure(errors="replace", line_buffering=True)
except Exception:  # noqa: BLE001
    pass

API = "https://graph.facebook.com/v26.0"
PINNED_USERNAME = "audiovisionproductions"
REPO = Path(__file__).resolve().parent.parent
STAGE_DIR = "art/ig"
RAW = "https://raw.githubusercontent.com/ntonyproduction/avp-landing/main"
MAX_WIDTH = 1440          # Instagram downscales anything wider, so do it here with a good filter
REEL_TAG = "ig-staging"   # a release that exists only to hand Instagram a public URL
REEL_MIN_SEC, REEL_MAX_SEC = 3, 15 * 60
REEL_MAX_BYTES = 1_000_000_000
# Trial reels (Content Publishing API, `trial_params`): shown to non-followers only.
# Graduating one to followers is not in the API; MANUAL leaves that to the app.
TRIAL_STRATEGY = {"manual": "MANUAL", "auto": "SS_PERFORMANCE"}
COVER_RATIO = 9 / 16      # the Reels tab shows the cover whole; the grid crops its centre to 3:4
MIN_RATIO, MAX_RATIO = 0.79, 1.91  # 4:5 portrait .. 1.91:1 landscape, with slack:
                                   # a 1080x1350 slide lands exactly on 0.8 and must not
                                   # fail the check on a float rounding


# --------------------------------------------------------------------------- store

def store() -> Path:
    return Path(os.environ.get("AVP_IG_HOME", Path.home() / ".avp" / "instagram"))


def load() -> dict:
    path = store() / "credentials.json"
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except FileNotFoundError:
        sys.exit(f"no credentials at {path}. Run `auth` first (see the module docstring).")
    except OSError as e:
        sys.exit(f"could not read {path}: {e}")


def save(creds: dict) -> None:
    path = store() / "credentials.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(creds, fh, indent=2)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    print(f"wrote {path}")


# --------------------------------------------------------------------------- graph

def graph(method: str, path: str, **params):
    url = f"{API}/{path.lstrip('/')}"
    try:
        r = requests.request(method, url,
                             data=params if method == "POST" else None,
                             params=None if method == "POST" else params,
                             timeout=60)
    except requests.RequestException as e:
        sys.exit(f"could not reach the Graph API: {e}")
    if not r.ok:
        try:
            err = r.json().get("error", {})
            detail = err.get("error_user_msg") or err.get("message") or r.text[:400]
        except ValueError:
            detail = r.text[:400]
        sys.exit(f"Graph API returned {r.status_code} for {method} {path}: {detail}")
    return r.json()


def try_graph(method: str, path: str, **params):
    """Like graph() but returns None instead of exiting, for probing."""
    try:
        r = requests.request(method, f"{API}/{path.lstrip('/')}",
                             data=params if method == "POST" else None,
                             params=None if method == "POST" else params, timeout=60)
    except requests.RequestException:
        return None
    return r.json() if r.ok else None


def granted_pages(app_id: str, app_secret: str, token: str) -> list[dict]:
    """Pages the user actually granted, read from the token itself.

    Facebook Login for Business hands out business-scoped tokens, and those can leave
    /me/accounts empty even when the Page was granted. The Page ids are in the token's
    granular_scopes, so ask the token what it was given and look each one up.
    """
    data = graph("GET", "debug_token", input_token=token,
                 access_token=f"{app_id}|{app_secret}").get("data", {})
    ids: list[str] = []
    for scope in data.get("granular_scopes", []):
        for target in scope.get("target_ids") or []:
            if target not in ids:
                ids.append(target)
    pages = []
    for target in ids:
        page = try_graph("GET", target, fields="name,access_token", access_token=token)
        if page and page.get("access_token"):
            pages.append(page)
    return pages


def account(creds: dict) -> dict:
    """Re-read who the stored token actually posts as. Never trust the cached username."""
    me = graph("GET", creds["ig_user_id"], fields="id,username",
               access_token=creds["page_token"])
    if me.get("username") != PINNED_USERNAME:
        sys.exit(f"REFUSING: the stored token posts as @{me.get('username')}, "
                 f"not @{PINNED_USERNAME}. Re-run `auth` with the right account.")
    return me


# --------------------------------------------------------------------------- auth

def cmd_auth(args) -> None:
    creds = {}
    path = store() / "credentials.json"
    if path.exists():
        with open(path, encoding="utf-8-sig") as fh:
            creds = json.load(fh)
    app_id = args.app_id or creds.get("app_id")
    app_secret = args.app_secret or creds.get("app_secret")
    if not app_id or not app_secret:
        sys.exit("need --app-id and --app-secret the first time")

    print("trading the short-lived token for a long-lived one ...")
    long_lived = graph("GET", "oauth/access_token", grant_type="fb_exchange_token",
                       client_id=app_id, client_secret=app_secret,
                       fb_exchange_token=args.token)["access_token"]

    print("looking for the Page ...")
    pages = graph("GET", "me/accounts", fields="name,id,access_token",
                  access_token=long_lived).get("data", [])
    if not pages:
        print("  /me/accounts is empty; reading the Pages out of the token instead ...")
        pages = granted_pages(app_id, app_secret, long_lived)
    if not pages:
        sys.exit("that token has no Pages on it. Is the account a Business/Creator "
                 "account linked to a Facebook Page, and did you grant every permission?")

    chosen = None
    for page in pages:
        ig = graph("GET", page["id"], fields="instagram_business_account{id,username}",
                   access_token=page["access_token"]).get("instagram_business_account")
        if ig and ig.get("username") == PINNED_USERNAME:
            chosen = (page, ig)
            break
        print(f"  skipping Page {page['name']!r} -> "
              f"@{ig.get('username') if ig else 'no Instagram account'}")
    if not chosen:
        sys.exit(f"none of those Pages is linked to @{PINNED_USERNAME}")
    page, ig = chosen

    save({"app_id": app_id, "app_secret": app_secret,
          "page_id": page["id"], "page_token": page["access_token"],
          "ig_user_id": ig["id"], "ig_username": ig["username"]})
    print(f"ready: posts will go to @{ig['username']} via the Page {page['name']!r}")
    print("this Page token has no expiry date; re-run `auth` only if it is revoked.")


# --------------------------------------------------------------------------- whoami

def cmd_doctor(args) -> None:
    """Ask Facebook what a token can actually see. Run this when `auth` says it found no Page."""
    token = args.token
    print("who the token belongs to")
    me = graph("GET", "me", fields="id,name", access_token=token)
    print(f"  {me.get('name')}  (id {me.get('id')})\n")

    print("permissions on the token")
    perms = graph("GET", "me/permissions", access_token=token).get("data", [])
    granted = sorted(p["permission"] for p in perms if p.get("status") == "granted")
    declined = sorted(p["permission"] for p in perms if p.get("status") != "granted")
    print(f"  granted:  {', '.join(granted) or 'none'}")
    if declined:
        print(f"  DECLINED: {', '.join(declined)}")
    for need in ("pages_show_list", "instagram_basic", "instagram_content_publish"):
        if need not in granted:
            print(f"  !! {need} is missing; the token cannot do the job without it")
    print()

    print("Pages this person has a role on  (GET /me/accounts)")
    pages = graph("GET", "me/accounts", fields="name,id", access_token=token).get("data", [])
    if not pages:
        print("  NONE from /me/accounts.")
        if args.app_id and args.app_secret:
            print("  reading the Pages out of the token instead ...")
            pages = granted_pages(args.app_id, args.app_secret, token)
        else:
            print("  pass --app-id and --app-secret to look inside the token itself,")
            print("  which is where a business-scoped token keeps its Page ids.")
    if not pages:
        print("  still nothing: this profile really has no Page granted to the app.")
        return
    for page in pages:
        ig = graph("GET", page["id"], fields="instagram_business_account{id,username}",
                   access_token=token).get("instagram_business_account")
        mark = "<-- this one" if ig and ig.get("username") == PINNED_USERNAME else ""
        print(f"  {page['name']!r} (id {page['id']}) -> "
              f"@{ig.get('username') if ig else 'no Instagram account linked'} {mark}")
    print("\nIf the Page is listed but shows no Instagram account, the link between the Page")
    print("and @" + PINNED_USERNAME + " is what is missing, not the token.")


def cmd_whoami(args) -> None:
    creds = load()
    me = account(creds)
    print(f"@{me['username']}  (ig user {me['id']}, page {creds['page_id']})")
    info = graph("GET", "debug_token", input_token=creds["page_token"],
                 access_token=f"{creds['app_id']}|{creds['app_secret']}").get("data", {})
    expires = info.get("expires_at")
    when = "never expires" if not expires else time.strftime("%Y-%m-%d", time.localtime(expires))
    print(f"token: {when}   scopes: {', '.join(info.get('scopes', [])) or 'unknown'}")
    data = graph("GET", f"{creds['ig_user_id']}/content_publishing_limit",
                 fields="config,quota_usage", access_token=creds["page_token"]).get("data", [])
    quota = data[0] if data else {}
    used = quota.get("quota_usage", 0)
    cap = (quota.get("config") or {}).get("quota_total", 100)
    print(f"published in the last 24h: {used}/{cap}")


# --------------------------------------------------------------------------- images

def to_jpeg(src: Path, dest: Path) -> tuple[int, int]:
    with Image.open(src) as im:
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            flat = Image.new("RGB", im.size, (255, 255, 255))
            flat.paste(im, mask=im.split()[-1])
            im = flat
        else:
            im = im.convert("RGB")
        if im.width > MAX_WIDTH:
            im = im.resize((MAX_WIDTH, round(im.height * MAX_WIDTH / im.width)), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=92, optimize=True, progressive=True)
        return im.size


def collect(args) -> list[Path]:
    if args.folder:
        folder = Path(args.folder)
        files = sorted(folder.glob("*.png")) + sorted(folder.glob("*.jpg"))
        if not files:
            sys.exit(f"no .png or .jpg in {folder}")
    else:
        files = [Path(f) for f in args.images]
    if not files:
        sys.exit("give me image paths or --folder")
    if any(f.suffix.lower() == ".mp4" for f in files) and len(files) < 2:
        sys.exit("a lone .mp4 is a reel: use post-reel")
    for f in files:
        if not f.is_file():
            sys.exit(f"no such file: {f}")
    if len(files) > 10:
        sys.exit(f"a carousel takes at most 10 images, got {len(files)}")
    return files


# --------------------------------------------------------------------------- staging

def git(*cmd: str) -> str:
    r = subprocess.run(["git", *cmd], cwd=REPO, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"git {' '.join(cmd)} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout.strip()


def git_try(*cmd: str) -> str:
    """Like git() but returns "" instead of exiting, for probing."""
    r = subprocess.run(["git", *cmd], cwd=REPO, capture_output=True, text=True)
    return "" if r.returncode else r.stdout.strip()


def git_ok(*cmd: str) -> bool:
    """Whether a git command succeeds, for yes/no questions like merge-base --is-ancestor."""
    return subprocess.run(["git", *cmd], cwd=REPO, capture_output=True, text=True).returncode == 0


def require_main() -> None:
    """Staged images are committed to this public repo, so only ever onto main, tracking
    origin/main. Anywhere else they land on the wrong branch, or never reach GitHub at all."""
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    upstream = git_try("rev-parse", "--abbrev-ref", "@{u}")
    if branch != "main":
        sys.exit(f"posting commits images to avp-landing's main branch, but this checkout is on "
                 f"{branch!r}. Switch to main first.")
    if upstream != "origin/main":
        sys.exit(f"main is tracking {upstream or 'nothing'}, not origin/main. "
                 f"Run:  git branch -u origin/main")


def commit_folder(rel: str, message: str) -> str:
    """Commit one staged folder (and nothing else that happens to be staged), push it, and return
    the commit the folder last changed in.

    A push sends every local commit on main, and main publishes the site. So before anything is
    committed, this refuses if main already holds unpushed commits that touch anything outside the
    folder (a launch page held back, say), and names them. It also stops when GitHub's main has
    commits this one lacks, because the push would be refused with the commit already made. It
    pushes only when the folder's own commit is not on GitHub yet, so a re-run after a failed push
    still pushes, and a re-run with the folder already there pushes nothing, behind or not. The
    URLs are pinned to that commit: raw.githubusercontent caches a /main/ path for five minutes, so
    an image re-staged at the same path could reach Instagram as the old one, and a commit URL
    never changes."""
    # @{u} is main as this computer last saw it, so ask GitHub first. If it cannot be reached, a push would say so.
    git_ok("fetch", "-q", "origin", "main")
    # Three dots: what changed here since the two parted. Two would also list what only GitHub changed.
    held = [f for f in git("diff", "--name-only", "@{u}...HEAD").splitlines() if not f.startswith(rel + "/")]
    if held:
        sys.exit("main has unpushed commits that touch more than this post's images, and a push would "
                 "publish them too:\n" + git("log", "--format=  %h %s", "@{u}..HEAD")
                 + "\nPush or move those first, then run this again.")
    behind = int(git("rev-list", "--count", "HEAD..@{u}"))
    last = git("log", "-1", "--format=%H", "--", rel)
    to_push = git("status", "--porcelain", "--", rel) or (last and not git_ok("merge-base", "--is-ancestor", last, "@{u}"))
    if behind and to_push:
        pull = "--rebase" if git("log", "--format=%h", "@{u}..HEAD") else "--ff-only"
        sys.exit(f"main is {behind} commit{'s' if behind > 1 else ''} behind GitHub, so the push would be refused. "
                 f"Run  git pull {pull}  first, then run this again.")
    git("add", "--", rel)
    if git("status", "--porcelain", "--", rel):
        git("commit", "-m", message, "--", rel)
        print(f"  committed {rel}")
    else:
        print(f"  {rel} already committed")
    sha = git("log", "-1", "--format=%H", "--", rel)
    if not sha:
        sys.exit(f"nothing is committed under {rel}; git may be ignoring it (check .gitignore)")
    if git_ok("merge-base", "--is-ancestor", sha, "@{u}"):
        print("  already on GitHub")
    else:
        git("push")
        print("  pushed")
    return sha


def pinned(sha: str, path: str) -> str:
    return f"{RAW.rsplit('/', 1)[0]}/{sha}/{path}"


def stage(files: list[Path], slug: str, push: bool) -> list[str]:
    rel = f"{STAGE_DIR}/{slug}"
    names, sizes = [], set()
    for i, src in enumerate(files, 1):
        dest = REPO / rel / f"{i:02d}.jpg"
        w, h = to_jpeg(src, dest)
        ratio = w / h
        if not MIN_RATIO <= ratio <= MAX_RATIO:
            sys.exit(f"{src.name} is {w}x{h} ({ratio:.2f}:1). Instagram takes 4:5 to 1.91:1.")
        sizes.add((w, h))
        names.append(dest.name)
        print(f"  {src.name} -> {rel}/{dest.name}  {w}x{h}")
    if len(sizes) > 1:
        print(f"  note: mixed sizes {sorted(sizes)}; Instagram crops a carousel "
              f"to the first image's shape")

    if push:
        sha = commit_folder(rel, f"Instagram carousel images: {slug}")
    else:
        # --no-push: the images must already be committed AND on GitHub, exactly as they are here,
        # or Instagram would fetch something other than what was just checked.
        sha = git("log", "-1", "--format=%H", "--", rel)
        if not sha:
            sys.exit(f"--no-push, but {rel} was never committed (a new date in the default slug?). "
                     f"Pass --slug with the folder that was pushed, or drop --no-push.")
        if git("status", "--porcelain", "--", rel):
            sys.exit(f"--no-push, but {rel} differs from what is committed. Drop --no-push.")
        if "origin/main" not in git_try("branch", "-r", "--contains", sha):
            sys.exit(f"--no-push, but the commit holding {rel} is not on GitHub yet. Drop --no-push.")
        print(f"  --no-push: using {rel} as committed in {sha[:8]}")
    return [pinned(sha, f"{rel}/{n}") for n in names]


def wait_for(urls: list[str], timeout: int = 180) -> None:
    print("waiting for GitHub to serve them ...")
    deadline = time.time() + timeout
    for url in urls:
        while True:
            try:
                if requests.head(url, timeout=20, allow_redirects=True).status_code == 200:
                    break
            except requests.RequestException:
                pass
            if time.time() > deadline:
                sys.exit(f"timed out waiting for {url}")
            time.sleep(3)
    print(f"  all {len(urls)} reachable")


# --------------------------------------------------------------------------- reels

def gh(*cmd: str, check: bool = True) -> str:
    """The GitHub CLI, run against this repo. Release assets live outside git history,
    which is the whole point: a 65 MB ad must never become a commit."""
    r = subprocess.run(["gh", *cmd], cwd=REPO, capture_output=True, text=True)
    if r.returncode and check:
        sys.exit(f"gh {' '.join(cmd)} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout.strip() if not r.returncode else ""


def probe_video(path: Path) -> None:
    """Best effort. ffprobe is not a dependency, so a missing one is a note, not an error."""
    if not shutil.which("ffprobe"):
        print("  (ffprobe not on PATH, skipping the shape check)")
        return
    r = subprocess.run(["ffprobe", "-v", "error", "-of", "json",
                        "-show_entries", "format=duration",
                        "-show_entries", "stream=codec_type,codec_name,width,height",
                        str(path)], capture_output=True, text=True)
    if r.returncode:
        print("  (ffprobe could not read it, skipping the shape check)")
        return
    data = json.loads(r.stdout)
    dur = float(data.get("format", {}).get("duration", 0))
    video = next((st for st in data.get("streams", []) if st.get("codec_type") == "video"), {})
    audio = next((st for st in data.get("streams", []) if st.get("codec_type") == "audio"), None)
    w, h = video.get("width", 0), video.get("height", 0)
    print(f"  {w}x{h}  {dur:.1f}s  {video.get('codec_name')}"
          f"{'/' + audio['codec_name'] if audio else ', NO AUDIO'}")
    if not REEL_MIN_SEC <= dur <= REEL_MAX_SEC:
        sys.exit(f"a reel runs {REEL_MIN_SEC}s to {REEL_MAX_SEC // 60}min, this is {dur:.1f}s.")
    if video.get("codec_name") != "h264":
        print(f"  note: Instagram wants H.264, this is {video.get('codec_name')}")
    if w and h and abs(w / h - 9 / 16) > 0.02:
        print(f"  note: {w}x{h} is not 9:16; Instagram will letterbox or crop it")


def stage_reel(video: Path) -> tuple[str, str]:
    """Upload the file as a release asset and return (public url, asset name).

    The asset name is sanitised because it becomes part of the URL, and Instagram's
    fetcher is handed that URL verbatim.
    """
    if not gh("release", "view", REEL_TAG, "--json", "tagName", check=False):
        print(f"  creating the {REEL_TAG!r} release ...")
        gh("release", "create", REEL_TAG, "--title", "Instagram staging", "--prerelease",
           "--notes", "Scratch space for publishing reels. Assets here are deleted "
                      "once Instagram has fetched them; nothing here is permanent.")

    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", video.stem).strip("-") or "reel"
    asset = f"{stem}-{time.strftime('%Y%m%d-%H%M%S')}{video.suffix.lower()}"
    tmp = Path(tempfile.mkdtemp(prefix="avp-reel-")) / asset
    try:
        os.link(video, tmp)          # same volume: instant, no second copy on disk
    except OSError:
        shutil.copy2(video, tmp)
    try:
        print(f"  uploading {asset} ({video.stat().st_size / 1048576:.1f} MB) ...")
        gh("release", "upload", REEL_TAG, str(tmp), "--clobber")
    finally:
        shutil.rmtree(tmp.parent, ignore_errors=True)

    listing = json.loads(gh("release", "view", REEL_TAG, "--json", "assets") or "{}")
    for item in listing.get("assets", []):
        if item.get("name") == asset:
            return item["url"], asset
    sys.exit(f"uploaded {asset} but GitHub does not list it on {REEL_TAG}")


def unstage_reel(asset: str) -> None:
    print(f"  removing {asset} from the {REEL_TAG!r} release ...")
    gh("release", "delete-asset", REEL_TAG, asset, "--yes", check=False)


def url_live(url: str, timeout: int = 180) -> None:
    """A release URL 302s to objects.githubusercontent.com. Follow it, and fall back to a
    one-byte GET for the case where the object store refuses HEAD."""
    print("waiting for GitHub to serve it ...")
    deadline = time.time() + timeout
    while True:
        for probe in (lambda: requests.head(url, timeout=20, allow_redirects=True),
                      lambda: requests.get(url, timeout=20, allow_redirects=True,
                                           headers={"Range": "bytes=0-0"}, stream=True)):
            try:
                if probe().status_code in (200, 206):
                    print("  reachable")
                    return
            except requests.RequestException:
                pass
        if time.time() > deadline:
            sys.exit(f"timed out waiting for {url}")
        time.sleep(3)


def check_cover(path: Path) -> tuple[int, int]:
    """Refuse a cover Instagram could not use, before a single byte of video goes up."""
    if not path.is_file():
        sys.exit(f"no such cover: {path}")
    try:
        with Image.open(path) as im:
            im.load()            # decode it all: a truncated file passes on its header alone
            w, h = im.size
    except OSError as e:
        sys.exit(f"cannot read the cover {path.name} as an image: {e}")
    if abs(w / h - COVER_RATIO) > 0.02:
        print(f"  note: the cover is {w}x{h}, not 9:16; the Reels tab shows it whole, "
              f"so Instagram will crop or letterbox it")
    return w, h


def stage_cover(cover: Path, slug: str) -> str:
    """Stage the cover the way `post` stages a carousel: a JPEG under art/ig/<slug>/, committed,
    pushed and served from raw.githubusercontent.com. That is the route Instagram is known to
    fetch images from; release assets come back as application/octet-stream, which is still
    unproven even for video. commit_folder() commits that folder alone, pushes and returns the
    commit the URL is pinned to."""
    rel = f"{STAGE_DIR}/{slug}"
    dest = REPO / rel / "cover.jpg"
    w, h = to_jpeg(cover, dest)
    print(f"  cover {cover.name} -> {rel}/cover.jpg  {w}x{h}")
    url = pinned(commit_folder(rel, f"Instagram reel cover: {slug}"), f"{rel}/cover.jpg")
    wait_for([url])
    return url


def cmd_post_reel(args) -> None:
    if args.dry_run and not (store() / "credentials.json").exists():
        creds, who = {}, "(not set up yet)"
    else:
        creds = load()
        who = "@" + account(creds)["username"]

    video = Path(args.video)
    if not video.is_file():
        sys.exit(f"no such file: {video}")
    size = video.stat().st_size
    if size > REEL_MAX_BYTES:
        sys.exit(f"{video.name} is {size / 1048576:.0f} MB; Instagram takes up to 1 GB.")
    caption = (Path(args.caption_file).read_text(encoding="utf-8").strip()
               if args.caption_file else (args.caption or ""))
    cover = Path(args.cover) if args.cover else None
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", video.stem).strip("-").lower() or "reel"
    slug = args.slug or f"{time.strftime('%Y-%m-%d')}-{stem}"

    trial = TRIAL_STRATEGY.get(args.trial) if args.trial else None
    print(f"posting a {'TRIAL ' if trial else ''}reel to {who}")
    if trial:
        print(f"  trial reel: shown to non-followers only; graduation {trial}"
              + (" (in the app, by hand)" if trial == "MANUAL" else " (Instagram shares it if it does well)"))
    print(f"  {video.name}  ({size / 1048576:.1f} MB)")
    probe_video(video)
    if cover:
        w, h = check_cover(cover)
        print(f"  cover: {cover.name}  {w}x{h}  -> {STAGE_DIR}/{slug}/cover.jpg")
    else:
        print("  cover: none, so Instagram uses the first frame (--cover sets one)")
    print(f"caption ({len(caption)} chars):\n{caption}\n")
    if args.dry_run:
        print("--dry-run: stopping before anything is uploaded or published")
        return

    # The cover first: a git failure here must not leave a 65 MB asset on the release.
    if cover:
        require_main()
    cover_url = stage_cover(cover, slug) if cover else None
    url, asset = stage_reel(video)
    published = False
    try:
        url_live(url)
        print("creating the container ...")
        extra = {"cover_url": cover_url} if cover_url else {}
        if trial:
            extra["trial_params"] = json.dumps({"graduation_strategy": trial})
        container = graph("POST", f"{creds['ig_user_id']}/media", media_type="REELS",
                          video_url=url, caption=caption,
                          access_token=creds["page_token"], **extra)["id"]
        print(f"  container {container}; Instagram is transcoding, this takes a minute ...")
        container_ready(creds, container, timeout=args.timeout)

        if args.stop_before_publish:
            print(f"\ncontainer {container} is built and NOT published.")
            print(f"publish it with:  py -3 -u scripts/avp_instagram.py publish {container}")
            print(f"the staged asset is being left in place; remove it afterwards with:")
            print(f"  gh release delete-asset {REEL_TAG} {asset} --yes")
            return
        media = publish(creds, container)
        published = True
        if cover_url and media:
            # Read back what Instagram actually uses. Informational only: the reel is already
            # live, so a failed read must not look like a failed post and invite a second one.
            got = try_graph("GET", media, fields="thumbnail_url", access_token=creds["page_token"])
            thumb = (got or {}).get("thumbnail_url")
            print(f"  cover as Instagram serves it: {thumb or 'could not be read back; look at the reel'}")
    finally:
        # Instagram keeps its own copy once the container is FINISHED, so the asset has
        # done its job. Leave it only when the post did not go out: Instagram may still be reading it.
        if published and not args.keep_asset:
            unstage_reel(asset)
        elif not published:
            print(f"\nleaving {asset} staged. Another try uploads its own copy.")
            print(f"remove it with:  gh release delete-asset {REEL_TAG} {asset} --yes")


def cmd_post_story(args) -> None:
    """One vertical video as a story (24 h, no caption: the API takes none for stories). Staged and
    removed exactly like a reel. Added 2026-11-21 for the release stories (CLAUDE.md, "Every release
    gets announced")."""
    creds = load()
    who = "@" + account(creds)["username"]
    video = Path(args.video)
    if not video.is_file():
        sys.exit(f"no such file: {video}")
    print(f"posting a STORY to {who}")
    print(f"  {video.name}  ({video.stat().st_size / 1048576:.1f} MB)")
    probe_video(video)
    if args.dry_run:
        print("--dry-run: stopping before anything is uploaded or published")
        return
    url, asset = stage_reel(video)
    published = False
    try:
        url_live(url)
        container = graph("POST", f"{creds['ig_user_id']}/media", media_type="STORIES",
                          video_url=url, access_token=creds["page_token"])["id"]
        print(f"  container {container}; Instagram is transcoding ...")
        container_ready(creds, container, timeout=args.timeout)
        media = publish(creds, container)
        published = True
        if media:
            print(f"story published: {media}")
    finally:
        if published:
            unstage_reel(asset)
        else:
            print(f"\nleaving {asset} staged. Another try uploads its own copy.")


# --------------------------------------------------------------------------- publish

def container_ready(creds: dict, cid: str, timeout: int = 300) -> None:
    deadline = time.time() + timeout
    while True:
        s = graph("GET", cid, fields="status_code,status", access_token=creds["page_token"])
        code = s.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            sys.exit(f"Instagram rejected container {cid}: {s.get('status', code)}")
        if time.time() > deadline:
            sys.exit(f"container {cid} stuck at {code}")
        time.sleep(3)


def cmd_post(args) -> None:
    if args.dry_run and not (store() / "credentials.json").exists():
        creds, who = {}, "(not set up yet)"   # a plan is worth printing before `auth` has run
    else:
        creds = load()
        who = "@" + account(creds)["username"]
    files = collect(args)
    if args.caption_file:
        caption = Path(args.caption_file).read_text(encoding="utf-8").strip()
    else:
        caption = args.caption or ""
    default_name = Path(args.folder).name if args.folder else files[0].stem
    slug = args.slug or f"{time.strftime('%Y-%m-%d')}-{default_name}"

    print(f"posting {len(files)} image(s) to {who} as {slug!r}")
    for i, f in enumerate(files, 1):
        print(f"  {i}. {f.name}")
    print(f"caption ({len(caption)} chars):\n{caption}\n")
    if args.dry_run:
        print("--dry-run: stopping before anything is converted, pushed or published")
        return

    if not args.no_push:          # --no-push commits nothing; stage() checks its commit is on GitHub
        require_main()
    # Carousel items may be videos (2026-11-19, the Titulo carousel): an .mp4 is staged like a reel, as a release
    # asset, and goes in as a VIDEO child; the pictures are staged and pinned as before, in their own order.
    images = [f for f in files if f.suffix.lower() != ".mp4"]
    img_urls = iter(stage(images, slug, push=not args.no_push)) if images else iter(())
    items, assets = [], []
    for f in files:
        if f.suffix.lower() == ".mp4":
            probe_video(f)
            url, asset = stage_reel(f)
            assets.append(asset)
            url_live(url)
            items.append(("video", url))
        else:
            items.append(("image", next(img_urls)))
    wait_for([u for k, u in items if k == "image"])
    urls = [u for _, u in items]
    try:
        _post_containers(args, creds, items, urls, caption)
    finally:
        for a in assets:
            unstage_reel(a)


def _post_containers(args, creds: dict, items: list, urls: list, caption: str) -> None:

    ig = creds["ig_user_id"]
    if len(urls) == 1:
        print("creating the container ...")
        parent = graph("POST", f"{ig}/media", image_url=urls[0], caption=caption,
                       access_token=creds["page_token"])["id"]
    else:
        children = []
        for i, (kind, url) in enumerate(items, 1):
            print(f"creating container {i}/{len(urls)} ({kind}) ...")
            media = {"media_type": "VIDEO", "video_url": url} if kind == "video" else {"image_url": url}
            children.append(graph("POST", f"{ig}/media", is_carousel_item="true",
                                  access_token=creds["page_token"], **media)["id"])
        for cid in children:
            container_ready(creds, cid, timeout=900)
        print("creating the carousel ...")
        parent = graph("POST", f"{ig}/media", media_type="CAROUSEL",
                       children=",".join(children), caption=caption,
                       access_token=creds["page_token"])["id"]
    container_ready(creds, parent)

    if args.stop_before_publish:
        print(f"\ncontainer {parent} is built and NOT published.")
        print(f"publish it with:  py -3 -u scripts/avp_instagram.py publish {parent}")
        return
    publish(creds, parent)


def publish(creds: dict, container: str) -> str:
    """The post's id, or "" when it is live but the answer that held the id was lost."""
    print("publishing ...")
    try:
        media = graph("POST", f"{creds['ig_user_id']}/media_publish", creation_id=container,
                      access_token=creds["page_token"])["id"]
    except (SystemExit, Exception) as e:  # graph() exits on any error
        lost_answer(e, lambda: graph("GET", container, fields="status_code",
                                     access_token=creds["page_token"])["status_code"])
        print("  its link is on the profile")
        return ""
    print(f"published: {media}")
    read_back(lambda: show(creds, media), media)
    return media


def lost_answer(error, status) -> None:
    """The publish call failed or was never answered. The post can be up all the same, and then its container says
    PUBLISHED: this returns once it does. Anything else ends as a failure, but without inviting a second post."""
    print("  no clear answer; asking for up to a minute whether it went up all the same ...")
    for wait in (0, 15, 15, 15, 15):
        time.sleep(wait)
        try:
            if status() == "PUBLISHED":
                print("it IS live, only the answer was lost: do not post it again.")
                return
        except (SystemExit, Exception):  # a status that cannot be read says nothing
            pass
    sys.exit(f"{error}\nIt may be live all the same: look at the profile before posting it again.")


def read_back(show_it, post_id: str) -> None:
    """Shows a post that has just gone out. It is live whatever this read answers, so a failed read says so and carries
    on: ending as a failure would invite a second post."""
    try:
        show_it()
    except (SystemExit, Exception):  # graph() and avp_threads.call() exit on any error
        print("it IS live, but its link could not be read back: do not post it again. "
              f"Look at it later with:  verify {post_id}")


def cmd_publish(args) -> None:
    creds = load()
    account(creds)
    publish(creds, args.container)


def show(creds: dict, media_id: str) -> None:
    m = graph("GET", media_id, fields="id,permalink,media_type,timestamp,caption",
              access_token=creds["page_token"])
    print(f"\nlive: {m.get('permalink')}")
    print(f"  id {m['id']}  {m.get('media_type')}  {m.get('timestamp')}")


def cmd_verify(args) -> None:
    creds = load()
    account(creds)
    show(creds, args.media_id)


# --------------------------------------------------------------------------- cli

def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("auth", help="one-time setup")
    a.add_argument("--token", required=True,
                   help="short-lived user token from the Graph API Explorer")
    a.add_argument("--app-id")
    a.add_argument("--app-secret")
    a.set_defaults(func=cmd_auth)

    d = sub.add_parser("doctor", help="ask Facebook what a token can actually see")
    d.add_argument("--token", required=True, help="the short-lived token from the Explorer")
    d.add_argument("--app-id", help="lets doctor look inside the token itself")
    d.add_argument("--app-secret", help="lets doctor look inside the token itself")
    d.set_defaults(func=cmd_doctor)

    w = sub.add_parser("whoami", help="which account, which quota")
    w.set_defaults(func=cmd_whoami)

    o = sub.add_parser("post", help="publish an image or a carousel")
    o.add_argument("images", nargs="*", default=[], help="image paths, in post order")
    o.add_argument("--folder", help="every .png/.jpg in here, in filename order")
    cap = o.add_mutually_exclusive_group()
    cap.add_argument("--caption")
    cap.add_argument("--caption-file", help="a UTF-8 file: safest for emoji and hashtags")
    o.add_argument("--slug", help="folder name under art/ig/ (default: date + source name)")
    o.add_argument("--dry-run", action="store_true", help="show the plan, touch nothing")
    o.add_argument("--no-push", action="store_true", help="images are already live in the repo")
    o.add_argument("--stop-before-publish", action="store_true",
                   help="build the post but leave the last click for a human")
    o.set_defaults(func=cmd_post)

    r = sub.add_parser("post-reel", help="publish one vertical video as a reel")
    r.add_argument("video", help="path to the .mp4")
    rcap = r.add_mutually_exclusive_group()
    rcap.add_argument("--caption")
    rcap.add_argument("--caption-file", help="a UTF-8 file: safest for emoji and hashtags")
    r.add_argument("--cover", help="cover image, .jpg or .png at 9:16, e.g. art/covers/<tool>-ad<N>.jpg")
    r.add_argument("--slug", help="folder under art/ig/ for the cover (default: date + video name)")
    r.add_argument("--trial", nargs="?", const="manual", choices=sorted(TRIAL_STRATEGY),
                   help="post as a trial reel (non-followers only). manual (the default) never "
                        "reaches followers unless graduated in the app; auto lets Instagram share it "
                        "if it performs")
    r.add_argument("--dry-run", action="store_true", help="show the plan, touch nothing")
    r.add_argument("--keep-asset", action="store_true",
                   help="leave the staged file on the release instead of deleting it")
    r.add_argument("--stop-before-publish", action="store_true",
                   help="build the reel but leave the last click for a human")
    r.add_argument("--timeout", type=int, default=900,
                   help="seconds to wait for Instagram to transcode (default 900)")
    r.set_defaults(func=cmd_post_reel)

    st = sub.add_parser("post-story", help="publish one vertical video as a story")
    st.add_argument("video", help="path to the .mp4")
    st.add_argument("--dry-run", action="store_true", help="show the plan, touch nothing")
    st.add_argument("--timeout", type=int, default=900)
    st.set_defaults(func=cmd_post_story)

    pb = sub.add_parser("publish", help="publish a container left by --stop-before-publish")
    pb.add_argument("container")
    pb.set_defaults(func=cmd_publish)

    v = sub.add_parser("verify", help="read a published post back")
    v.add_argument("media_id")
    v.set_defaults(func=cmd_verify)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

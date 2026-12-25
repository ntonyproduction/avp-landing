# avp-landing

The Audio Vision Productions website, served by GitHub Pages at the domain in `CNAME`,
[audiovisionproductions.ca](https://audiovisionproductions.ca). The repo is public, so **everything
here is publicly readable, including the download zips**. That is fine for free tools, where the
email signup is a soft gate. A paid tool cannot be delivered from this repo: its file would sit at a
guessable URL with nothing checking who is asking.

**Pushing to `main` publishes.** There is no build step and no staging site.

## Fixes on branch claude/fixes-2026-12-24 (not built, not released)

- *Buying:* the buyer's page is never blank, keeps asking for the key when one check gets lost, and no longer says an unpaid order was paid.
- *Signing up:* the email check lets a second press through and catches `anna@gmail`; the thank-you pages say how to find the email and what to do when a computer blocks the installer.
- *Tool pages:* clips load on scroll; Tellybox's previews no longer stop a scroll or each other; Velvox's dead button is gone under Reduce Motion; ended launch prices are out of the HTML (the home cards' countdown scripts are in the git history for the next launch); every page has a doctype, a language and a title that says what the tool does; the steps to type in Premiere (Titulo), to undo (Ramper) and to put a preset on again (Flipbook) are the ones that work.
- *Scripts:* a live post is not reported as failed, picks work on both computers, a checkout behind GitHub is told to pull, a YouTube upload rides out a dropped line.
- *Checked with* `node scripts/check_scripts.js` and `py -3 scripts/check_scripts.py` (new, nothing leaves the computer; run them before pushing a page or a posting script) and headless Edge at phone and computer widths.
- *Before the next rebuild of a tool page:* the same edits go in that tool's `web/` templates, or the build undoes them. Tellybox's launch price came out of the HTML by hand on 2026-12-25; its builder leaves it out too.
- *Still for a person:* Tellybox's previews on a real iPhone, a shared Cropduster link in a chat, the next real YouTube upload.

## Layout

| Path | What it is |
|---|---|
| `index.html` | The tools hub. The site's front page, listing every tool. Written by hand, here. |
| `tt/`, `yt/`, `ig/`, `threads/`, `facebook/`, `x/`, `linkedin/` | **The bio links.** Each redirects to the hub carrying `?from=tiktok`, `?from=youtube`, `?from=instagram`, `?from=threads`, `?from=facebook`, `?from=x` or `?from=linkedin`. Set once in each profile's bio and never changed; see "The bio link" below. |
| `art/` | Images the hub uses. Plain files, not inlined. Tool renders are 900×900 JPEGs so the cards match. |
| `art/youtube-banner/` | The channel banner, one render per tool from `art/`. `python render.py` writes `banner.png` (2560×1440, uploaded to YouTube by hand) and `banner-preview.png` (the desktop, phone and TV crops). Moved here from the Cropduster repo because it covers every tool; fonts are fetched on the first run and not committed. |
| `art/covers/` | Reel covers for the organic ads, one `<tool>-ad<N>.jpg` each (1080×1920). `python covers.py` renders them and `preview.jpg`; the covers are listed in `COVERS` at the top of the script. See "Reel covers" below. |
| `art/ig/<slug>/` | Carousel and photo posts staged for Instagram to fetch. Written by `scripts/avp_instagram.py`, committed and pushed, because the Graph API reads a public URL rather than taking an upload. Small JPEGs, so they stay. |
| `cropduster/index.html` | Cropduster's product page. **Generated**, see below. |
| `cropduster/thanks/index.html` | The page people land on after subscribing. **Generated.** |
| `cropduster/Cropduster.zip` | The download itself. |
| `cropduster/demo.mp4`, `demo.jpg` | The page's demo video (a cut of the organic Short, 720×1280, audio in the -16 to -14 LUFS band) and its first frame as poster. Not generated: rendered from Resolve, then copied here. |
| `cd/yt/`, `cd/tt/` | Short links that redirect to the Cropduster page carrying `?from=youtube` and `?from=tiktok`, for pasting into comments. |
| `chatterbox/index.html` | Chatterbox's product page. **Generated**, see below. |
| `chatterbox/thanks/index.html` | Where Chatterbox's Kit form sends people after they subscribe. **Generated.** |
| `chatterbox/Chatterbox.zip` | The download: `Chatterbox-<version>-Complete.zip` from the Chatterbox repo's `release.py`, renamed. |
| `chatterbox/demo.mp4`, `demo.jpg` | Chatterbox's demo video and poster, made the same way as Cropduster's. |
| `cb/yt/`, `cb/tt/` | The same short links for Chatterbox. |
| `shutterdrag/index.html`, `thanks/index.html` | Shutterdrag's product page and thanks page. **Generated** by the Shutterdrag repo's `web/build_landing.py`. |
| `shutterdrag/Shutterdrag.zip`, `demo.mp4`, `demo.jpg` | Shutterdrag's download (`dist/Shutterdrag-<version>.zip`, renamed) and its 16:9 silent demo and poster. |
| `sd/yt/`, `sd/tt/` | The same short links for Shutterdrag. |
| `pixelito/index.html`, `thanks/index.html` | Pixelito's product page and thanks page. **Generated** by the Pixelito repo's `web/build_landing.py`. |
| `pixelito/Pixelito.zip` | The download: `dist/Pixelito-<version>.zip` from the Pixelito repo's `release.py`, renamed (the Resolve effect, the Premiere presets and an install guide for each editor). |
| `pixelito/demo.mp4`, `demo.jpg` | Pixelito's silent looping demo, 4:5 (1080×1350), cropped from the Resolve master by the Pixelito repo's `web/make_demo.py`, and its poster. |
| `px/yt/`, `px/tt/` | The same short links for Pixelito. |
| `vx/yt/`, `vx/tt/` | The same short links for Velvox. |
| `fonts/` | Montserrat's other alphabets (extended Latin, Cyrillic, Vietnamese). A page fetches one only when it uses it. The everyday letters are inside each page, see "The fonts are inside every page" below. |
| `thank-you/index.html` | Where Polar sends a buyer after paying for **any** paid tool. It names no tool, so it can sit in this public repo before a paid tool is announced. It reads `checkout_id` from its URL and points **Get your download** at the relay in the `time-tracker` repo (`DOWNLOAD_ROUTE` in its script), which checks the payment and opens the buyer's Polar download page. It first asks the relay's order route (`ORDER_ROUTE`) what was bought. A download keeps the **Get your download** button. A licence key (Cardwheel Pro) is shown on the page with a Copy button and the steps to unlock; the relay sends each product's steps, so the page still names no tool. If the relay cannot read the order (for example a sandbox checkout while Railway is on production), the page says that everything is on the Polar page and that the receipt email links to it (the email holds no key), its button goes straight to Polar's sign-in page, and it asks again every 3 seconds for about a minute. It strips the session token Polar appends from the address bar. Without a `checkout_id` it shows where to find the receipt. Written by hand, here. |
| `404.html` | What GitHub Pages shows for an address that is not there: one line and a link to all the tools. It is shown at any depth, so every link in it starts with `/`. GitHub takes `/Ramper/` and `/ramper/` for two pages, so an address typed with a capital goes on to the small-letter one. |
| `clipping/` | The old clipping-service page, kept after the tools hub took over the root. Nothing links to it; it is reachable only by its URL. |
| `scripts/avp_instagram.py` | Posts to @audiovisionproductions from the command line: `post` for an image or carousel, `post-reel` for a video (with `--cover` for its cover image). See below. |
| `scripts/check_versions.py` | Checks that every tool card on the home page shows the same `v<X.Y>` as the tool's own page and its `latest.json` (what the app reads to say an update is out), and fails naming any that differ or cannot be read. Run it before pushing any tool update (see "Do not hand-edit the generated pages"). |
| `scripts/avp_youtube.py` | Uploads and schedules on @audiovisionproductions: `auth`, `whoami`, `upload` (with `--thumbnail` for a cover), `thumbnail` (a cover on a video already up, never on a Short), `verify`. A copy of the `youtube-upload` skill's script, kept here because the canonical copy lives in the credential store (`~/.avp/youtube/`) and a store can go missing while a repo cannot. Holds no credentials. |

## Do not hand-edit the generated pages

`cropduster/index.html` and `cropduster/thanks/index.html` are built by `web/build_landing.py` in
the **Cropduster** repo, which inlines every image as a data URI and then gets copied here. Editing
them here works until the next release, which silently overwrites the change. Edit
`web/landing.template.html` or `web/thanks.template.html` in that repo instead.

The same goes for `chatterbox/index.html` and `chatterbox/thanks/index.html`, built by
`web/build_landing.py` in the **Chatterbox** repo. Its example cards are rendered there too, from
the template's own layouts, with the avatar photos in `web/avatars/`. Its Kit form ID is
`KIT_FORM_ID` at the top of that script.

**The home page's version chips are the opposite case: typed by hand here, and nothing updates them.** A tool
page rebuilt by its repo moves to the new version on its own; its card in `index.html` stays behind until someone
changes it. Missed twice, Paperboy 1.2 (2026-10-19) the second time. So a tool update changes the card in the same
commit as the tool page, and `py -3 scripts/check_versions.py` runs before the push.

**The home page wears a Santa hat and a string of lights from December 1 to January 1** (Montreal days, added 2026-12-24),
every year by itself. All of it is in `index.html`: the days in the small script in the head, the drawing under "Christmas"
in the styles and in the header. The home page only, and decorations only: its colours stay the house blue.

**Every page with a Kit form loads `/email-check.js`** (added 2026-10-03). It catches the common address
typos before the form posts (`gmail.comrm`, `gmial.com`, `hotmial.com`) and offers "Did you mean ...?";
one click fixes and sends, and a second submit sends the address as typed, so it never blocks anyone.
Real Canadian and French domains (`hotmail.ca`, `videotron.ca`, `orange.fr`) are on its known list and
are never touched. The tag is the last line of each tool's `web/landing.template.html`, so a rebuild keeps
it; a new tool's template copies it.

Since 2026-12-25 it also sends the form itself and opens `/<tool>/thanks/` whatever the server answered, after 4 seconds
at the most. When the browser posted the form, a server that was away, or that refused the form, left the visitor on a
bare error page without the tool. When the form cannot leave at all (no line, or something blocks it), the page stays,
says so and links to `/<tool>/thanks/`, which speaks of an email that would not come.


**Which editor: every thank-you page loads `/editor.js`** (added 2026-11-04). `email-check.js` keeps the
address that was sent in sessionStorage (`avp_email`); on the thank-you page `editor.js` shows "Which
editor are you on?" with six buttons (After Effects since 2026-12-22) and posts the pick to the time-tracker (`/api/kit/editor`), which
fills Kit's Editor field only when it is blank. No stored address (an update link, another tab): no box.
The tag is the last line of each tool's `web/thanks.template.html`, so a new tool's template copies it.
`/editor/` is where the same question's links in welcome email 1 land. On a phone the same script adds one line to the
page's first paragraph (2026-12-25): the files are for a computer, so open that email, or the page itself, there.

**The thank-you page carries the download itself.** Delivery used to depend entirely on Kit's
confirmation email, so anyone whose email landed in spam, or who simply never clicked, gave up their
address and got nothing. The thank-you page now shows a **Download <Tool>** button pointing at the
zip beside it, and the email is described as a copy for later rather than the way in. The zip is
publicly readable at a guessable URL anyway (see the top of this file), and the address has already
been sent by the time anyone reaches this page, so the button costs no signups. Do the same on every
tool's thank-you page.

Every accent on these pages is the house blue. No gold, orange or yellow. On every page, the hub
included, the logo top left is a link to `/`.

**The fonts are inside every page** (2026-12-25). Montserrat and IBM Plex Mono are in the first `<style>` of the page,
and the `<script data-fonts>` behind it starts them. When they came from Google, a phone stayed blank about 0.8 seconds
longer and the button jumped once the letters arrived. A new page takes those lines whole from
`terms/index.html`, as `404.html` does; a tool's pages get them from its two `web/` templates. Change them on every page in the same push, and
leave `data-fonts` on the tag. Both fonts are under the SIL Open Font License, which the lines name.
`scripts/check_scripts.js` fails when a page asks Google for them again.

**Demo videos.** Each product page shows a short demo next to its signup form: `demo.mp4` loops
muted as a preview (browsers only autoplay silent video), and **Play with sound** restarts it from
0:00 with audio, plays it once, then returns to the muted loop. The markup and script live in the
tool repo's `web/landing.template.html`; the video files live here, beside the page. To replace
one, render the new cut, check it passes the loudness gate, encode it to 720×1280 H.264 with
`-movflags +faststart`, write its first frame as `demo.jpg`, and overwrite both files.

The hub is the exception. It belongs to no single tool, so it is written and edited directly here.
Its version chips are typed by hand too, so a tool's release also sets its chip to the exact
version its product page shows (Chatterbox 1.0.1 read "v1.0" on the hub until fixed).

**The newest tool wears a NEW badge**, and only the newest. It is the `new` class on that card's
`<a>`, drawn over the render by CSS, so a launch moves one word: add `new` to the new card and take
it off the old one. Two cards reading NEW means neither is, and a badge left behind ends up on a
tool that is months old.

**The free tool with the most signups wears "★ Most downloaded"** (Anthony, 2026-11-08): the `top`
class on its card, one card only, outlined so the filled NEW stays the louder badge (on a card that is
both, it sits under NEW). "Most downloaded" is the confirmed people per tool on our own list, among the
cards priced Free; Textback had 1,908 on the day, Trawler 1,035 next. No number goes on the card, so
it never goes stale. `scripts/check_versions.py` checks it before every push and fails when another
free tool has passed the badged one; it reads the counts from the Time Tracker with `TT_API_KEY`,
and without the key it says "skip" rather than failing. Only these two
badges: a third kind of label is where the grid starts to look crowded.

The **texture tool** is not on the hub at all. It had a card, the name was settled and briefly
shipped on it, then the whole card came out on 17 September 2026: the tool moved to the back
burner and a card reading "Soon" still advertises something. It was removed rather than blanked,
and with no HTML comment marking the spot, because a comment would put the name back in the page
source. The markup is in this repo's history, so restoring it is a revert, not a rewrite. Its
finished 900x900 render is already made and staged in the tool's own repo, not here.

Two things still have to be true before that card can come back as a link. The name goes in the
`<h2>` and the `.role` and `.for` lines go back together, because a card that names a tool without
saying what it runs in is a claim waiting to be wrong -- that tool is a Fusion fuse, so it is
Resolve only and a Premiere build is a rewrite rather than a target. And it is the first tool
planned as paid, so its download cannot sit in this repo for the reason at the top of this file:
the file would be publicly readable at a guessable URL.

## Posting to Instagram

`scripts/avp_instagram.py` publishes without a browser. One fact shapes the whole design: **the
Graph API never takes the bytes.** It is handed a public URL and fetches the file itself, so
anything being posted has to be readable by Meta, unauthenticated, at the moment of posting.

Run `whoami` to see which account the stored token posts as and how much of the daily quota is
left, and put `--dry-run` in front of any real post. Every command re-reads the account from the
token and **refuses if it is not `audiovisionproductions`**, because this browser profile is signed
into a personal account too and a post cannot be moved between accounts afterwards.

**Setting it up on a machine (done on this PC 2026-11-03).** The store is
`%USERPROFILE%\.avp\instagram\credentials.json`, outside every repo, and holds a Page token that
does not expire. To rebuild it:

1. The Meta app is **AVP Publishing** (developers.facebook.com/apps, under Anthony's own Facebook
   profile; Development mode is enough). Its App ID and secret are on App settings › Basic; the
   secret is 32 hex characters and shows only after **Show**.
2. In the Graph API Explorer, with Meta App = AVP Publishing and User Token, add `pages_show_list`,
   `instagram_basic`, `instagram_content_publish`, `pages_read_engagement` and `business_management`,
   then Generate Access Token. In the dialog: current Pages only, tick **Audio Vision Productions**
   (318088761388460); current Businesses only, tick **Anthony Gagnon** (the portfolio named after
   him, not Tonydidit). No Instagram screen appears: the account comes through the Page.
3. Run `auth` in **PowerShell**, not Command Prompt, with the values read at prompts so the secret
   stays out of the shell history and out of any chat:
   `$t = Read-Host 'token'; $i = Read-Host 'app id'; $s = Read-Host 'app secret'; py -3 -u "<repo>\scripts\avp_instagram.py" auth --token $t --app-id $i --app-secret $s`.
   The Explorer token lasts about an hour. "Error validating client secret" means the ID was
   accepted and the secret was not (the masked dots, or the other app's secret).
4. `whoami` should print `@audiovisionproductions`, `token: never expires` and the 24-hour quota.
   If `auth` finds no Page, `doctor --token ... --app-id ... --app-secret ...` shows what the token sees.

**That refusal is the whole reason to prefer the script**, and ad 3 (2026-09-21) proved it the hard
way. The credential store was missing, restoring it needed a Meta app secret that was not to hand,
so the reel went up through instagram.com instead. The browser has no such guard, and that profile
was signed in as **`avp.anthony`**, not `audiovisionproductions`: the account picker holds four
saved sessions and switching is one click with no password, but nothing prompts you to. TikTok is
worse, because it stores only one session (`@gtmcutshq`) and offers **no account switcher at all**
in Studio, on tiktok.com, or under Studio > Settings, so reaching the right account means a full log
out and log in. Posting by browser is a fallback, not an equivalent: check the account on screen
before staging and again immediately before the publish click.

**How a browser post gets the file in (Tellybox ad 1, 2026-11-03).** The Chrome extension's upload
takes at most 10 MB per call, and instagram.com's content policy blocks fetching from a local server.
What worked on both instagram.com and TikTok Studio: re-encode the cut to about 60 MB (`-crf 17`,
audio copied, kept in `AVP Tools\<Tool>\Ads\` as `... (upload).mp4`), split it into 9 MB parts, add a
hidden `<input type=file>` to the page, upload the parts into it one call at a time, then join them in
the page (`new File(parts, name)`) and set that file on the site's own input through a `DataTransfer`.
Paste captions with a synthetic paste event and read them back; typing drops characters.

**Images and carousels** stage into `art/ig/<slug>/`, get committed and pushed, and are served from
`raw.githubusercontent.com`. They are small and they stay in the repo. How the staging behaves, since
2026-09-27 (`commit_folder` in the script, shared by `post` and `post-reel --cover`):

- **Only that folder is committed**, whatever else happens to be staged.
- **Only on `main` tracking `origin/main`**; anywhere else it refuses before writing a commit.
- **It never publishes anything else.** A push sends every local commit on main, and main is the live
  site, so if main holds unpushed commits that touch anything outside the post's folder (a launch page
  held back, say), it refuses before committing and names them. Push or move those first. If GitHub's main
  has moved on, it says how far behind this one is and which `git pull` to run.
- **It pushes only when the folder's own commit is not on GitHub yet**, so a retry after a failed
  push still pushes, and a re-run with the images already there pushes nothing.
- **Instagram gets URLs pinned to that commit**, not `/main/` ones: GitHub caches a branch path for
  five minutes, so an image re-staged at the same path could reach Instagram as the old one.
- `post --no-push` commits nothing: it checks the folder is committed, unchanged and on GitHub, and
  says which of the three it is not.

**Reels do not.** An ad render is 65 to 70 MB, and committing one would put it in this repo's
history permanently. Deleting it in a later commit does **not** reclaim anything, because the blob
stays in history and every clone keeps paying for it. So `post-reel` uploads the file as an asset on
the **`ig-staging`** prerelease instead. Release assets live entirely outside git history. The flow
is: upload, create a `REELS` container, poll until Instagram finishes transcoding, publish, then
delete the asset. Instagram keeps its own copy once the container reports `FINISHED`, so the URL is
read exactly once and the original is never needed again.

**A reel's cover is staged like a carousel image, not like the reel.** `post-reel --cover
art/covers/<tool>-ad<N>.jpg` converts the cover to JPEG under `art/ig/<slug>/cover.jpg` (the slug
defaults to the date and the video's name; `--slug` sets it) and goes through the same staging as a
carousel (above), so Instagram gets a URL pinned to the cover's commit as the container's `cover_url`.
The cover goes up before the video, so a failed push never strands 65 MB on the release, and after
publishing the script reads the reel's `thumbnail_url` back to show which cover Instagram used (a
failed read only says so; the reel is already live). The cover stays in the
repo, like any posted image. Release assets were not used for it because they come back as
`application/octet-stream`, still unproven even for video (below). Added 2026-09-27 and tested with
dry runs and simulated runs only: until 2026-11-03 this PC had no Instagram credentials, so the first real post with
`--cover` is also its first live test. Read the `thumbnail_url` line that time.

**Trial reels (the FR and ES cuts) go through the same command with `--trial`** (added 2026-11-16, so
nothing is posted from the phone any more). Meta added `trial_params` to the Content Publishing API on
reel containers: `{"graduation_strategy": "MANUAL"}` or `"SS_PERFORMANCE"`, documented on the
[IG User Media reference](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media.md).
`--trial` alone is MANUAL, which is what the phone's trial toggle did: shown to non-followers only, and
it never reaches followers unless someone graduates it in the app. `--trial auto` lets Instagram share
it with followers if it performs. Cover and caption work exactly as for any reel.

    py -3 -u scripts/avp_instagram.py post-reel "<Dropbox>\AVP Tools\Organic Ads\1 - Ready to post\<Tool> - Organic ad <N> FR - Instagram.mp4" --trial --cover art/covers/<tool>-ad<N>.jpg --caption-file <fr-caption>.txt --dry-run

Drop `--dry-run` to post. What the API does not do: graduate a trial reel, or report whether a published
reel is still a trial (no field for it). A trial reel is not on the grid, so the script's permalink is
the way to find it. ManyChat is unchanged: "next post or reel" does not fire for a trial reel, so keep
the automation STOPPED, post, then attach it to the new reel by hand (tool-launch skill, carousel
section, "Trial reels are the exception"). No emulator or phone app is involved; none was ever set up.
Not yet proven live: the first real `--trial` post is its test, so open the permalink and check it says
trial before treating the route as done.

**`ig-staging` is scratch space, not a release.** Do not delete the tag and do not write release
notes on it. It should normally hold **zero** assets; an asset sitting there means a publish failed
after the upload, and the command prints the `gh release delete-asset` line to clear it. A failure leaves
the file in place, because Instagram may still be reading it. Another try uploads its own copy.

**Where the ads actually live** is Drive, under `AVP Tools\Organic Ads\` (root CLAUDE.md, "Where the files live"), not
this repo. Drive cannot serve the API either: a share link returns an HTML page rather than the
bytes, and the `uc?export=download` form hits a virus-scan interstitial above about 25 MB, so Meta
would fetch HTML and the container would fail.

**The copy in that folder is the one the loudness gate applies to**, since it is the file that
uploads. Resolve does not hand back a compliant render on its own: ad 3 came out at **-13.4 LUFS**
(Instagram cut) and **-13.6** (YouTube/TikTok cut), both over the -14 ceiling, and each needed a
static gain (`-af volume=-1.1dB` and `-0.9dB`, video stream copied) to land at -14.5. Measure every
cut before it goes anywhere, and re-measure the corrected file rather than trusting the arithmetic.

One thing still unproven: GitHub serves release assets as `application/octet-stream` rather than
`video/mp4`. The URL ends in `.mp4` and Meta appears to go by that and by the bytes, but if a
container ever comes back `ERROR` with a healthy-looking file, suspect the content type first.

## Posting to Facebook, Threads and X

Added 2026-11-13: every ad goes to Instagram, YouTube, TikTok, Facebook, Threads and X. The
🔥 cut stays on Instagram (ManyChat runs only there); the other three get the "YouTube TikTok"
link-in-bio cut. Three scripts, each refusing any account but the brand's:

- `scripts/avp_facebook.py post-reel` posts to the Facebook Page with the same Page token as
  `avp_instagram.py` (the AVP Publishing app gained `pages_manage_posts`, `read_insights` and
  `instagram_manage_insights` that day). `--at "YYYY-MM-DD HH:MM"` schedules it on Facebook.
- `scripts/avp_threads.py post` posts to Threads. Its token lives in `%USERPROFILE%\.avp\threads`,
  comes from the app's Threads use case › Settings › User Token Generator (the account is a
  Threads Tester), lasts 60 days and is refreshed by the script after 30.
- `scripts/avp_x.py post` posts to X (@audiovisionprod) with OAuth 1.0a keys from console.x.com
  (developer account "AVP Publishing", pay-per-use credits, $0.015 a post). It **refuses a caption
  with a link**, which X bills at $0.20, and re-encodes masters above 20 Mbit/s to a temp copy.

`scripts/crosspost_queue.py` runs a batch from `Dropbox\AVP Tools\Organic Ads\Cross-post queue.json`:
`schedule-facebook` uploads every future item to Facebook as a scheduled reel, and `run` posts
today's item to Threads and X (the desktop task "Cross-post: today's reel to Threads and X" runs
it daily at 7:30 PM). Both write the post ids into `Organic ads log.csv`.

## Posting the daily ad

Added 2026-12-17, so that "post the daily ad" is all Anthony has to say. The order rules are in the marketing plan
(`Dropbox\AVP Tools\Organic Ads\Marketing plan.md`, "Which ad posts next") and applied by Time Tracker, whose Posts tab shows Ready to post in that
order; `scripts/ad_queue.py` reads the same order from it (2026-12-19). On the cards themselves: **Cut from ad #** (the ad
a new hook or a re-record repeats) and **Post on** (a day it waits for), by Edit or `ad_queue.py set <card>
cutfrom|poston <value>`. What the Posts tab doesn't hold (each card's ad number when its title doesn't give it, its covers,
its YouTube upload, the cover pick) is in `Organic Ads\Posting queue.json`.

**Every day at 9 AM, by itself: the cover task.** Since 2026-12-18 (Anthony: thumbnails for the new ads "once a
day, every day") the laptop's scheduled task "Ads: covers for new Ready ads, onto YouTube for the pick"
(`ads-daily-covers`, runs while the Claude app is open) does steps 1 to 2 below for every card he has dragged to
Ready to post, saves the covers in `Dropbox\AVP Tools\<Tool>\Ads\Covers\<tool>-ad<N>a/b/c.jpg`, and reports what
is waiting for his pick. Do them by hand only when the task has not run.

A card's ad number comes first from the queue file, then from the receipt AVP Dashboard writes when it copies the
approved render (`2 - Finished ads\<card> - ...\Copied to Ready to post.txt`), and only last from a "(ad N" in the
card's title, which can be the Prompter script's number (Trawler cards 61 and 62 said 9 and 10, and were 11 and 12).

Trawler never goes on YouTube, not even private, so its pick is made when the daily ad is shown to Anthony for
approval: he says a, b or c, and `set <card> pick <letter>` records it.

1. `py -3 -u scripts/ad_queue.py status` lists every Ready card with its two cuts, its three covers and its pick.
   Fix what it says is missing: an ad number (`set <card> ad <N>`), a file named off-pattern (`set <card> link
   <file>`), covers not drawn yet (three per ad, house style: "Reel covers" below; `set <card> covers a,b,c` if
   they sit somewhere the script doesn't look).
2. `py -3 -u scripts/ad_queue.py youtube-batch -n 7 --dry-run`, then without `--dry-run`. For each of the next 7
   ads in posting order (not Trawler), it writes the YouTube TikTok cut with covers a, b and c on the front, half a
   second each (`art/covers/cover_frame.py` with three covers), and uploads it **private**, with a placeholder title.
3. Anthony opens each one in the YouTube app and sets its thumbnail to the cover he likes.
4. `py -3 -u scripts/ad_queue.py picks` reads each video's current thumbnail through the API (signed `i9.ytimg.com`
   links, which work while the video is private; the public `i.ytimg.com/vi/<id>/` paths 404 until it is public),
   crops the 9:16 middle of the 1280x720 image, compares it with the three covers, and records the clear match. A
   video with no clear match stays unpicked. Proven 2026-12-17 on Ramper ad 55, where his pick (A) differed by 3.4
   against 19.1 and 19.3 for B and C; an unpicked video reads 30 or more against all three.

Upload the batch a day before its first ad is due: Studio refuses Trim & cut while a fresh upload's claims are
being checked.

**Every day: "post the daily ad".**

1. `py -3 -u scripts/ad_queue.py next` gives the posting order, each card with its day. Take the first card that reads `ready` and
   has no WAIT, or whose WAIT date has come; one that is not ready (no pick yet) is skipped, never posted with a guessed
   cover. If every card left says WAIT, nothing fresh is ready: tell Anthony, and post a repeat early only on his word.
2. The posting itself is unchanged, and the newest "ALL POSTED" row of `Organic ads log.csv` is the live recipe:
   loudness gate, captions, the comment-to-DM automation (time-tracker `/admin/instagram`) switched on first,
   Instagram by `avp_instagram.py post-reel --cover <picked cover>`, Facebook, X, TikTok in TikTok Studio with the
   picked cover and the "Free download" comment, Threads when its checkpoint clears.
3. YouTube: the private video is already up with its thumbnail. In Studio, Trim & cut the first `cover_frames x
   15` frames at 30 fps (45 frames = 00:00 to 01:15 in SS:FF; at 24 fps, 36 frames = 00:00 to 01:12), wait until
   the edit finishes, check the first frame and the length, then set the real title and description and make it
   public. Pin the "Free download" comment.
4. Close it out the same turn: the card to Posted, its Dropbox file request closed, the files moved to `3 -
   Posted\<Tool>\`, the log row filled in.

## Reel covers

Every organic ad gets a drawn cover from `art/covers/covers.py`. **This is the house style from
2026-09-27**, chosen over covers built from the ad's own frames. A cover has three things and nothing
else:

1. **The brand ground**: `#0A0E12` with a house-blue glow behind the object.
2. **One drawn object that says what the tool does.** Chatterbox: a blurred comment section with one
   sharp Chatterbox card in front. Cropduster: a phone with the platform's buttons, the green
   safe-zone box and a caption inside it. Shutterdrag: a skateboard, sharp at the front, smeared
   along its path. Every element has to earn its place; a new tool gets its own hero function.
   **Each ad shows its own subject**, never one subject in variations across a tool's ads (Anthony,
   2026-09-27): an ad about a car gets the car, an ad about a skater the skater. When the ad's subject
   is Anthony's face, the object stands for the look instead.
3. **The headline**, Montserrat 900 at 110px, one phrase in blue, traced to the ad's own words.

What was tried and dropped, so nobody tries it again: **frames from the ad** (every frame carries
burned-in captions and titles, and Anthony does not want his face on them), **small print** such as
an eyebrow line over the headline or BEFORE/AFTER tags (unreadable at grid size, so it was removed),
and **abstract light trails** for Shutterdrag (they read as speed lines; the smear only says "slow
shutter" when something recognisable is making it).

**Judge a cover at grid size, not full size.** The Instagram and TikTok grids crop a 9:16 cover to
its centre 3:4 (y 240 to 1680), and on a phone a tile is about 124px wide. `preview.jpg` shows both
the whole cover with that crop boxed and the tile at that size. The logo sits below the crop on
purpose: it shows only on the full cover.

**This repo is public, so a cover is public the moment it is pushed**, including its headline.
Adding an unreleased tool's cover and committing it announces the tool, exactly as its card in `art/`
would. Prepare it locally and commit on launch day.

**Where a cover can go, checked 2026-09-27:**

| | At posting | On a post already up |
|---|---|---|
| Instagram | `avp_instagram.py post-reel --cover art/covers/<tool>-ad<N>.jpg` (the container's `cover_url`), or the web uploader | the phone app only, from the camera roll (done for the first three, 2026-09-27): instagram.com's Edit has no cover |
| TikTok | the uploader's cover picker (whether it takes an image is still to be confirmed on the next ad; if it will not, `art/covers/cover_frame.py --frames 1` makes the cover the video's first frame, which is TikTok's default cover, as a one-frame flash) | **never**: for 7 days the app and TikTok Studio let you pick a frame and add text, but neither takes an image (the app checked on an iPhone, 2026-09-27) |
| YouTube Shorts | **only as a frame of the video**: the cover-frame method below | only one of its own frames, so the cover cannot reach a Short already up without re-uploading it |

**Never upload a cover image to a YouTube Short.** Fully custom Shorts covers are for Partner
Program channels only, but the API accepts one from any channel. On 2026-09-27 three Shorts given
these covers through the API showed as grey tiles in the app's Shorts tab and in Studio, and had to
be put back on a frame by hand in Studio. `avp_youtube.py` refuses a Short unless `--allow-short`.
A horizontal video (a long-form upload) takes a cover image normally.

**The cover-frame method: how a Short wears the cover anyway.** A frame of the video is allowed as a
Short's thumbnail on any channel, so the cover goes in as frames. Anthony's idea, proven on
2026-09-27 on a private test (`nittzNfuqrM`): the thumbnail stayed the cover after the trim, with
the same image version, and the video played without it on his phone.

**When: as soon as the YouTube cut is final, days before it posts, never on posting day** (Anthony,
2026-09-28, the standing procedure for every organic ad). YouTube's own processing sets the pace and
cannot be hurried. On Pixelito's launch day, ad 2's first upload kept Trim & cut locked ("the claims
are being processed") for over an hour, even with its Claims page already clear. A second upload
unlocked in about 20 minutes, and the saved trim then took more than 15 minutes to apply. So every
ad's YouTube version goes through steps 1 to 4 below as soon as its final is in Drive
(`AVP Tools/<Tool>/Ads/`), and waits private, trimmed and thumbnailed. On posting day only step 5 is
left: switch it to Public in Studio. Or schedule it with `--publish-at` at upload, once the date is
known and at least a day out. If an upload stays locked for an hour, upload it again rather than
waiting, then delete the spare copy by hand in Studio (the token cannot delete).

1. **Put the cover on the front of the YouTube cut** with `art/covers/cover_frame.py`: half a
   second of it, and half a second of silence ahead of the audio. It reads the ad's frame rate, size
   and audio format (the Shutterdrag ads are 24 fps, the Chatterbox ones 30000/1001), checks the frame
   count, prints the loudness for the gate (it does not move: -14.6 and -14.4 in the tests) and the
   frame to trim at:

   ```
   python art/covers/cover_frame.py art/covers/<tool>-ad<N>.jpg "<ad> - YouTube.mp4"
   ```

   It writes `<ad> - YouTube (cover).mp4` next to the video.

2. **Upload it private, or scheduled with `--publish-at`, never public.** Until step 4 the cover
   plays for half a second.
3. **Pick the first frame as the thumbnail in the YouTube phone app** (the Short, then Edit, then
   the thumbnail, then drag to the far left). This step is Anthony's: desktop Studio's "Select from
   video" offers only three frames YouTube chooses, never the first one. **It must come BEFORE the
   trim**, which deletes the cover frames; check in Studio that the thumbnail shows the cover first.
4. **Trim the cover off in Studio**: Editor, then Trim & cut, then zoom the timeline in and drag the
   start handle just past the cover (frame 13 at 24 fps; a frame of the ad is cheaper than a
   sliver of cover). The timeline reads seconds:frames, so at 30 fps the start goes to 00:15 and at
   24 fps to 00:12. The preview must open on the ad. Save and acknowledge. It can apply in a few
   minutes or take much longer; the length drops by half a second. Until then, Studio shows "Video
   editing is in progress" and the player still has the cover. **Judge the new length on the watch
   page** (youtube.com/watch?v=<id>): Studio's own player label and the API round the half second
   up, so Pixelito's ad 1 (50.5 s) still read 0:51 there after the trim had applied, while the watch
   page read 0:50. Pixelito's launch timings: ad 1's saved trim took 1.5 to 2 hours; ad 3 stayed
   locked about 3 hours after upload, then its trim applied within minutes.
   **Make sure Studio is on the AVP channel first** (the shield avatar). In Anthony's Chrome,
   studio.youtube.com with no video in the URL opens the TonyDidIt channel and switches the session
   to it; switch back through the avatar, Switch account, the shield entry under the AVP Google
   account.
5. Check the thumbnail is still the cover, then publish (Visibility > Public in Studio; the token
   has no scope to change it), or let the schedule do it. Pin the `/<slug>/yt/` comment after.

## Where signups come from

A link posted on a platform carries a tag, `?from=tiktok` or `?from=youtube` for example. The tool
page copies it into a hidden `fields[source]` input on its Kit form, and it lands in the
subscriber's **Source** custom field. An untagged visit records the referring site instead, or
`direct`.

The hub has no form on it, so it hands the tag onward two ways, because each covers a gap in the
other:

1. `sessionStorage`, under both `avp_source` and the tool-specific `cropduster_source` the
   generated Cropduster page already reads. Writing both means that page needs no change.
2. The link itself, rewritten to carry `?from=`, which survives a tool page opened in a window that
   does not inherit this tab's session storage.

Keep tags short and lowercase, one per place: `tiktok`, `youtube`, `instagram`, `reddit`.

## The bio link

Every profile's bio points at the hub, never at one tool: `audiovisionproductions.ca/tt` on
TikTok, `/yt` on YouTube, `/ig` on Instagram. Introduced on 2026-09-26. Threads and the Facebook
Page joined on 2026-11-13 as `/threads` and `/facebook` (`?from=threads`, `?from=facebook`), X (@audiovisionprod) as `/x`, and
the LinkedIn company page as `/linkedin`: full words, because `/fb/` is Flipbook's slug.

**Why the bio never points at a tool.** A video keeps being watched for months, and "link in bio"
is only true while the bio still leads to what the video showed. Until this change the bio was
swapped to the newest tool at each launch, which quietly broke every older video's call to action:
someone watching a Cropduster ad after the Shutterdrag launch landed on Shutterdrag. The hub lists
every tool, so every video's call to action stays true for good. A launch adds the new tool's card
to the hub, and nothing in any bio changes.

The hub's look was deliberately left alone when the bio links went in. A featured card for the
newest tool and a line for visitors arriving from a video were built and previewed on 2026-09-26,
then shelved ("not yet"). On 2026-09-27 the lighter version went in instead: the NEW badge on the
newest card (see above), with the grid and the cards otherwise unchanged. If the newest tool ever
needs to stand out more than that, the featured card is the place to start.

**Attribution is unchanged.** The redirect adds `?from=`, and the hub passes it on through
`sessionStorage` and the rewritten card links described above, so a signup still records its
platform. The per-tool short links (`/cd/tt`, `/cb/yt` and the rest) still go straight to one
tool's page. They are for comments and descriptions that name one tool, not for bios.

**A video that promises something specific** ("the overlay is in the link") must say which card to
tap, because the bio now lands on the hub: "link in bio, then Pixelito". The promised file has to
be on that tool's page or in its download, since the hub itself hands nothing over.

## What happens after someone subscribes

Every tool's Kit form is wired the same way. A new tool needs all four pieces, or its funnel leaks
quietly the way Cropduster's did until 2026-09-16:

| | Chatterbox | Cropduster |
|---|---|---|
| Kit form | 9919442 | 9901490 |
| Auto-confirm new subscribers | on | on |
| Tag | `chatterbox` | `cropduster` |
| Welcome sequence | Chatterbox welcome (2895956) | Cropduster welcome (2896045) |
| Launch broadcast | to `cropduster` subscribers | to `chatterbox` subscribers |

**Auto-confirm is on**, so someone is a confirmed subscriber the moment they submit and can be
reached by a broadcast. Kit still sends its confirmation email and that email still carries the
download link, but nothing depends on the click any more, because the thank-you page hands over the
zip itself. Before that, six of seventeen subscribers had given an address and received nothing:
they never clicked, so Kit never delivered and never let them be mailed again.

**The welcome sequence** is four emails, on days 0, 2, 5 and 9. The download; the one feature of
that tool most people miss; the other free tool; then an open question about what to build next.
Emails 1 and 2 are tool-specific. Emails 3 and 4 are the same text in both sequences apart from
which tool they point at, so a new tool means writing two, not four. A Kit rule subscribes people to
the sequence when they subscribe to that tool's form.

**The tag comes from a rule, not from the form.** There are four rules: each tool's form subscribes
people to its welcome sequence, and each also adds that tool's tag. The tag used to ride along with
the website embed, which was enough until Instagram, because ManyChat hits the same form without
it. The first two subscribers in from Instagram landed in a sequence carrying no tag at all.
Every exclusion filter below keys off tags, so one untagged subscriber quietly defeats them all.
Tagging on the rule covers every route in: website, Instagram, API.

**Which Instagram post, though.** On 2026-09-16 the launch carousel had 16 views and the demo reel
had 2,676, so the signups are the reel's, not the carousel's. Kit cannot tell them apart: both
arrive with `source` set to `instagram`, because that is all the link carries. If the two ever need
separating, the `?from=` value is the place to do it.

As of 2026-09-21 that ambiguity covers **four** posts: the launch carousel, and organic ads 1, 2 and
3. All four send people through the same bio link, so `instagram` is at once the tag carrying the
most signups and the least informative one on the list. YouTube and TikTok avoid this only because
`/cb/yt` and `/cb/tt` are separate links and each carries one post at a time.

**Giving a post its own `?from=` value is not the free fix this file used to call it.** The obvious
move is a suffixed value, `instagram-ad3` say, decided before the post goes up. The cost only shows
up in the daily Telegram report: `newBySource` in `time-tracker/src/lib/kit.ts` groups the raw Kit
`source` string with **no normalisation** and prints one bullet per distinct value, so a suffix
appears as a row *separate from* `instagram` and the per-platform total has to be summed by hand.
Ad 3 therefore shipped with a bare `?from=instagram` (2026-09-21): the report answers "which
platform", which is the question actually being asked of it, and per-post attribution is not worth
fragmenting it. Suffix a post only when that post's own numbers matter more than the platform line,
and expect to add the rows up afterwards. The same applies to `youtube` and `tiktok`, which `/cb/yt`
and `/cb/tt` carry.

**Where the twenty subscribers came from**, read with `kit_list.py` on 2026-09-17:

| Source | Confirmed | Unconfirmed |
|---|---|---|
| `instagram` | 5 | 4 |
| `youtube` | 4 | 2 |
| `direct` | 1 | 0 |
| `tiktok` | 0 | 0 |
| untagged or test | 4 | 0 |

**TikTok has produced nothing.** The first organic ad went there on 2026-09-15, the second on
2026-09-17 and the third on 2026-09-21, the bio link is `/cb/tt` and it carries `?from=tiktok`, so
a signup would be attributed correctly if one arrived. None has. Instagram, running the same
footage with a ManyChat keyword in front of it, is the largest single source. That is one
platform's worth of evidence and not a verdict: the Instagram cut asks for a comment and answers
with a DM, while the TikTok cut asks people to go and find a link in a bio, so the gap may be the
call to action rather than the audience. Worth re-reading once ad 3 has run a week.

Sequences are a paid Kit feature (Creator Monthly, from 2026-09-23). `scripts/kit_list.py` in
the Cropduster repo reads the list from the API without a browser, and `scripts/kit_emails.py`
beside it prints the sequences and the broadcast as text for review.

**One welcome sequence per product, one broadcast per launch.** The sequence is the evergreen part:
it runs for anyone who ever downloads that tool, and it is written to still make sense a year later,
so it carries no dates and no version numbers. A launch instead gets a single broadcast, sent once
to the *other* tool's subscribers, and that one can be specific about the day. A new tool therefore
means one new sequence and one new broadcast, never a second sequence aimed at the same people.

Chatterbox is the exception that proves it. Its broadcast was written when the sequences reached
almost nobody, so it was covering a backlog rather than announcing a launch, and it is being retired
unsent for the reason below. A real launch broadcast still earns its place: by the time a third tool
ships, the first two lists will be in their sequences, and no existing sequence mentions a tool that
did not exist when it was written.

> **Superseded 2026-10-03.** The sequences no longer filter on each other's tool tags. Emails 1 and 3 now skip
> anyone holding two or more tools (`multi-tool`), and emails 2 and 4 skip people for whom that tool was not
> their first (`extra-<tool>`); the rules are in the tool-launch skill, 3.3. The two paragraphs below are how it
> started, with two tools.

**Email 3 excludes the tool it is promoting.** Someone who owns both tools should not be pitched
either one, so Chatterbox email 3 excludes the `cropduster` tag and Cropduster email 3 excludes
`chatterbox`. The filter is per email, set with the funnel icon beside *On days* in the sequence
editor, and it does not exist in Kit's v4 API: the sequence email model carries no condition field,
so this can only be set and checked in the browser. The sidebar shows a small funnel on any email
that has one.

**Email 4 is filtered on one side only.** It is the same text in both sequences, so someone in both
would otherwise be asked the same question twice, four days apart. Cropduster's copy excludes
`chatterbox`; Chatterbox's carries no filter. Filtering both would mean a two-tool subscriber is
never asked at all, which is the trap worth remembering when a third tool arrives.

Both sequences went live on 2026-09-16 with all four emails published. Note that publishing does not
enrol anyone retroactively: the Kit rule fires on the subscribe event, so subscribers who arrived
before a sequence was publishable are simply not in it, and adding them is a manual decision.

**A broadcast reaches people a sequence cannot.** "Why the tools live inside your editor" (25953928)
went to all 11 tagged subscribers on 2026-09-16: a plain letter, no links, no images, whose only ask
is a reply, because a reply is the strongest engagement signal a mailbox provider reads. It exists
because publishing the sequences reached almost nobody, for the reason above.

**The backlog gets enrolled, not broadcast at.** As of 2026-09-16, 11 of 13 confirmed subscribers
are in no sequence: they downloaded before their sequence could enrol them, and the rule only fires
on the subscribe event. The plan is to add them by hand rather than mail them a one-off:

| Wave | Who | Sequence | What they get |
|---|---|---|---|
| 1 | 7 cropduster-only | Cropduster welcome | 4 emails, the Chatterbox pitch on day 5 |
| 2 | 3 chatterbox-only | Chatterbox welcome | 4 emails, the Cropduster pitch on day 5 |
| 3 | 1 holding both tags | Chatterbox welcome only | 3 emails, both pitches filtered out |

Which retires "I made a second one" (25949900) rather than sending it. Wave 1's day-5 email is the
same Chatterbox pitch to the same seven people, so doing both would pitch them twice. The broadcast
only ever existed to cover ground the sequence could not; enrolling them covers it better, because
the pitch arrives after three emails that earn it instead of on its own.

The person holding both tags goes into one sequence only. In both, they would get two download
emails on the same day, and nothing here sends more than one email a day to anyone.

This was held until Chatterbox's bugs were fixed: wave 1 sends people to download Chatterbox and
wave 2's second email teaches its highlighter in detail, so neither could go out while the
highlighter did not draw in Premiere. **Chatterbox 1.0.4 (2026-09-16) fixed the editor's whole
report** in both editors. The waves waited on a tester confirming it, because shipping a build and
trusting one are different gates, and the waves are the thing that tells people to go and get it.
That tester (a Mac, Premiere in Spanish) took it through 1.0.5 to 1.0.9; the report on 1.0.9 found
nothing left in Premiere and one Resolve fault, a card that shrank at a lower Timeline Playback
Resolution. **1.0.10 (2026-09-19) fixes it**, confirmed in Resolve on Windows, and the download
here is that build.

**A release can quietly invalidate the sequence copy.** 1.0.4 moved Draw-on, Delay and Easing into
Resolve, where they had been a Premiere-only substitute for keyframing, and replaced the seven
marker-colour presets with a swatch. Chatterbox email 2 described the old behaviour and its
screenshot showed the old panel, so both went wrong the moment the build shipped, and nothing in
Kit would ever have said so. Read the sequence emails against the release notes whenever a tool
ships. The download link survives a version bump; the copy explaining the tool does not, and
neither does a screenshot of its inspector.

**Three places Kit's API answers 200 and does nothing.** Read the result back after every write:

- `content` on a **published** sequence email is dropped silently. Unpublish, write, republish.
  `subject` and `preview_text` update fine either way, which is what makes it easy to miss.
- A broadcast `subscriber_filter` takes only **one** group. Sending `all` and `none` together
  returns 422, so the two-group filter on 25949900 had to be built in the browser. The API reads
  two groups back quite happily; it just will not write them.
- `GET /tags/{id}/subscribers` lags. `GET /subscribers/{id}/tags` is the one to trust: after two
  people were tagged it went on listing the stale count for the rest of the session, which reads
  exactly like a failed write.

## Downloads carry no version

`cropduster/Cropduster.zip` has no version in its name on purpose: the delivery email and every link
ever posted point at one URL forever and always get the current build. Overwrite it with the new
`-Complete.zip` on each release rather than adding a file beside it.

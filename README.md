# avp-landing

The Audio Vision Productions website, served by GitHub Pages at the domain in `CNAME`,
[audiovisionproductions.ca](https://audiovisionproductions.ca). The repo is public, so **everything
here is publicly readable, including the download zips**. That is fine for free tools, where the
email signup is a soft gate. A paid tool cannot be delivered from this repo: its file would sit at a
guessable URL with nothing checking who is asking.

**Pushing to `main` publishes.** There is no build step and no staging site.

## Before you push

Main is the live site, so a push is a release. Two checks first. Nothing is posted and nothing leaves the computer:

    node scripts/check_scripts.js
    py -3 scripts/check_scripts.py

The first runs the pages' own scripts and reads the words, links, versions and fonts on every page. The second runs the
posting scripts on made-up answers. After a tool update, `py -3 scripts/check_versions.py` as well.

**A change to a tool's page is made twice:** here, and in that tool's own `web/` templates. The next build of the tool
writes over the page here, so a repair made only here is gone.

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
| `chatterbox/thanks/index.html` | The page people land on after subscribing. **Generated.** |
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
| The other tools' folders | The same again: `index.html` and `thanks/index.html` **generated** by the tool's own `web/build_landing.py`, the tool's files beside them, and for most of them two short links (`fb` Flipbook, `pb` Paperboy, `tb` Tellybox, `ti` Titulo, `tr` Trawler, `tx` Textback). |
| `favicon.ico` | The small picture in the browser's tab: `art/avp-logo.png` at 16, 32 and 48 pixels. Browsers ask for it by that name, so no page mentions it. |
| `fonts/` | Montserrat's other alphabets (extended Latin, Cyrillic, Vietnamese). A page fetches one only when it uses it. The everyday letters are inside each page, see "The fonts are inside every page" below. |
| `thank-you/index.html` | Where Polar sends a buyer after paying for **any** paid tool. It names no tool, so it can sit in this public repo before a paid tool is announced. It reads `checkout_id` from its URL and points **Get your download** at the relay in the `time-tracker` repo (`DOWNLOAD_ROUTE` in its script), which checks the payment and opens the buyer's Polar download page. It first asks the relay's order route (`ORDER_ROUTE`) what was bought, and says nothing about the payment before the answer is there. A download keeps the **Get your download** button. A licence key is shown on the page with a Copy button and the steps to unlock; the relay sends each product's steps, so the page still names no tool. If the relay cannot read the order (for example a sandbox checkout while Railway is on production), the page says that everything is on the Polar page and that the receipt email links to it (the email holds no key), its button goes straight to Polar's sign-in page, and it asks again every 3 seconds for about a minute. It strips the session token Polar appends from the address bar. Without a `checkout_id` it shows where to find the receipt. Written by hand, here. |
| `visit.js` | Counts one visit to the hub or a tool's page, without a cookie. See "How many visit" below. |
| `404.html` | What GitHub Pages shows for an address that is not there: one line and a link to all the tools. It is shown at any depth, so every link in it starts with `/`. GitHub takes `/Ramper/` and `/ramper/` for two pages, so an address typed with a capital goes on to the small-letter one. |
| `clipping/` | The old clipping-service page, kept after the tools hub took over the root. Nothing links to it; it is reachable only by its URL. |
| `scripts/check_scripts.js`, `scripts/check_scripts.py` | The two checks to run before a push, see "Before you push". |
| `scripts/ad_queue.py` | Which ad posts next, with its covers. See "Posting the daily ad". |
| `scripts/avp_facebook.py`, `avp_threads.py`, `avp_x.py`, `crosspost_queue.py` | The other platforms. See "Posting to Facebook, Threads and X". |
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
the template's own layouts, with the avatar photos in `web/avatars/`. The address its form posts to is
`SUBSCRIBE_ACTION` at the top of that script, as in every tool's.

**The home page's version chips are the opposite case: typed by hand here, and nothing updates them.** A tool
page rebuilt by its repo moves to the new version on its own; its card in `index.html` stays behind until someone
changes it. Missed twice, Paperboy 1.2 (2026-10-19) the second time. So a tool update changes the card in the same
commit as the tool page, and `py -3 scripts/check_versions.py` runs before the push.

**The home page dresses for the season, every year by itself** (Montreal days): a Santa hat and a string of lights from
December 1 to 31 (added 2026-12-24), then a party hat, gold lights and fireworks behind the headline from January 1 to 7
(added 2026-12-31). All of it is in `index.html`: the days in the small script in the head, the drawing under "The
seasons" in the styles, in the header and in the hero. The home page only, and decorations only: its colours stay the house blue.

**Every page with a sign-up form loads `/email-check.js`** (added 2026-10-03). It catches the common address
typos before the form is sent (`gmail.comrm`, `gmial.com`, `hotmial.com`) and offers "Did you mean ...?";
one click fixes and sends, and a second press sends the address as typed. The one address it does not send is
one with no ending (`anna@gmail`), which the server refuses. Real Canadian and French domains (`hotmail.ca`,
`videotron.ca`, `orange.fr`) are on its known list and are never touched. The tag is the last line of each tool's
`web/landing.template.html`, so a rebuild keeps it; a new tool's template copies it.

Since 2026-12-25 it also sends the form itself and opens `/<tool>/thanks/` whatever the server answered, after 4 seconds
at the most. When the browser posted the form, a server that was away, or that refused the form, left the visitor on a
bare error page without the tool. When the form cannot leave at all (no line, or something blocks it), the page stays,
says so and links to `/<tool>/thanks/`, which speaks of an email that would not come. A browser too old for this posts
the form itself; when the server refuses the address, it comes back to `/<tool>/?email=invalid` and the page says so.

**Which editor: every thank-you page loads `/editor.js`** (added 2026-11-04). `email-check.js` keeps the
address that was sent in sessionStorage (`avp_email`); on the thank-you page `editor.js` shows "Which
editor are you on?" with six buttons (After Effects since 2026-12-22) and posts the pick to the time-tracker (`/api/kit/editor`), which
keeps each person's first answer. No stored address (an update link, another tab): no box.
The tag is the last line of each tool's `web/thanks.template.html`, so a new tool's template copies it.
`/editor/` is where the same question's links in welcome email 1 land. On a phone the same script adds one line to the
page's first paragraph (2026-12-25): the files are for a computer, so open that email, or the page itself, there.

**The thank-you page carries the download itself.** An email can land in spam or go to a mistyped
address, and those people gave their address and got nothing. So the page shows a **Download <Tool>**
button, and describes the email as a copy for later rather than the way in. The zip is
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

**Every other clip waits until it is near the screen** (2026-12-24), or a phone loads them all at once. It has a
`poster` and no `src`: its address is in `data-lazy` (`data-src` on Sidekick, Tellybox and Titulo) and the page's
script fills it in. A new clip goes in the same way.

**The hub belongs to no single tool**, so it is written and edited directly here.
Its version chips are typed by hand too, so a tool's release also sets its chip to the exact
version its product page shows (Chatterbox 1.0.1 read "v1.0" on the hub until fixed).

From the fourth card on, the pictures carry `loading="lazy"`: a phone that does not scroll loads three to six of them (the
browser decides) instead of thirteen. A launch puts its card on top, so give the new card no `loading`, and the one that
becomes the fourth gets it.
The countdown that a launch price wore on its card is in the history of `index.html`, before 2026-12-24.

**The newest tool wears a NEW badge**, and only the newest. It is the `new` class on that card's
`<a>`, drawn over the render by CSS, so a launch moves one word: add `new` to the new card and take
it off the old one. Two cards reading NEW means neither is, and a badge left behind ends up on a
tool that is months old.

**The free tool with the most signups wears "★ Most downloaded"** (Anthony, 2026-11-08): the `top`
class on its card, one card only, outlined so the filled NEW stays the louder badge (on a card that is
both, it sits under NEW). "Most downloaded" is the confirmed people per tool on our own list, among the
cards priced Free. No number goes on the card, so it never goes stale. `scripts/check_versions.py` checks it before every push and fails when another
free tool has passed the badged one; it reads the counts from the Time Tracker with `TT_API_KEY`,
and without the key it says "skip" rather than failing. Only these two
badges: a third kind of label is where the grid starts to look crowded.

**A tool that is not out is not on the hub at all,** not even as a card that reads "Soon": it advertises something
nobody can have. This repo is public too, so its name stays out of the page source, the comments and this file until the
day it launches. Its card then goes in whole, with the name in the `<h2>` and the `.role` and `.for` lines: a card that
names a tool without saying what it runs in is a claim waiting to be wrong. A paid tool's download never sits here, for
the reason at the top of this file.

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
the way to find it, and what its comment-to-DM is set up with (time-tracker `/admin/instagram`).
No emulator or phone app is involved; none was ever set up.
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
🔥 cut stays on Instagram (comments are answered with a DM only there); the other three get the "YouTube TikTok"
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
page copies it into the hidden `fields[source]` input of its form, and our list keeps it with the
subscriber. An untagged visit records the referring site instead, or `direct`.

The hub has no form on it, so it hands the tag onward two ways, because each covers a gap in the
other:

1. `sessionStorage`, under both `avp_source` and the tool-specific `cropduster_source` the
   generated Cropduster page already reads. Writing both means that page needs no change.
2. The link itself, rewritten to carry `?from=`, which survives a tool page opened in a window that
   does not inherit this tab's session storage.

Someone who comes from a post straight to one tool, then picks another on the hub, keeps the tag too: the hub also reads
what the first tool's page left in `sessionStorage` (2026-12-25).

**The language goes the same way** (2026-12-28). The message from a French or Spanish Instagram reel links with `?lang=fr` or
`?lang=es`; a tool page's form sends its own address along and the server saves the language as the person's `lang-` tag, so
their emails come in it. A reel for several tools links to the hub, which used to drop it: the hub now puts `lang` on the
cards' links beside `from`, and keeps it in `sessionStorage` as `avp_lang`.

Keep tags short and lowercase, one per place: `tiktok`, `youtube`, `instagram`, `reddit`. Not one per post: the daily
report prints a line for each different tag, so `instagram-ad3` would split Instagram's total.

## How many visit

The downloads never said how many people saw a page: 10 downloads from 20 visitors and 10 from 2,000 looked the same.
Since 2026-12-28 `/visit.js` counts the visits, and AVP Dashboard's Visits view sets them against the downloads.

- **What it sends:** one line to the Time Tracker (`POST /api/visit`), once a tab: the page (`trawler`, or `home` for the
  hub) and the source, the same word the form saves with a signup (above). The server adds one to that day's count and keeps
  nothing else: no address, no browser, no id (time-tracker's README, "Visits to the tools site"). So it counts visits, not
  people, and it needs no consent banner. **No cookie, and it must stay that way:** anything that could tell two visitors
  apart (an id, a cookie, a fingerprint) would need consent first under Quebec's Law 25, and the privacy page would be wrong.
- **Who loads it:** every tool page already loads `/email-check.js`, which brings it along, so no tool's template had to
  change. A page with no form loads it by itself, with `<script src="/visit.js" defer></script>` as its last line: the hub,
  and Sidekick's page (also in Sidekick's own `web/landing.template.html`, or its next build drops it).
- **What it leaves out:** thank-you pages and short links, a preview on this computer, a browser driven by a test, and
  crawlers (the server drops those). Visitors whose ad blocker stops the request are missed, so the real number is a little higher.
- **Your own visits:** open any page once with `?count=off` and that browser is never counted again (`?count=on` undoes it).
  Do it once on each browser and phone you use.
- **The privacy page says what is counted.** Change `visit.js`, the server and `privacy/index.html` together.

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

The list and the emails are our own, in the `time-tracker` repo (its README, "Our own email list"). This site holds the
form, the same on every free tool's page:

- It posts to `/api/mail/subscribe?tool=<slug>` on the Time Tracker, with `email_address`, `fields[source]` (where the
  visitor came from, above), `referrer` and `host`.
- The server keeps the address on that tool's list, sends the download email, and sends the browser on to
  `/<tool>/thanks/`, or back to `/<tool>/?email=invalid`.
- `/email-check.js` does not wait for that answer to open the download page (see above).

**A new free tool needs three things:**

1. Its email texts, marked ready, in time-tracker `src/lib/mail/content/<tool>.ts`. The server refuses the form until then.
2. Its own `SUBSCRIBE_ACTION` at the top of its `web/build_landing.py`.
3. `/email-check.js` on the last line of its `web/landing.template.html`, and `/editor.js` on the last line of its
   `web/thanks.template.html`.

`node scripts/check_scripts.js` reads the last two on every page. The first it cannot see, and **a form the server refuses
looks like one that worked**: the visitor gets the tool, but the address is lost and no email goes out. So sign up once
yourself on launch day, and wait for the email.

**A release can make the email texts wrong without a word.** The download link survives a new version; the lines that
explain the tool do not, and neither does a picture of its panel. Read the tool's emails against the release notes every
time.

## Downloads carry no version

`cropduster/Cropduster.zip` has no version in its name on purpose: the delivery email and every link
ever posted point at one URL forever and always get the current build. Overwrite it with the new
`-Complete.zip` on each release rather than adding a file beside it.

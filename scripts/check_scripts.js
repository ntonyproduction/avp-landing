/* Runs the site's own scripts against a small stand-in page and checks what a visitor gets. At the end, checks of
 * the words and the links on the pages.
 *
 *     node scripts/check_scripts.js
 *
 * Run it before pushing a change to email-check.js, thank-you/ or a tool page. No packages, no browser, and nothing
 * leaves the computer: forms are counted instead of sent, and the relay's answers are written here. Exits 1 and
 * names each check that fails.
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.dirname(__dirname);
const read = (file) => fs.readFileSync(path.join(ROOT, file), "utf8").replace(/\r\n/g, "\n");
let bad = 0;
function check(what, ok, got) {
  if (!ok) bad++;
  console.log(ok ? `ok  ${what}` : `FAIL  ${what}${got === undefined ? "" : `: got ${JSON.stringify(got)}`}`);
}

// As much of a page element as the scripts use.
function element(tag, extra) {
  const on = {};
  const el = {
    tag, on, children: [], attributes: {}, style: {}, text: "", hidden: false,
    addEventListener(type, fn) { (on[type] = on[type] || []).push(fn); },
    fire(type, event) { (on[type] || []).forEach((fn) => fn(event || {})); },
    setAttribute(name, value) { el.attributes[name] = String(value); },
    getAttribute(name) { return name in el.attributes ? el.attributes[name] : null; },
    hasAttribute(name) { return name in el.attributes; },
    removeAttribute(name) { delete el.attributes[name]; },
    appendChild(child) { child.parentNode = el; el.children.push(child); return child; },
    insertBefore(child, before) {
      child.parentNode = el;
      const at = before ? el.children.indexOf(before) : -1;
      el.children.splice(at < 0 ? el.children.length : at, 0, child);
      return child;
    },
    removeChild(child) { el.children.splice(el.children.indexOf(child), 1); child.parentNode = null; return child; },
    scrollIntoView() { el.scrolledTo = true; },
    get nextSibling() { const all = el.parentNode.children; return all[all.indexOf(el) + 1] || null; },
    get textContent() { return el.text + el.children.map((c) => c.textContent).join(""); },
    set textContent(value) { el.children = []; el.text = String(value); },
  };
  return Object.assign(el, extra);
}

/* ---------------- email-check.js: the download form ---------------- */

const SOURCE = read("email-check.js");

// A tool page with its two forms, opened at `address`. With an `answer` (what the server gives back) the browser can
// fetch: page.went is where the visitor is taken, page.wait() lets the time run out, and page.back() is the way back.
function toolPage(address, answer) {
  let now = 1000;
  const page = { sent: [], forms: [], tab: {}, url: new URL("https://example.test" + (address || "/flipbook/")) };
  for (let i = 0; i < 2; i++) {
    const box = element("div"), input = element("input", { value: "" }), button = element("button", { text: "Send the download" });
    const form = box.appendChild(element("form", {
      querySelector: (what) => (what === "button" ? button : input),
      submit() { page.sent.push(input.value); },
    }));
    box.appendChild(element("p", { text: "Unsubscribe from any email." }));
    page.forms.push({ box, form, input, button });
  }
  const store = { setItem: (k, v) => { page.tab[k] = v; }, removeItem: (k) => { delete page.tab[k]; }, getItem: (k) => page.tab[k] || null };
  const FakeDate = { now: () => now };
  const sandbox = {
    document: {
      querySelectorAll: () => page.forms.map((f) => f.form),
      createElement: (tag) => element(tag),
      createTextNode: (text) => element("#text", { text }),
    },
    location: page.url,
    history: { replaceState: (state, title, to) => { page.url.href = new URL(to, page.url).href; } },
    sessionStorage: store, URLSearchParams, Date: FakeDate,
  };
  if (answer) {
    const later = new Map(), shown = [];
    let timers = 0;
    page.went = [];
    page.wait = () => { const due = [...later.values()]; later.clear(); due.forEach((fn) => fn()); };
    page.back = () => shown.forEach((fn) => fn({ persisted: true }));
    Object.assign(sandbox, {
      URL, addEventListener: (type, fn) => shown.push(fn),
      setTimeout: (fn) => { later.set(++timers, fn); return timers; }, clearTimeout: (id) => later.delete(id),
      FormData: function () { return [["email_address", page.forms[0].input.value]]; },
      fetch: (to, o) => { page.sent.push(new URLSearchParams(o.body).get("email_address")); return answer(); },
      location: { search: page.url.search, set href(to) { page.went.push(to); } },
    });
    page.forms.forEach((f) => { f.form.action = "https://server.test/api/mail/subscribe?tool=flipbook"; });
  }
  sandbox.window = sandbox;
  vm.runInNewContext(SOURCE, sandbox);
  page.suggest = sandbox.avpEmailSuggest;
  page.hint = (i) => page.forms[i || 0].box.children.filter((c) => c.className === "email-hint").map((c) => c.textContent).join(" | ");
  page.links = () => page.forms[0].box.children.filter((c) => c.className === "email-hint").flatMap((c) => c.children.filter((x) => x.tag === "button"));
  page.type = (value) => { page.forms[0].input.value = value; page.forms[0].input.fire("input"); };
  page.press = (after) => {
    now += after === undefined ? 5000 : after;
    let stopped = false;
    page.forms[0].form.fire("submit", { preventDefault() { stopped = true; } });
    if (!stopped) page.sent.push(page.forms[0].input.value.trim());
  };
  return page;
}

{
  const { suggest } = toolPage();
  const domain = (d) => suggest("anna@" + d).replace("anna@", "");

  const real = ("gmail.com hotmail.fr yahoo.co.uk videotron.ca hotmail.cl outlook.cl live.cl yahoo.cl hotmail.ch live.no hotmail.no " +
    "hotmail.cz outlook.cz yahoo.ro yahoo.no hotmail.it live.nl outlook.es yahoo.com.br yahoo.com.co foxmail.com email.com mailo.com aim.com aon.com " +
    "ask.com axa.com nike.com love.com line.com mozmail.com yopmail.com myyahoo.com audiovisionproductions.ca").split(" ");
  const flagged = real.filter((d) => domain(d));
  check("real addresses are left alone, whatever the country", !flagged.length, flagged.map((d) => `${d} -> ${domain(d)}`));

  const slips = {
    "gmial.com": "gmail.com", "gmai.com": "gmail.com", "gmaill.com": "gmail.com", "gmail.con": "gmail.com",
    "gmail.comrm": "gmail.com", "gmail.co": "gmail.com", "gmail.cl": "gmail.com", "hotmial.com": "hotmail.com",
    "hotmail.cm": "hotmail.com", "hotmail.comn": "hotmail.com", "outlok.com": "outlook.com", "outlook.co": "outlook.com",
    "yaho.com": "yahoo.com", "yahoo.om": "yahoo.com", "iclod.com": "icloud.com", "live.con": "live.com", "aol.cm": "aol.com",
  };
  const missed = Object.keys(slips).filter((d) => domain(d) !== slips[d]);
  check("the common slips are still caught", !missed.length, missed);
}

{
  const page = toolPage();
  page.type("anna@gmial.com");
  page.press();
  check("a likely slip is asked about before it is sent", !page.sent.length && page.hint() === "Did you mean anna@gmail.com? Or no, send it as typed.", page.hint());
  page.press(200);
  check("a double tap does not send the slip", !page.sent.length && page.hint() !== "", page.sent);
  page.press();
  check("pressing the button again sends the address as typed", page.sent.join() === "anna@gmial.com", page.sent);
}
{
  const page = toolPage();
  page.type("anna@gmial.com");
  page.press();
  page.type("anna@hotmial.com");
  page.press();
  check("changing it to another slip asks again", !page.sent.length && /anna@hotmail\.com/.test(page.hint()), page.hint());
  page.links()[0].fire("click");
  check("the suggestion fixes the address and sends it", page.sent.join() === "anna@hotmail.com" && page.tab.avp_email === "anna@hotmail.com", page.sent);
}
{
  const page = toolPage();
  page.type("anna@gmial.com");
  page.press();
  page.links()[1].fire("click");
  check("\"no, send it as typed\" sends it", page.sent.join() === "anna@gmial.com", page.sent);
}
{
  const page = toolPage();
  page.type("anna@gmail");
  page.press();
  page.press();
  check("an address with no ending is never sent (the server refuses it), and the fix is offered",
    !page.sent.length && page.hint() === "Did you mean anna@gmail.com?", [page.sent, page.hint()]);
  if (page.links().length) page.links()[0].fire("click");
  check("one tap completes it and sends it", page.sent.join() === "anna@gmail.com", page.sent);
}
{
  const page = toolPage();
  page.type("anna@studio");
  page.press();
  page.press();
  check("with an unknown name, it says what is missing", !page.sent.length && /missing its ending/.test(page.hint()), [page.sent, page.hint()]);
  page.type("anna@studio.com");
  check("the line goes away when they fix it", page.hint() === "", page.hint());
  page.press();
  check("and the fixed address is sent on the first press", page.sent.join() === "anna@studio.com", page.sent);
}
{
  const page = toolPage("/flipbook/?email=invalid&from=tiktok");
  check("sent back by the server, the page says so under the first form", /did not go through/.test(page.hint()) && !page.hint(1), [page.hint(), page.hint(1)]);
  check("and scrolls to that form", page.forms[0].form.scrolledTo === true);
  check("a reload does not say it again, and the source tag stays", page.url.search === "?from=tiktok", page.url.search);
  page.type("anna@gmail.com");
  page.press();
  check("the next address goes through", page.sent.join() === "anna@gmail.com" && page.hint() === "", page.sent);
  check("an ordinary visit says nothing", toolPage("/flipbook/?from=tiktok").hint() === "" && toolPage().url.search === "");
}

// The server can be away for a moment, or refuse the form. The visitor still gets the tool, and two quick presses send
// one form. When the form cannot leave at all, the page stays: the download page speaks of an email that would not come.
async function refused() {
  const settled = () => new Promise((done) => setImmediate(done));
  const lost = "That did not go through. Press again, or open the download page.";
  const now = (page) => [page.hint(), page.forms[0].button.textContent, page.went.length, page.sent.length].join(" | ");
  const start = async (answer) => {
    const page = toolPage("/flipbook/", answer);
    page.type("anna@gmail.com");
    page.press();
    page.press(300);
    await settled();
    return page;
  };
  let drop, line = false;
  const server = { answers: () => Promise.resolve({}), "never answers": () => new Promise((done, no) => { drop = no; }) };
  for (const name of Object.keys(server)) {
    const page = await start(server[name]);
    if (name === "never answers") page.wait();
    check(`when the server ${name}, the form is sent once and the download page opens`,
      page.sent.join() === "anna@gmail.com" && page.went.join() === "/flipbook/thanks/", [page.sent, page.went]);
    if (name === "never answers") {
      drop(new Error("the page is changing"));
      await settled();
      check("  and a browser that drops the form as the page changes says nothing", now(page) === " | Sending... | 1 | 1", now(page));
    }
    page.back();
    page.wait();
    check("  and Back shows the page as it was", now(page) === " | Send the download | 1 | 1", now(page));
  }

  let page = await start(() => (line ? Promise.resolve({}) : Promise.reject(new Error("no line"))));
  page.wait();
  check("when the form cannot leave, the page stays and says so, with the download page one tap away",
    now(page) === lost + " | Send the download | 0 | 1" && page.forms[0].box.children[1].children[1].href === "/flipbook/thanks/", now(page));
  line = true;
  page.press();
  check("  and the next press takes that line away and sends it", now(page) === " | Sending... | 0 | 2", now(page));
  await settled();
  check("  and opens the download page", page.went.join() === "/flipbook/thanks/", page.went);

  page = await start(server.answers);
  page.wait();
  check("when an app's browser stays here because the next page does not load, the button comes back", now(page) === lost + " | Send the download | 1 | 1", now(page));

  page = toolPage("/flipbook/", server.answers);
  page.forms[0].form.action = "https://app.kit.com/forms/1/subscriptions";
  page.type("anna@gmail.com");
  page.press();
  await settled();
  check("a form whose address names no tool is posted by the browser, and no page of ours is guessed", !page.went.length && page.sent.join() === "anna@gmail.com", [page.sent, page.went]);
}

/* ---------------- thank-you/: the page a buyer lands on after paying ---------------- */

// Opened with an order whose relay answers are `answers`, in order: an object, or null for a check that gets lost.
function buyerPage(address, answers) {
  const html = read("thank-you/index.html");
  const page = { asked: 0, later: [], ids: {} };
  for (const m of html.matchAll(/<[a-z0-9]+[^>]*\bid="([^"]+)"[^>]*>/g)) page.ids[m[1]] = element("div", { hidden: / hidden\b/.test(m[0]) });
  const sandbox = {
    document: { getElementById: (id) => page.ids[id], createElement: (tag) => element(tag), createTextNode: (text) => element("#text", { text }) },
    location: new URL("https://example.test/thank-you/" + address), history: { replaceState() {} },
    URLSearchParams, AbortController, clearTimeout() {},
    setTimeout: (fn, ms) => { if (ms === 3000) page.later.push(fn); },
    fetch: () => {
      const answer = answers[page.asked++];
      return answer === undefined ? new Promise(() => {}) : answer ? Promise.resolve({ json: () => Promise.resolve(answer) }) : Promise.reject(new Error("lost"));
    },
  };
  // The blocks are the page's top level: whichever is not hidden is what the buyer reads.
  const blocks = [...html.matchAll(/^    <div id="([^"]+)"/gm)].map((m) => m[1]);
  page.shown = () => blocks.filter((id) => !page.ids[id].hidden).join();
  page.answered = () => new Promise((done) => setImmediate(done));
  page.next = () => { page.later.shift()(); return page.answered(); };
  vm.runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1], sandbox);
  return page;
}

async function buyer() {
  const ORDER = "?checkout_id=00000000-0000-4000-8000-000000000000";
  const both = (keys) => ({ state: "paid", kind: "both", product: "A tool", steps: [], keys });

  let page = buyerPage("", []);
  check("without an order, the page asks if they are looking for a download", page.shown() === "lost", page.shown());

  page = buyerPage(ORDER, []);
  const waiting = read("thank-you/index.html").match(/<div id="opening"[^>]*>([\s\S]*?)<\/div>/)[1].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
  check("while the order is looked up, the page is not empty, and does not say it was paid yet",
    page.shown() === "opening" && waiting && !/paid|payment|received|thank/i.test(waiting), [page.shown(), waiting]);

  page = buyerPage(ORDER, [{ state: "paid", kind: "download", product: "A tool" }]);
  await page.answered();
  check("a download shows its button, alone", page.shown() === "paid", page.shown());

  page = buyerPage(ORDER, [{ state: "unpaid" }]);
  await page.answered();
  check("an order that was never paid is not told its payment was received", page.shown() === "lost", page.shown());

  page = buyerPage(ORDER, [{ ...both([]), state: "pending" }, { state: "unpaid" }]);
  await page.answered();
  await page.next();
  check("nor one whose payment is refused while the key is waited for", page.shown() === "lost" && !page.later.length, page.shown());

  page = buyerPage(ORDER, [null]);
  await page.answered();
  check("no answer at all points at the receipt email", page.shown() === "either", page.shown());
  const either = read("thank-you/index.html").match(/<div id="either"[\s\S]*?<div id="lost"/)[0];
  check("  and its button goes to Polar, not to the relay that did not answer",
    either.includes('<a class="btn" href="https://polar.sh/audio-vision-productions/portal">'), either.match(/<a class="btn"[^>]*>/));
  const guessed = either.replace(/<!--[\s\S]*?-->/g, "").replace(/<[^>]+>/g, "").match(/[^.\n]*\b(payment|paid|received)\b[^.\n]*/gi);
  check("  and it does not say the payment was received: without an answer, nobody knows", !guessed, guessed);

  page = buyerPage(ORDER, [null, { state: "unpaid" }]);
  await page.answered();
  await page.next();
  check("  and an answer that comes later, that it was refused, is taken", page.shown() === "lost" && !page.later.length, [page.shown(), page.later.length]);

  page = buyerPage(ORDER, [null, { state: "unknown" }, both([]), null, both(["KEY-1"])]);
  await page.answered();
  while (page.later.length) await page.next();
  check("  and once the relay is back, the key takes its place", page.shown() === "licence" && /KEY-1/.test(page.ids.keys.textContent), [page.shown(), page.asked]);

  page = buyerPage(ORDER, Array(30).fill(null));
  await page.answered();
  while (page.later.length) await page.next();
  check("  a relay that stays away is asked 20 times, no more", page.asked === 20 && page.shown() === "either", [page.asked, page.shown()]);

  for (const [name, lost] of [["a check that gets lost", null], ["a check the relay cannot answer", { state: "unknown" }]]) {
    page = buyerPage(ORDER, [both([]), lost, both(["KEY-1"])]);
    await page.answered();
    await page.next();
    check(`${name} leaves the licence page up`, page.shown() === "licence", page.shown());
    if (page.later.length) await page.next();
    check("and the key still arrives", page.shown() === "licence" && /KEY-1/.test(page.ids.keys.textContent), page.ids.keys.textContent);
  }

  page = buyerPage(ORDER, [both([])].concat(Array(30).fill(null)));
  await page.answered();
  while (page.later.length) await page.next();
  check("after 20 checks, it says the key will be on the Polar page", page.asked === 20 && page.shown() === "licence" && !page.ids["key-late"].hidden, [page.asked, page.shown()]);

  // Polar's receipt email names what was bought and has a button to the Polar page. The key itself is not in it.
  const receipt = read("thank-you/index.html").replace(/<!--[\s\S]*?-->/g, "").replace(/<[^>]+>/g, "").match(/[^.]*receipt email[^.]*/g) || [];
  const wrong = receipt.filter((sentence) => !/\blinks?\b/.test(sentence)).map((sentence) => sentence.trim());
  check("it never says the receipt email holds the key, only that it links to it", receipt.length && !wrong.length, wrong);
}

/* ---------------- tellybox/: the kit's sound previews ---------------- */

// One row of the list, its waveform 200 px wide. `refuse` says whether the phone lets sound start at that moment.
function preview(refuse) {
  const html = read("tellybox/index.html");
  const page = { audio: null, css: html.match(/\.track \.wave\{[^}]*\}/)[0] };
  const played = element("span"), wave = element("span", {
    querySelector: () => played, setPointerCapture() {}, getBoundingClientRect: () => ({ left: 0, width: 200 }),
  });
  const play = element("button", { classList: { toggle(name, on) { play.on_ = on; } } });
  play.setAttribute("data-src", "a.mp3");
  play.setAttribute("aria-label", "Play a");
  element("div", { querySelector: () => wave }).appendChild(play);
  function FakeAudio() {
    page.audio = element("audio", { paused: true, duration: NaN, currentTime: 0 });
    page.audio.pause = () => { page.audio.paused = true; };
    page.audio.play = () => {
      if (refuse && refuse()) return Promise.reject(new Error("NotAllowedError"));
      page.audio.paused = false;
      return Promise.resolve();
    };
    return page.audio;
  }
  const script = html.match(/ {2}\/\/ The kit's previews[\s\S]*?\n {2}\}\)\(\);\n/)[0];
  vm.runInNewContext(script, { document: { querySelectorAll: () => [play], addEventListener() {} }, Audio: FakeAudio, Map });
  page.touch = (type, x, y) => wave.fire(type, { pointerType: "touch", pointerId: 1, clientX: x, clientY: y || 0 });
  page.mouse = (type, x) => wave.fire(type, { pointerType: "mouse", pointerId: 1, clientX: x, clientY: 0 });
  page.playing = () => !page.audio.paused;
  page.place = () => wave.getAttribute("aria-valuenow");
  return page;
}

async function previews() {
  const settled = () => new Promise((done) => setImmediate(done));

  let page = preview();
  check("Tellybox: a finger on a waveform can scroll the page", /touch-action:pan-y/.test(page.css), page.css);
  page.touch("pointerdown", 100, 300);
  page.touch("pointermove", 108, 280);
  page.touch("pointercancel", 108, 280);
  await settled();
  check("a swipe up over it plays nothing", !page.playing() && page.place() === null, page.place());

  page = preview();
  page.touch("pointerdown", 100, 300);
  page.touch("pointerup", 100, 301);
  check("a tap plays from there", page.playing() && page.place() === "50", page.place());

  page = preview();
  page.touch("pointerdown", 20, 300);
  page.touch("pointermove", 60, 304);
  page.touch("pointermove", 150, 304);
  page.touch("pointerup", 150, 304);
  check("a sideways drag still moves through it", page.playing() && page.place() === "75", page.place());

  let down = true;
  page = preview(() => down);
  page.touch("pointerdown", 20, 300);
  page.touch("pointermove", 60, 304);
  await settled();
  down = false;
  page.touch("pointerup", 60, 304);
  check("a phone that keeps quiet until the finger lifts plays then", page.playing() && page.place() === "30", page.place());

  down = true;
  page = preview(() => down);
  page.touch("pointerdown", 100, 300);
  page.touch("pointerup", 100, 300);
  await settled();
  down = false;
  page.touch("click", 100, 300);
  check("and one that waits for the whole tap plays then", page.playing() && page.place() === "50", page.place());

  page = preview();
  page.mouse("pointerdown", 50);
  check("a mouse press plays at once", page.playing() && page.place() === "25", page.place());
  page.mouse("pointermove", 120);
  page.mouse("pointerup", 120);
  page.mouse("pointermove", 10);
  check("and dragging moves through it until it is let go", page.place() === "60", page.place());
}

// The play buttons of two rows, on a line so slow that nothing has loaded yet: a play() is still pending when the next
// row takes the player over, and the browser then refuses it. `refuse`: the file itself cannot be played.
function slowPreviews(refuse) {
  const rows = ["a.mp3", "b.mp3"].map((src) => {
    const wave = element("span", { querySelector: () => element("span") });
    const play = element("button", { classList: { toggle(name, on) { play.lit = on; } } });
    play.setAttribute("data-src", src);
    play.setAttribute("aria-label", "Play " + src);
    element("div", { querySelector: () => wave }).appendChild(play);
    return play;
  });
  let audio, pending = null, src = "";
  function drop() { if (pending) pending(new Error("AbortError")); pending = null; }
  function FakeAudio() {
    audio = element("audio", { paused: true, duration: NaN, currentTime: 0 });
    Object.defineProperty(audio, "src", { get: () => src, set(value) { drop(); src = value; } });
    audio.pause = () => { audio.paused = true; drop(); };
    audio.play = () => {
      audio.paused = false;
      return refuse ? Promise.reject(new Error("NotSupportedError")) : new Promise((done, fail) => { pending = fail; });
    };
    return audio;
  }
  const script = read("tellybox/index.html").match(/ {2}\/\/ The kit's previews[\s\S]*?\n {2}\}\)\(\);\n/)[0];
  vm.runInNewContext(script, { document: { querySelectorAll: () => rows, addEventListener() {} }, Audio: FakeAudio, Map });
  return { rows, playing: () => (audio.paused ? "" : src), lit: () => rows.filter((r) => r.lit).map((r) => r.getAttribute("data-src")).join() };
}

async function slowLine() {
  const settled = () => new Promise((done) => setImmediate(done));

  let page = slowPreviews();
  page.rows[0].fire("click");
  page.rows[1].fire("click");
  await settled();
  check("a second track tapped before the first has loaded plays", page.playing() === "b.mp3" && page.lit() === "b.mp3", [page.playing(), page.lit()]);
  page.rows[1].fire("click");
  await settled();
  check("and a tap on it still stops it", page.playing() === "" && page.lit() === "", [page.playing(), page.lit()]);

  page = slowPreviews(true);
  page.rows[0].fire("click");
  await settled();
  check("a track that cannot be played gets its play button back", page.playing() === "" && page.lit() === "", [page.playing(), page.lit()]);
}

/* ---------------- pixelito/: the before and after picture ---------------- */

// A drag on the picture away from the slider's handle, which an iPhone leaves to the page's script. The picture is
// 200 px wide and the line starts in the middle.
function slider() {
  const html = read("pixelito/index.html");
  const script = html.match(/ {2}\/\/ The before\/after line follows the range input[\s\S]*?\n {2}\}\)\(\);\n/)[0];
  const drag = (pointerType, x, y, mouse) => {
    const input = element("input", { value: "50" });
    const picture = element("figure", { style: { setProperty() {} }, querySelector: () => input, getBoundingClientRect: () => ({ left: 0, width: 200 }) });
    vm.runInNewContext(script, { document: { getElementById: () => picture } });
    picture.fire("pointerdown", { pointerType, pointerId: 2, clientX: 40, clientY: 300 });
    picture.fire("pointermove", { pointerType, pointerId: 2, clientX: 40 + x, clientY: 300 + y });
    if (mouse) picture.fire("pointermove", { pointerType: "mouse", pointerId: 1, clientX: mouse, clientY: 300 });
    return Number(input.value);
  };
  check("Pixelito: a finger that goes sideways on the picture moves the line there", drag("touch", 80, 4) === 60, drag("touch", 80, 4));
  check("  one that goes up scrolls the page instead", drag("touch", 10, -100) === 50 && /--pos:50%; touch-action:pan-y\}/.test(html), drag("touch", 10, -100));
  check("  and a mouse is left to the slider itself", drag("mouse", 80, 4) === 50, drag("mouse", 80, 4));
  check("  also after a finger was there, on a screen that has both", drag("touch", 80, 4, 180) === 60, drag("touch", 80, 4, 180));
}

/* ---------------- the tool pages: clips below the fold ---------------- */

// The page's clips and the script that loads them. `reduced`: the visitor asked for less motion. `old`: a browser with no
// IntersectionObserver.
function clipsPage(html, { reduced, old }) {
  const clips = [...html.matchAll(/<video ([^>]*)>/g)].map((m) => {
    const clip = element("video");
    for (const a of m[1].matchAll(/([a-z-]+)(?:="([^"]*)")?/g)) clip.setAttribute(a[1], a[2] || "");
    return clip;
  }).filter((clip) => clip.hasAttribute("data-lazy"));
  const page = { clips, watched: new Set() };
  const sandbox = { document: { querySelectorAll: () => clips }, matchMedia: () => ({ matches: !!reduced }) };
  sandbox.window = sandbox;
  if (!old) sandbox.IntersectionObserver = function (seen, options) {
    page.margin = options.rootMargin;
    page.meet = (clip, near) => seen([{ target: clip, isIntersecting: near }]);
    return { observe: (clip) => page.watched.add(clip), unobserve: (clip) => page.watched.delete(clip) };
  };
  const script = html.match(/ {2}\/\/ The clips load only when they come near the screen[\s\S]*?\n {2}\}\)\(\);\n/);
  if (script) vm.runInNewContext(script[0], sandbox);
  return page;
}

function clips() {
  const tools = fs.readdirSync(ROOT).filter((tool) => fs.existsSync(path.join(ROOT, tool, "thanks", "index.html")));
  const eager = tools.filter((tool) => /<video [^>]*(?<![a-z-])src=/.test(read(path.join(tool, "index.html"))));
  check("no tool page downloads its clips before anyone scrolls to them", tools.length && !eager.length, [tools.length, eager]);

  const wrong = { early: [], onArrival: [], reduced: [], old: [] };
  const lazy = tools.filter((tool) => /<video [^>]*data-lazy=/.test(read(path.join(tool, "index.html"))));
  for (const tool of lazy) {
    const html = read(path.join(tool, "index.html"));
    const file = (clip) => clip.getAttribute("data-lazy");

    let page = clipsPage(html, {});
    if (page.watched.size !== page.clips.length || page.clips.some((clip) => clip.src)) wrong.early.push(tool);
    for (const clip of page.clips) {
      if (page.meet) page.meet(clip, false);
      const before = clip.src;
      if (page.meet) page.meet(clip, true);
      if (before || clip.src !== file(clip) || page.watched.has(clip) || !clip.hasAttribute("autoplay") || clip.controls) wrong.onArrival.push(tool);
    }

    page = clipsPage(html, { reduced: true });
    // A clip hidden from screen readers is the backdrop of a button of its own (Ramper's walkthrough): no controls.
    if (page.clips.some((clip) => clip.hasAttribute("autoplay") || clip.src || !clip.controls !== clip.hasAttribute("aria-hidden"))) wrong.reduced.push(tool);

    page = clipsPage(html, { old: true });
    if (page.clips.some((clip) => clip.src !== file(clip))) wrong.old.push(tool);
  }
  check("the clips wait for the visitor", lazy.length && !wrong.early.length, [lazy.length, wrong.early]);
  check("each one loads as it comes near, once, and plays by itself", lazy.length && !wrong.onArrival.length, wrong.onArrival);
  check("with reduced motion none of them moves by itself, and each has controls", lazy.length && !wrong.reduced.length, wrong.reduced);
  check("an old browser gets them all at once", lazy.length && !wrong.old.length, wrong.old);
}

// An iPhone in Low Power Mode starts no clip by itself, and draws its own play button only on one with the autoplay
// attribute. A page whose script starts its clips has to offer the way to play them itself.
function refusedClips() {
  const pages = fs.readdirSync(ROOT).filter((tool) => fs.existsSync(path.join(ROOT, tool, "thanks", "index.html")) &&
    /querySelectorAll\("[^"]*video\[data-src\]"\)/.test(read(path.join(tool, "index.html"))));
  const silent = pages.filter((tool) => !/\.name === "NotAllowedError"/.test(read(path.join(tool, "index.html"))));
  check("a clip the phone refuses to start can be played with a tap", pages.length && !silent.length, [pages, silent]);
  check("with reduced motion, Titulo's titles have a button that plays them", /if \(!still\) \{ go\(\); return; \}[\s\S]*?"Play the titles"/.test(read("titulo/index.html")));
  check("  and a tab under Sidekick's clip plays its shot, with controls to stop it", /mark\(start \+ 0\.01\);\n\s*if \(still\) v\.controls = true;\n\s*var p = v\.play\(\)/.test(read("sidekick/index.html")));
}

// Tellybox's clips are up to 11 MB. One that kept loading after it left the screen held up the next.
function passedClips() {
  const script = read("tellybox/index.html").match(/ {2}\/\/ The feature loops:[\s\S]*?\n {2}\}\)\(\);\n/);
  const clip = {
    src: "", paused: true, duration: 10, arrived: 0,
    getAttribute: () => "clips/a.mp4", hasAttribute: () => false, removeAttribute(name) { if (name === "src") this.src = ""; },
    get buffered() { return { length: this.arrived ? 1 : 0, end: () => this.arrived }; },
    load() { this.paused = true; }, play() { this.paused = false; return Promise.resolve(); }, pause() { this.paused = true; },
  };
  let seen;
  const sandbox = { document: { querySelectorAll: () => [clip] }, matchMedia: () => ({ matches: false }),
    IntersectionObserver: function (fn) { seen = fn; return { observe() {} }; } };
  sandbox.window = sandbox;
  vm.runInNewContext(script[0], sandbox);
  const meet = (on, arrived) => { clip.arrived = arrived; seen([{ target: clip, isIntersecting: on }]); return (clip.src ? "loads" : "let go") + (clip.paused ? "" : ", plays"); };
  const seq = [meet(false, 0), meet(true, 0), meet(false, 0), meet(true, 0), meet(false, 4), meet(true, 4), meet(false, 10), meet(true, 10)];
  check("a Tellybox clip scrolled past stops loading, unless it has all arrived, and plays again on the way back",
    seq.join(" / ") === "let go / loads, plays / let go / loads, plays / let go / loads, plays / loads / loads, plays", seq);
}

// With reduced motion, a page can hide the big play button and leave the video its own controls. "hidden" only works on a
// button whose style does not say how it is laid out, unless the page says what hidden means for it.
function playButton() {
  const hides = fs.readdirSync(ROOT).filter((tool) => fs.existsSync(path.join(ROOT, tool, "thanks", "index.html")) &&
    /"\.short \.demo-play"\), function \(b\) \{ b\.hidden = true; \}/.test(read(path.join(tool, "index.html"))));
  const stays = hides.filter((tool) => !/\.demo-play\[hidden\]\{display:none\}/.test(read(path.join(tool, "index.html"))));
  check("with reduced motion, a play button the page puts away is really gone", hides.length && !stays.length, [hides, stays]);
}

/* ---------------- the home page ---------------- */

// The part of the home page's script that starts with this comment, up to the end of its function.
const homeScript = (comment) => read("index.html").match(new RegExp(` {2}// ${comment}[\\s\\S]*?\\n {2}\\}\\)\\(\\);\\n`))[0];

// `kept`: what this tab already holds from the pages before.
function source() {
  const opens = (address, kept) => {
    const card = element("a");
    card.setAttribute("href", "flipbook/");
    vm.runInNewContext(homeScript("Carries the visitor's"), {
      URLSearchParams, location: new URL("https://example.test/" + address), document: { querySelectorAll: () => [card] },
      sessionStorage: { length: Object.keys(kept).length, key: (n) => Object.keys(kept)[n], getItem: (key) => (key in kept ? kept[key] : null), setItem() {} },
    });
    return card.getAttribute("href").replace("flipbook/", "");
  };
  const got = [opens("?from=TikTok", { ramper_source: "x" }), opens("", { avp_email: "a@b.co", ramper_source: "tiktok" }), opens("", { ramper_source: "x", avp_source: "tiktok" }), opens("", { avp_email: "a@b.co" })];
  check("the home page hands on where a visitor came from, also when they landed on a tool page first",
    got.join(" ") === "?from=tiktok ?from=tiktok ?from=tiktok ", got);
  const spoke = [opens("?from=instagram&lang=fr", {}), opens("?lang=ES", {}), opens("", { avp_lang: "fr", avp_source: "instagram" })];
  check("  and the language of the Instagram reel that sent them, so their emails come in it",
    spoke.join(" ") === "?from=instagram&lang=fr ?lang=es ?from=instagram&lang=fr", spoke);
}

// The visit counter (/visit.js). `tab` and `browser` are what the tab and the browser already hold; `from` is the page
// the visitor came from. Returns what was sent to the server.
function visit(address, { tab = {}, browser = {}, from = "", driven = false, early = false } = {}) {
  const sent = [], waiting = [];
  const store = (held) => ({
    get length() { return Object.keys(held).length; }, key: (n) => Object.keys(held)[n],
    getItem: (key) => (key in held ? held[key] : null), setItem: (key, value) => { held[key] = String(value); }, removeItem: (key) => { delete held[key]; },
  });
  const sandbox = {
    URL, URLSearchParams, JSON, location: new URL(address), navigator: { webdriver: driven },
    document: { referrer: from, prerendering: early, addEventListener: (type, fn) => waiting.push(fn) },
    sessionStorage: store(tab), localStorage: store(browser),
    fetch: (to, o) => { sent.push({ to, ...o, body: JSON.parse(o.body) }); return Promise.reject(new Error("the server is away")); },
  };
  sandbox.window = sandbox;
  vm.runInNewContext(read("visit.js"), sandbox);
  sent.opened = () => waiting.forEach((fn) => fn());
  return sent;
}
function visits() {
  const SITE = "https://audiovisionproductions.ca";
  const said = (sent) => sent.map((s) => s.body.page + " " + s.body.source).join(", ");
  const tab = {};
  const first = visit(SITE + "/trawler/?from=TikTok", { tab });
  check("a tool page counts one visit, with the word its form saves as the source",
    said(first) === "trawler tiktok" && /\/api\/visit$/.test(first[0].to) && first[0].method === "POST", first);
  check("  with no cookie sent, no permission asked, and nothing but the page and the source",
    first[0].credentials === "omit" && first[0].mode === "no-cors" && Object.keys(first[0].body).join() === "page,source", first[0]);
  check("  and a reload in the same tab is not a second visit", !visit(SITE + "/trawler/?from=TikTok", { tab }).length);
  check("  while another tool in that tab is", said(visit(SITE + "/ramper/", { tab })) === "ramper direct");
  const got = [
    visit(SITE + "/trawler/", { tab: { trawler_source: "youtube" } }),
    visit(SITE + "/trawler/", { tab: { ramper_source: "youtube" }, from: "https://l.instagram.com/?u=x" }),
    visit(SITE + "/trawler/index.html?utm_source=reddit"),
    visit(SITE + "/", { tab: { ramper_source: "tiktok" } }),
    visit("https://www.audiovisionproductions.ca/?from=instagram&lang=fr"),
    visit(SITE + "/sidekick/", { from: "https://www.google.com/" }),
  ].map(said);
  check("the source is the link's tag, else what the tab kept, else the site they came from, else direct",
    got.join(" | ") === "trawler youtube | trawler instagram.com | trawler reddit | home tiktok | home instagram | sidekick google.com", got);
  const none = {
    "a preview on this computer": visit("http://localhost:8080/trawler/"),
    "a copy on another site": visit("https://audiovisionproductions.ca.example.com/trawler/"),
    "a browser driven by a test": visit(SITE + "/trawler/", { driven: true }),
    "a thank-you page": visit(SITE + "/trawler/thanks/"),
    "a short link": visit(SITE + "/cd/yt/"),
    "an address that is no page name": visit(SITE + "/Trawler/"),
  };
  const counted = Object.keys(none).filter((what) => none[what].length);
  check("not counted: a preview, a copy elsewhere, a test, a thank-you page, a short link", !counted.length, counted);
  const browser = {};
  const off = [visit(SITE + "/?count=off", { browser }), visit(SITE + "/trawler/", { browser }), visit(SITE + "/trawler/?count=on", { browser })].map((s) => s.length);
  check("?count=off keeps this browser out of the count until ?count=on", off.join() === "0,0,1", off);
  const early = visit(SITE + "/trawler/", { early: true });
  const before = early.length;
  early.opened();
  check("a page the browser loaded ahead of time counts when it is opened", before === 0 && early.length === 1, [before, early.length]);

  // Every page that should count loads it: the tool pages through /email-check.js, the others by themselves.
  const head = element("head");
  const sandbox = { document: { head, querySelectorAll: () => [], createElement: (tag) => element(tag) }, location: new URL(SITE + "/flipbook/"), URLSearchParams };
  sandbox.window = sandbox;
  vm.runInNewContext(SOURCE, sandbox);
  check("/email-check.js brings the counter to every tool page", head.children.map((c) => c.tag + " " + c.src).join() === "script /visit.js", head.children.map((c) => c.src));
  const pages = fs.readdirSync(ROOT).filter((dir) => fs.existsSync(path.join(ROOT, dir, "thanks", "index.html")) && fs.existsSync(path.join(ROOT, dir, "index.html")));
  const blind = pages.concat([""]).filter((dir) => !/<script src="\/(visit|email-check)\.js" defer><\/script>/.test(read(path.join(dir, "index.html"))));
  check("the home page and every tool's page load it", pages.length >= 13 && !blind.length, blind);
  check("the privacy page says visits are counted, and that nothing about the visitor is kept",
    /counts visits/.test(read("privacy/index.html")) && /keeps nothing else/.test(read("privacy/index.html")) && !/runs no analytics/.test(read("privacy/index.html")));
}

// The season's hat, lights and fireworks. `american`: a browser that writes every date with the month first, as those of early 2023 do.
function seasons() {
  const season = (when, american) => {
    const page = element("html");
    const Format = function (locale, how) { return new Intl.DateTimeFormat(american ? "en-US" : locale, how); };
    vm.runInNewContext(homeScript("The season switch"), {
      document: { documentElement: page }, Intl: { DateTimeFormat: Format }, Date: function () { return new Date(when); },
    });
    return page.getAttribute("data-season") || "";
  };
  // Montreal's midnight, five hours after Greenwich's in winter
  const days = {
    "2026-12-01T04:59Z": "", "2026-12-01T05:01Z": "christmas", "2026-12-25T12:00Z": "christmas", "2027-01-01T04:59Z": "christmas",
    "2027-01-01T05:01Z": "newyear", "2027-01-08T04:59Z": "newyear", "2027-01-08T05:01Z": "", "2027-07-15T12:00Z": "",
  };
  const wrong = [false, true].flatMap((american) => Object.keys(days).filter((when) => season(when, american) !== days[when]).map((when) => when + (american ? ", month first" : "")));
  check("the home page is dressed for Christmas from December 1 to 31 and for New Year from January 1 to 7, Montreal days, in every browser", !wrong.length, wrong);
}

// The bio links land here. The cards' pictures are 2.5 MB, and most visitors tap one of the first. At a launch the new card
// goes on top without "lazy", so up to six may load at once before this complains.
function pictures() {
  const cards = [...read("index.html").matchAll(/<div class="shot"><img ([^>]*)>/g)].map((m) => m[1]);
  const eager = cards.slice(6).filter((card) => !card.includes('loading="lazy"')).map((card) => card.match(/src="([^"]*)"/)[1]);
  check("the home page fetches the pictures further down only when a visitor gets near them", cards.length > 6 && !eager.length, eager);
}

/* ---------------- the heads: what a shared link, a search result and a screen reader get ---------------- */

function heads() {
  const wrong = { language: [], card: [], picture: [], title: [], listed: [], clip: [] };
  for (const tool of fs.readdirSync(ROOT).filter((name) => fs.existsSync(path.join(ROOT, name, "thanks", "index.html")))) {
    const page = read(path.join(tool, "index.html")), thanks = read(path.join(tool, "thanks", "index.html"));
    for (const [name, html] of [[tool, page], [tool + "/thanks", thanks]]) {
      if (!html.startsWith('<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n')) wrong.language.push(name);
    }
    const meta = (key) => (page.match(new RegExp(`<meta (?:name|property)="${key}" content="([^"]+)">`)) || [])[1];
    // X shows a link as a card only when the page has twitter:card or og:type. "summary" is its card for a square picture.
    if (!["description", "og:title", "og:description", "og:image", "og:url", "twitter:card"].every(meta)) wrong.card.push(tool);
    const picture = (meta("og:image") || "").replace("https://audiovisionproductions.ca/", "");
    if (!picture || !fs.existsSync(path.join(ROOT, picture))) wrong.picture.push(tool);
    if (page.match(/<title>([^<]*)<\/title>/)[1] !== meta("og:title")) wrong.title.push(tool);
    if (!thanks.includes('<meta name="robots" content="noindex">')) wrong.listed.push(tool);
    if (/\.demo \.shell\{[^}]*grid-template-columns:1fr auto/.test(page) &&
      (/\n {2}\.short\{[^}]*width:min\(/.test(page) || /\.demo \.shell[^{}]*\{grid-template-columns:1fr\}/.test(page))) wrong.clip.push(tool);
  }
  check("every tool page and thank-you page starts with its doctype and says it is in English", !wrong.language.length, wrong.language);
  check("every tool page has a picture and a sentence for a shared link", !wrong.card.length, wrong.card);
  check("  and the picture is there", !wrong.picture.length, wrong.picture);
  check("its title says what the tool does", !wrong.title.length, wrong.title);
  check("the download pages stay out of search results", !wrong.listed.length, wrong.listed);
  check("a clip beside its text has a fixed width (a percentage pushes it off its column), and a phone can still shrink it", !wrong.clip.length, wrong.clip);
  // A browser asks for this one file by itself, for every page of the site.
  const icon = fs.existsSync(path.join(ROOT, "favicon.ico")) ? fs.readFileSync(path.join(ROOT, "favicon.ico")) : Buffer.alloc(6);
  const sizes = Array.from({ length: icon.readUInt16LE(4) }, (_, n) => icon[6 + 16 * n]);
  check("the browser's tab shows the logo, in the three sizes it can ask for", sizes.sort().join() === "16,32,48", sizes);
}

// Lines of style that a page built from an older template would lose.
function styles() {
  const pages = fs.readdirSync(ROOT).filter((tool) => fs.existsSync(path.join(ROOT, tool, "thanks", "index.html"))).map((tool) => tool + "/index.html");
  const marked = pages.filter((file) => /\n {2}mark\{/.test(read(file)));
  const lost = marked.filter((file) => !read(file).includes("@media (forced-colors:active){mark{color:CanvasText}}"));
  check("the highlighted words of a headline can be read in a Windows contrast theme", marked.length && !lost.length, [marked, lost]);
  // The headlines and addresses a phone cut off, with large text or the page translated.
  const long = { "chatterbox/index.html": "h1", "paperboy/index.html": "h1", "ramper/index.html": "h1", "tellybox/index.html": "h1", "sidekick/thanks/index.html": 'a[href^="mailto:"]' };
  const cut = Object.keys(long).filter((file) => !read(file).includes(`\n  ${long[file]}{overflow-wrap:anywhere}\n`));
  check("a long word or address breaks on a narrow phone", !cut.length, cut);
  // editor.js puts its question in a box of class "contents". Without a style for it, the question sticks to the text above.
  const asks = pages.map((file) => file.replace("index.html", "thanks/index.html")).filter((file) => read(file).includes('src="/editor.js"'));
  const bare = asks.filter((file) => !/\n {2}\.contents\{[^}]*margin-top:28px;[^}]*border:1px solid/.test(read(file)));
  check("the editor question has its box on every download page", asks.length && !bare.length, bare);
  // Safari 14 does not know aspect-ratio. All that is in these two boxes is absolute, so there they had no height.
  const boxes = { "titulo/index.html": ".title figure", "pixelito/index.html": ".compare" };
  const flat = Object.keys(boxes).filter((file) => !read(file).includes(`\n  @supports not (aspect-ratio:1){${boxes[file]}{height:0; padding-bottom:56.25%}}\n`));
  check("Titulo's titles and Pixelito's comparison have a height in Safari 14", !flat.length, flat);
  // A grid column that may not go under 290 or 300 px is wider than the text on a 320 px phone.
  const wide = ["index.html", ...pages].filter((file) => /class="(grid|controls)"/.test(read(file)) && /\.(grid|controls)\{[^}]*minmax\(\d+px,1fr\)/.test(read(file)));
  check("the home page's cards and the tools' controls fit a 320 px phone", !wide.length, wide);
  // The words beside the clipping page's tallest bar need a page of 768 px. Narrower, they ran out of it.
  const beside = Math.max(0, ...[...read("clipping/index.html").matchAll(/@media\(max-width:(\d+)px\)\{\s*(?:[^{}]*\{[^}]*\}\s*)*?\.seg-tag\{display:none;\}/g)].map((m) => Number(m[1])));
  check("the words beside the clipping page's chart show only where they fit", beside >= 768, beside);
  // Half a rule left behind takes the rule after it down with it.
  const broken = pages.concat(asks, "index.html").filter((file) => [...read(file).matchAll(/<style>([\s\S]*?)<\/style>/g)].some((m) => {
    let open = 0;
    const css = m[1].replace(/\/\*[\s\S]*?\*\/|"[^"]*"|url\([^)]*\)/g, "");
    return [...css].some((c) => (open += c === "{" ? 1 : c === "}" ? -1 : 0) < 0 || (c === ";" && !open)) || open;
  }));
  check("no page has half a rule left in its styles", !broken.length, broken);
}

/* ---------------- the fonts: inside each page, not at Google ---------------- */

// A page that asks Google for its letters is blank until Google answers, and its button jumps when they arrive. A tool page
// built from an older template, or a new page, would bring that back.
function fonts() {
  const pages = {};
  (function look(folder) {
    for (const entry of fs.readdirSync(path.join(ROOT, folder), { withFileTypes: true })) {
      const name = path.posix.join(folder, entry.name);
      if (!entry.isDirectory()) { if (name.endsWith(".html")) pages[name] = read(name); }
      else if (!name.startsWith(".") && !["art", "scripts"].includes(name)) look(name);
    }
  })("");
  const lines = (name) => (pages[name].match(/<style>\n\/\* The page's fonts[^<]*<\/style><script data-fonts>[^<]*<\/script>\n/) || [""])[0];
  const names = Object.keys(pages), ours = lines("index.html");
  const google = names.filter((name) => /fonts\.(googleapis|gstatic)\.com/.test(pages[name]));
  check("no page waits for Google's fonts", !google.length, google);
  const without = names.filter((name) => pages[name].includes("Montserrat") && lines(name) !== ours);
  check("  each has them inside, the same lines on every page", ours && !without.length, without);
  const files = [...ours.matchAll(/url\((\/fonts\/[^)]+)\)/g)].map((m) => m[1]);
  check("  and the other alphabets are in fonts/", files.length && files.every((file) => fs.existsSync(path.join(ROOT, file))), files);
}

/* ---------------- 404.html: what GitHub shows for an address that is not there ---------------- */

function wrongAddress() {
  const html = read("404.html");
  const near = [...html.matchAll(/(?:href|src)="([^"]*)"/g)].map((m) => m[1]).filter((link) => !/^(\/|mailto:)/.test(link));
  check("a wrong address gets a page with a way back, whose links work at any depth", html.includes('<a href="/">') && !near.length, near);
  const goes = (address) => {
    let to = null;
    const location = Object.assign(new URL("https://audiovisionproductions.ca" + address), { replace(where) { to = where; } });
    for (const [, code] of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) vm.runInNewContext(code, { location });
    return to;
  };
  const sent = ["/Ramper/", "/Titulo?from=yt#pro", "/TX/yt/", "/%C3%89t%C3%A9", "//Example.com/", "/ramper/thank"].map(goes);
  check("  and one typed with a capital letter goes on to the small-letter page, once, and never to another website",
    JSON.stringify(sent) === '["/ramper/","/titulo?from=yt#pro","/tx/yt/","/%c3%89t%c3%a9","/example.com/",null]' && !sent.filter(Boolean).some(goes), sent);
}

/* ---------------- prices: what the page says before its script runs ---------------- */

// A launch price ends by itself in a visitor's browser. Whatever reads the page without running its script (a link
// reader, an assistant, the first second on a slow phone) sees the plain HTML, so once the end has passed the ended
// price and its countdown have to go from there too.
function prices() {
  const over = (html) => [...html.matchAll(/data-ends="([^"]+)"/g)].every((m) => Date.parse(m[1]) < Date.now());
  const words = (html) => html.replace(/<style>[\s\S]*?<\/style>|<script>[\s\S]*?<\/script>|<!--[\s\S]*?-->/g, "").replace(/<[^>]+>/g, "");
  for (const tool of ["sidekick", "tellybox", "titulo"]) {
    const html = read(path.join(tool, "index.html"));
    const boxes = [...html.matchAll(/<div class="offers([^"]*)" data-ends=/g)].map((m) => m[1]);
    if (!over(html)) { console.log(`skip  ${tool}: its launch price is still on`); continue; }
    const offers = [...html.matchAll(/data-launch="(\d+)" data-regular="(\d+)"[\s\S]*?<b class="now">\$(\d+)<\/b>/g)];
    check(`${tool}: the page says the regular price once the launch price is over`,
      boxes.length && offers.length === html.split(' data-launch="').length - 1 && boxes.every((css) => / regular\b/.test(css)) && offers.every((o) => o[3] === o[2]) &&
      !words(html).includes("$" + offers[0][1] + " launch"), [boxes, offers.map((o) => o[3])]);
    const left = words(html).match(/[^.]*(launch price|\d+d \d\dh)[^.]*/i);
    check("  with no countdown or launch words left", !left, left && left[0].trim().slice(-120));
  }

  const home = read("index.html");
  const stale = [...home.matchAll(/<p class="price"[^>]*>([\s\S]*?)<\/p>/g)].map((m) => m[1]).filter((p) => /data-ends/.test(p) && over(p));
  check("the home page's cards carry no ended price", !stale.length, stale.map((p) => p.replace(/<[^>]+>/g, "")));
  const reminder = words(read("tellybox/thanks/index.html"));
  check("nor does the old Tellybox reminder page", !/\$19\b/.test(reminder), (reminder.match(/.*\$19.*/) || [""])[0].trim());
}

// Someone on an older editor can buy from the first price box without ever reaching the Specification, so the box
// itself names the version it needs.
function editors() {
  const paid = fs.readdirSync(ROOT).filter((name) => fs.existsSync(path.join(ROOT, name, "thanks", "index.html")) &&
    /<a class="btn buy/.test(read(path.join(name, "index.html"))));
  const silent = paid.filter((tool) => {
    const html = read(path.join(tool, "index.html"));
    const box = html.slice(html.indexOf('<div class="offers'), html.indexOf('<figure class="render">')).replace(/<[^>]+>/g, "");
    return !/Resolve (Studio )?2\d/.test(box);
  });
  check("the first price box says which version of the editor it needs", paid.length && !silent.length, [paid.length, silent]);
}

// Every place a tool page says its own version says the same one.
function versions() {
  const wrong = [];
  for (const tool of fs.readdirSync(ROOT).filter((name) => fs.existsSync(path.join(ROOT, name, "thanks", "index.html")))) {
    const html = read(path.join(tool, "index.html"));
    const chip = (html.match(/<span class="chip">v([\d.]+)<\/span>/) || [])[1];
    for (const m of html.matchAll(new RegExp(`\\b${tool} (\\d+\\.\\d+)`, "gi"))) if (m[1] !== chip) wrong.push(`${m[0]} beside v${chip}`);
  }
  check("each tool page names one version of the tool", !wrong.length, wrong);
}

/* ---------------- the thank-you pages: an installer the computer refuses ---------------- */

// The installers are not signed, so macOS and Windows stop them the first time. A page that says to double-click one
// has to say how to get past that.
function installers() {
  for (const tool of fs.readdirSync(ROOT)) {
    const file = path.join(tool, "thanks", "index.html");
    if (!fs.existsSync(path.join(ROOT, file))) continue;
    const text = read(file).replace(/<!--[\s\S]*?-->/g, "").replace(/<[^>]+>/g, "");
    if (!/install\.(command|cmd)/.test(text)) continue;
    check(`${tool}/thanks: what to do when a Mac blocks the installer`, /click Done, then System Settings &gt; Privacy &amp; Security &gt; Open Anyway/.test(text));
    check(`${tool}/thanks: and when Windows does`, /More info &gt; Run anyway/.test(text));
  }
}

// Three steps whose first wording led people wrong. A page built from an older template would bring it back.
function steps() {
  const says = (file, words) => read(file).replace(/<[^>]+>/g, "").includes(words);
  check("titulo/thanks: in Premiere you type in the Properties panel (2025 has no Essential Graphics panel)",
    says("titulo/thanks/index.html", "Type in the Properties panel.") && !says("titulo/thanks/index.html", "Type in Essential Graphics"));
  check("ramper/thanks: undo is Ramper's own (Resolve's can stop on Ramper's temporary timeline)",
    says("ramper/thanks/index.html", "Ctrl+Z in Ramper takes it back (Cmd+Z on a Mac).") && !says("ramper/thanks/index.html", "Ctrl+Z in Resolve"));
  check("  and Ramper's own page says the same", says("ramper/index.html", "Ctrl+Z in Ramper") && !says("ramper/index.html", "Ctrl+Z in Resolve"));
  check("flipbook: a preset goes on again only after the first one's effects are deleted (two would add up)",
    says("flipbook/index.html", "delete the Flipbook effects from the second part and drag the preset onto it again.") && !says("flipbook/index.html", "second part too"));

  // Said until 2026-12-25, and not what the tool does. A page built again from a tool's older template brings them back.
  const untrue = {
    "pixelito/thanks": ["drop it on a clip with movement in it and press play"],
    "pixelito": ["onto a clip in Resolve or Premiere"],
    "velvox/thanks": ["where to scan"],
    "velvox": ["nine stages, in this order"],
    "ramper/thanks": ["(M in Resolve) and", "Apple silicon &middot;"],
    "ramper": ["how slow your footage can go before it starts to smear"],
    "titulo": ["Type in three boxes", "Type three lines"],
    "textback/thanks": ["Resolve Studio, to place it"],
    "textback": ["58-second tour"],
    "paperboy/thanks": ["Resolve Studio, to place it"],
    "paperboy": ["the clip lands on your timeline with its sound", "<dd>Studio<small>"],
    "sidekick": ["Draw the box and that is exactly what fills the screen"],
    "trawler/thanks": ["to pick your section and press HAUL"],
    "trawler": ["Trawler 1.2, as it opens", "Video arrives as an H.264 MP4", "H.264 video up to the source's quality"],
    "cropduster": ["survives on every handset"],
    "chatterbox": ["The card scales to the frame, so", "position and zoom, or keep"],
    "shutterdrag": ["On a real edit", "any frame rate"],
    "privacy": ["sends our emails and holds the email list", "come from Google Fonts", "until you unsubscribe or ask us to delete it"],
    "data-deletion": ["the editor you told us and which tools you downloaded."],
  };
  const again = [];
  for (const page of Object.keys(untrue)) {
    const raw = read(page + "/index.html"), plain = raw.replace(/<[^>]+>/g, "").replace(/\s+/g, " ");
    for (const words of untrue[page]) if (raw.includes(words) || plain.includes(words)) again.push(`${page}: ${words}`);
  }
  check("no page says again what was put right on it", !again.length, again);
  // The one from the Mac App Store probably never sees an effect that an installer puts outside of it.
  check("  and the page of Tellybox says which Resolve it needs on a Mac", read("tellybox/index.html").includes("Resolve from Blackmagic's website, not from the Mac App Store"));
}

/* ---------------- the thank-you pages: opened on a phone ---------------- */

// The files are for a computer. `file`: whether the page has a download of its own (Tellybox's old one has none).
function phones() {
  const added = (userAgent, maxTouchPoints, file) => {
    let words = "";
    const lede = { insertAdjacentHTML(where, html) { words += html.replace(/<[^>]+>/g, ""); } };
    vm.runInNewContext(read("editor.js"), {
      document: { querySelector: (what) => (what === "main .lede" ? lede : what === "main .get a[download]" && file ? {} : null) },
      navigator: { userAgent, maxTouchPoints }, sessionStorage: { getItem: () => null },
    });
    return words.trim();
  };
  const phone = ["Mozilla/5.0 (Linux; Android 14; Pixel 8)", "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) Instagram", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"].map((ua) => added(ua, 5, true));
  check("on a phone or a tablet, a download page points at the email and at itself, for a computer",
    phone.every((line) => line === "On your phone? Open that email, or this page, on your computer."), phone);
  const computer = [["Mozilla/5.0 (Windows NT 10.0; Win64; x64)", 10], ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", 0]].map(([ua, touch]) => added(ua, touch, true));
  check("  on a computer it says nothing, nor where there is no file", !computer.join("") && !added("Android", 5, false), computer);
}

/* ---------------- the thank-you pages: finding the email ---------------- */

// A free tool emails its download, in French or Spanish to someone who came from a reel in that language ("Ton
// téléchargement de ramper"). So the page names the one word every version of the title has: the tool, in lowercase.
function emails() {
  const free = fs.readdirSync(ROOT).filter((tool) => fs.existsSync(path.join(ROOT, tool, "thanks", "index.html")) &&
    /\/api\/mail\/subscribe/.test(read(path.join(tool, "index.html"))));
  const wrong = free.filter((tool) => !read(path.join(tool, "thanks", "index.html")).includes(`The email has <b>${tool}</b> in its title.`));
  check("the thank-you pages say how to find the email, whatever language it came in", free.length && !wrong.length, [free.length, wrong]);
}

/* ---------------- the tool pages: what each one is wired to ---------------- */

// A page built from an older template, or started from another tool's, can look right while its form, its download or its
// Buy button goes nowhere, or to that other tool.
function wires() {
  const tools = fs.readdirSync(ROOT).filter((name) => fs.existsSync(path.join(ROOT, name, "thanks", "index.html")));
  const there = (link) => {   // spelled the same too: Windows finds a file whatever its capitals, the live site does not
    const file = path.normalize(link.endsWith("/") ? link + "index.html" : link);
    try { return fs.realpathSync.native(path.join(ROOT, file)).endsWith(file); } catch (e) { return false; }
  };
  const forms = [], helpers = [], broken = [], missing = new Set(), checkouts = {};
  for (const tool of tools) {
    const [page, thanks] = [tool, tool + "/thanks"].map((folder) => {
      const html = read(folder + "/index.html").replace(/<!--[\s\S]*?-->/g, "");
      for (const [, code] of html.matchAll(/<script(?![^>]*\b(?:src|type)=)[^>]*>([\s\S]*?)<\/script>/g)) {
        try { new vm.Script(code); } catch (e) { broken.push(`${folder}: ${e.message}`); }
      }
      for (const [, links] of html.matchAll(/\s(?:href|src|srcset|poster|data-src|data-lazy)="(?![a-z]+:|#)([^"]*)"/g)) {
        for (const link of links.split(", ").map((one) => one.replace(/[?# ].*/, ""))) {
          if (!there(link[0] === "/" ? link : `/${folder}/${link}`)) missing.add(`${folder}: ${link}`);
        }
      }
      return html;
    });
    const list = `action="https://time-tracker-production-0a32.up.railway.app/api/mail/subscribe?tool=${tool}"`;
    const signups = [...page.matchAll(/<form\b([^>]*)>([\s\S]*?)<\/form>/g)];
    if (!signups.every(([, tag, inside]) => tag.includes(list) && inside.includes('name="email_address"'))) forms.push(tool);
    if (signups.length && !(page.includes('<script src="/email-check.js"') && thanks.includes('<script src="/editor.js"'))) helpers.push(tool);
    for (const link of new Set(page.match(/https:\/\/buy\.polar\.sh\/\w+/g))) (checkouts[link] = checkouts[link] || []).push(tool);
  }
  check("every form on a tool page sends the address to that tool's own list", tools.length && !forms.length, forms);
  check("  with email-check.js on the page and editor.js on its download page", !helpers.length, helpers);
  check("every script on the tool pages and their download pages can be read", !broken.length, broken);
  check("every file they link to is in the site", !missing.size, [...missing]);
  const shared = Object.values(checkouts).filter((both) => both.length > 1);
  check("no two tools share a checkout", !shared.length, shared);
}

(async () => {
  await refused();
  await buyer();
  await previews();
  await slowLine();
  slider();
  clips();
  refusedClips();
  passedClips();
  playButton();
  source();
  visits();
  seasons();
  pictures();
  heads();
  styles();
  fonts();
  wrongAddress();
  prices();
  editors();
  versions();
  installers();
  steps();
  phones();
  emails();
  wires();
  console.log(bad ? `${bad} failed` : "all good");
  process.exit(bad ? 1 : 0);
})();

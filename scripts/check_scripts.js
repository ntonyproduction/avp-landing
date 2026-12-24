/* Runs the site's own scripts against a small stand-in page and checks what a visitor gets.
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

// A tool page with its two forms, opened at `address`.
function toolPage(address) {
  let now = 1000;
  const page = { sent: [], forms: [], tab: {}, url: new URL("https://example.test" + (address || "/flipbook/")) };
  for (let i = 0; i < 2; i++) {
    const box = element("div"), input = element("input", { value: "" });
    const form = box.appendChild(element("form", {
      querySelector: () => input,
      submit() { page.sent.push(input.value); },
    }));
    box.appendChild(element("p", { text: "Unsubscribe from any email." }));
    page.forms.push({ box, form, input });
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
    "ask.com axa.com nike.com love.com line.com audiovisionproductions.ca").split(" ");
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

console.log(bad ? `${bad} failed` : "all good");
process.exit(bad ? 1 : 0);

/* Counts one visit to this page, without a cookie.
 *
 * The downloads say how many people took a tool, never how many saw its page: 10 downloads from 20 visitors and 10 from
 * 2,000 looked the same. This tells the Time Tracker "one visit to <page>, from <source>" and nothing else. The server
 * adds one to that day's count and keeps no address, no browser and no id (time-tracker, lib/visits.ts), so two
 * visitors cannot be told apart and nobody is followed. A count of visits, then, not of people. No consent banner is
 * needed for it; the privacy page says what is counted. Change the two together.
 *
 * Once a tab: the tab's session storage remembers the page was counted, so a reload is not a second visit. The source
 * is the word the page's form saves with a signup (the link's ?from=, else the site the visitor came from, else
 * "direct"), so visits and downloads line up, source by source.
 *
 * Not counted: a copy of the page anywhere but on the site (a preview on this computer), a browser driven by a test,
 * and a browser that opened any page once with ?count=off (Anthony's own; ?count=on undoes it).
 *
 * The tool pages get it from /email-check.js, which they all load, so no tool's template has to change. A page with no
 * form (the hub, a paid tool's page) loads it itself: <script src="/visit.js" defer>.
 */
(function () {
  var TO = "https://time-tracker-production-0a32.up.railway.app/api/visit";
  if (window.avpVisitCounted) return;
  window.avpVisitCounted = true;
  if (!/^(www\.)?audiovisionproductions\.ca$/.test(location.hostname)) return;
  if (navigator.webdriver) return;

  // "/" is the hub, "/trawler/" a tool's page. A thank-you page or a short link is no visit of its own.
  var path = /^\/(?:([a-z0-9-]{1,30})\/)?(?:index\.html)?$/.exec(location.pathname);
  if (!path) return;
  var page = path[1] || "home";

  var q = new URLSearchParams(location.search);
  try {
    if (q.get("count") === "off") localStorage.setItem("avp_no_count", "1");
    if (q.get("count") === "on") localStorage.removeItem("avp_no_count");
    if (localStorage.getItem("avp_no_count")) return;
  } catch (e) {}

  var seen = "avp_visit_" + page;
  try { if (sessionStorage.getItem(seen)) return; } catch (e) {}

  // The same word the page's own script puts in the form's "source" field.
  var tag = (q.get("from") || q.get("utm_source") || "").toLowerCase().replace(/[^a-z0-9_-]/g, "").slice(0, 40), site = "";
  try {
    if (!tag) tag = sessionStorage.getItem(page === "home" ? "avp_source" : page + "_source") || "";
    for (var i = 0; page === "home" && !tag && i < sessionStorage.length; i++)
      if (/_source$/.test(sessionStorage.key(i))) tag = sessionStorage.getItem(sessionStorage.key(i)) || "";
  } catch (e) {}
  try { site = document.referrer ? new URL(document.referrer).hostname.replace(/^(www|l|m)\./, "") : ""; } catch (e) {}

  function count() {
    try { sessionStorage.setItem(seen, "1"); } catch (e) {}
    var body = JSON.stringify({ page: page, source: tag || site || "direct" });
    // Plain text, no cookies, no answer read: the browser asks the server nothing first, and a server that is away
    // costs the count and nothing the visitor sees.
    try {
      fetch(TO, { method: "POST", body: body, mode: "no-cors", credentials: "omit", keepalive: true }).catch(function () {});
    } catch (e) {}
  }
  // A page the browser loaded ahead of time, in case it is opened: counted when it is.
  if (document.prerendering) document.addEventListener("prerenderingchange", count, { once: true });
  else count();
})();

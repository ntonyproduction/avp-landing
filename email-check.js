/* Catches the common typos in an email address before a tool page's sign-up form is sent.
 *
 * No email reaches a mistyped address, so the download never arrives and the person thinks the
 * page is broken (2026-09-29: an address ending ".comrm" bounced). This only suggests: the first submit
 * of a likely typo shows "Did you mean ...?", one click fixes and sends it, and submitting again sends
 * the address as typed. The one address it stops is one with no ending (anna@gmail): the server refuses those,
 * and sends the browser back to /<tool>/?email=invalid, where the page now says so under the form.
 *
 * It also sends the form, and opens the download page itself (send, below), so the visitor gets the tool even when
 * the server cannot answer.
 * Every page with a sign-up form loads it: <script src="/email-check.js" defer>.
 *
 * It also brings /visit.js with it, which counts the visit (no cookie, nothing about the visitor): every tool page loads
 * this file already, so no tool's template had to change for it.
 */
(function () {
  try {
    var counter = document.createElement("script");
    counter.src = "/visit.js";
    counter.async = true;
    document.head.appendChild(counter);
  } catch (e) {}

  // Real domains, never "corrected". Montreal-heavy list, so the .ca and .fr providers are here too.
  var KNOWN = [
    "gmail.com", "googlemail.com", "hotmail.com", "hotmail.ca", "hotmail.fr", "hotmail.co.uk",
    "outlook.com", "outlook.fr", "live.com", "live.ca", "live.fr", "msn.com",
    "yahoo.com", "yahoo.ca", "yahoo.fr", "yahoo.co.uk", "ymail.com", "rocketmail.com",
    "icloud.com", "me.com", "mac.com", "aol.com", "mail.com", "gmx.com", "gmx.de",
    "protonmail.com", "proton.me", "videotron.ca", "sympatico.ca", "bell.net", "rogers.com",
    "shaw.ca", "telus.net", "orange.fr", "free.fr", "laposte.net", "sfr.fr", "qq.com", "163.com",
    "foxmail.com", "email.com", "mailo.com", "yahoo.com.co", "mozmail.com", "yopmail.com", "myyahoo.com"
  ];
  // Only these are offered as corrections: the big free providers, where a near miss is almost certainly a slip.
  var TARGETS = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "icloud.com", "live.com", "aol.com"];
  var BAD_COM = /\.(con|cmo|comm|coom|vom|xom|ocm|cpm|cim|comrm|comr|come|cm|om|co|c)$/;

  function distance(a, b) {
    var row = [], i, j, prev, tmp;
    for (j = 0; j <= b.length; j++) row[j] = j;
    for (i = 1; i <= a.length; i++) {
      prev = row[0]; row[0] = i;
      for (j = 1; j <= b.length; j++) {
        tmp = row[j];
        row[j] = Math.min(row[j] + 1, row[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
        prev = tmp;
      }
    }
    return row[b.length];
  }

  /* The corrected address, or "" when there is nothing to suggest. */
  function suggest(email) {
    var at = email.lastIndexOf("@");
    if (at < 1) return "";
    var user = email.slice(0, at), domain = email.slice(at + 1).toLowerCase().replace(/\.+$/, "");
    if (!domain || KNOWN.indexOf(domain) >= 0) return "";
    var base = domain.split(".")[0];
    // gmail.con, hotmail.comrm: a provider name with a broken ending. Or with none: anna@gmail.
    for (var i = 0; i < TARGETS.length; i++) {
      var name = TARGETS[i].split(".")[0];
      if (domain === name) return user + "@" + TARGETS[i];
      if ((base === name || distance(base, name) <= 1) && BAD_COM.test(domain)) return user + "@" + TARGETS[i];
    }
    // hotmail.cl, outlook.cz, yahoo.ro: the same providers' own addresses in other countries.
    if (/^(hotmail|outlook|yahoo)\.[a-z]{2}$/.test(domain)) return "";
    // gmial.com, hotmial.com: a near miss on the whole domain. Not for live.com and aol.com, so short that real
    // names (aon.com, nike.com) are as close to them as a slip is.
    var best = "", bestD = 3;
    for (var k = 0; k < TARGETS.length; k++) {
      if (/^(live|aol)\./.test(TARGETS[k])) continue;
      var d = distance(domain, TARGETS[k]);
      if (d > 0 && d < bestD) { best = TARGETS[k]; bestD = d; }
    }
    return best && bestD <= 2 ? user + "@" + best : "";
  }
  window.avpEmailSuggest = suggest;

  function linkButton(text) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = text;
    b.style.cssText = "background:none;border:0;padding:0;font:inherit;color:inherit;text-decoration:underline;cursor:pointer";
    return b;
  }

  /* The address that was sent, for the thank-you page's editor question (editor.js). */
  function remember(email) {
    try { sessionStorage.setItem("avp_email", email.trim()); sessionStorage.removeItem("avp_editor_asked"); } catch (e) {}
  }

  /* Sends the form, then opens the download page whatever the server answered. A browser that posts the form itself is
   * left on a bare error page when the server is away or refuses the form, and never gets to the tool. The page waits 4
   * seconds at the most, and a second press meanwhile does nothing.
   * When the form cannot leave at all (no line, or something blocks it), this page stays and says so: the download page
   * speaks of an email, and none would come. */
  function send(form, say) {
    if (form.sending) return;
    var button = form.querySelector("button"), words = button.textContent, gone = false, page, still;
    function ready() { clearTimeout(still); form.sending = false; button.textContent = words; }
    function stay() {
      var link = document.createElement("a");
      link.href = page;
      link.textContent = "open the download page";
      link.style.color = "inherit";
      ready();
      say(["That did not go through. Press again, or ", link, "."]);
    }
    // An app's own browser can stay on this page when the next one does not load. After 8 seconds the button comes back.
    function open() { if (!gone) { gone = true; location.href = page; still = setTimeout(stay, 8000); } }
    // A browser may drop the form's answer as the page changes. That is no failure.
    function lost() { if (!gone) { gone = true; stay(); } }
    try {
      var tool = new URL(form.action).searchParams.get("tool");
      if (!tool) return form.submit(); // another list's form: which page comes next is that list's to say
      page = "/" + tool + "/thanks/";
      fetch(form.action, { method: "POST", mode: "no-cors", keepalive: true, body: new URLSearchParams(new FormData(form)) }).then(open, lost);
    } catch (e) { return form.submit(); } // a browser too old for this posts it itself, as before
    form.sending = true;
    button.textContent = "Sending...";
    setTimeout(open, 4000);
    // Back from the download page can show this one just as it was left.
    window.addEventListener("pageshow", function (e) { if (e.persisted) ready(); });
  }

  var forms = document.querySelectorAll('form[action*="app.kit.com/forms/"], form[action*="/api/mail/subscribe"]');
  var back = new URLSearchParams(location.search);
  for (var f = 0; f < forms.length; f++) (function (form) {
    var input = form.querySelector('input[name="email_address"]');
    if (!input) return;
    var hint = null, asked = "", askedAt = 0;
    function clear() { if (hint) { hint.parentNode.removeChild(hint); hint = null; } }
    // The line under the form, made of texts and link buttons.
    function say(parts) {
      clear();
      hint = document.createElement("p");
      hint.className = "email-hint";
      hint.setAttribute("role", "alert");
      hint.style.cssText = "margin:10px 0 0;font-size:0.95em";
      parts.forEach(function (part) { hint.appendChild(typeof part === "string" ? document.createTextNode(part) : part); });
      form.parentNode.insertBefore(hint, form.nextSibling);
    }
    input.addEventListener("input", clear);
    form.addEventListener("submit", function (e) {
      var typed = input.value.trim(), fix = suggest(typed);
      var whole = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(typed); // the server's own rule
      remember(typed);
      e.preventDefault();
      // The second press sends it as typed. A double tap is still the first press: nobody has read the line yet.
      if (whole && (!fix || (typed === asked && Date.now() - askedAt > 1000))) { clear(); return send(form, say); }
      if (typed !== asked) { asked = typed; askedAt = Date.now(); }
      if (!fix) return say(["That address is missing its ending, like .com or .ca."]);
      var yes = linkButton(fix), no = linkButton("no, send it as typed");
      yes.addEventListener("click", function () { input.value = fix; remember(fix); clear(); send(form, say); });
      no.addEventListener("click", function () { clear(); send(form, say); });
      say(whole ? ["Did you mean ", yes, "? Or ", no, "."] : ["Did you mean ", yes, "?"]);
    });
    // Sent back by the server, which refused the address. Said once: the mark comes off the page's address, so a
    // reload is a clean page, and anything else in it (?from=) stays.
    if (form === forms[0] && back.get("email") === "invalid") {
      say(["That email address did not go through. Check it and send it again."]);
      form.scrollIntoView({ block: "center" });
      back.delete("email");
      history.replaceState(null, "", location.pathname + (String(back) ? "?" + back : "") + location.hash);
    }
  })(forms[f]);
})();

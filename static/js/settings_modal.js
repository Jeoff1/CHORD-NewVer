/* The Settings modal (UI/UX owner, 29 Nov 2026; templates/includes/settings_modal.html).
 *
 * The sidebar's Settings link opens a large modal over the current page (which stays as it was, unable to
 * scroll). Each settings page is fetched in the background and only its content ([data-settings-content],
 * marked in base.html) is shown on the right: links, GET and POST forms inside it stay in the modal, the
 * server still does every check (CSRF, permissions, validation), and its messages arrive as toasts. A page
 * that isn't a settings page (or anything that fails) opens normally instead.
 *
 * Scrolling (after Discord's): the left list and the right content scroll on their own; the person, the
 * search and the header with the X stay put; opening another setting resets only the right side.
 * Unsaved changes ask first, before switching or closing. Escape closes; Tab stays inside; focus returns
 * to the Settings link. The browser's Back closes it too. Phones: the list first, then a page with Back.
 * Motion: the modal fades and scales in once per opening; switching only cross-fades the content.
 */
(function () {
  "use strict";

  var modal = document.querySelector("[data-settings-modal]");
  if (!modal || !window.fetch || !window.DOMParser) return;

  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var phone = window.matchMedia("(max-width: 767.98px)");
  var nav = modal.querySelector("[data-settings-nav]");
  var links = Array.prototype.slice.call(modal.querySelectorAll("[data-settings-link]"));
  var body = modal.querySelector("[data-settings-body]");
  var scroller = modal.querySelector("[data-settings-scroll]");
  var titleEl = modal.querySelector("[data-settings-title]");
  var eyebrowEl = modal.querySelector("[data-settings-eyebrow]");
  var progress = modal.querySelector("[data-settings-progress]");
  var search = modal.querySelector("[data-settings-search]");
  var none = modal.querySelector("[data-settings-none]");
  // Known by path: ?v=, the time the file changed (VersionedStaticFilesStorage), must not load a script twice.
  function scriptKey(src) { return src.split("?")[0]; }
  var opener = null, currentUrl = null, dirty = false, busy = 0, pushed = false, loadedScripts = {};

  document.querySelectorAll("script[src]").forEach(function (s) { loadedScripts[scriptKey(s.src)] = true; });

  function later(fn, ms) { return window.setTimeout(fn, reduced ? 0 : ms); }
  function sameOrigin(url) { try { return new URL(url, location.href).origin === location.origin; } catch (e) { return false; } }
  function ask(message, title, action) {
    if (window.chordConfirm) return window.chordConfirm(message, { title: title, action: action });
    return Promise.resolve(window.confirm(message));
  }

  /* ---- Opening and closing ---- */
  function lockPage(on) {
    var root = document.documentElement;
    if (on) {
      var gap = window.innerWidth - root.clientWidth;
      root.style.setProperty("--chord-scrollbar-gap", gap + "px");
      root.classList.add("chord-set-lock");
    } else {
      root.classList.remove("chord-set-lock");
      root.style.removeProperty("--chord-scrollbar-gap");
    }
  }
  function open(url, from) {
    opener = from || document.activeElement;
    var offcanvas = document.getElementById("chord-sidebar");
    if (offcanvas && window.bootstrap && window.bootstrap.Offcanvas) {
      var instance = window.bootstrap.Offcanvas.getInstance(offcanvas);
      if (instance) instance.hide();
    }
    modal.hidden = false;
    modal.classList.remove("is-closing");
    modal.classList.add("is-open");
    modal.classList.toggle("is-list", phone.matches);
    lockPage(true);
    if (!pushed) { history.pushState({ chordSettings: true }, ""); pushed = true; }
    (search.value ? search : nav.querySelector("[aria-current]") || nav.querySelector("a") || search).focus({ preventScroll: true });
    if (!currentUrl) load(url || (links[0] && links[0].href), { stayList: phone.matches });
  }
  function finishClose() {
    modal.classList.add("is-closing");
    later(function () {
      modal.hidden = true;
      modal.classList.remove("is-open", "is-closing");
      lockPage(false);
      if (opener && opener.focus) opener.focus({ preventScroll: true });
    }, 200);
  }
  function close() {
    if (modal.hidden) return;
    guard().then(function (ok) {
      if (!ok) return;
      dirty = false;
      if (pushed) { pushed = false; history.back(); }
      finishClose();
    });
  }
  window.addEventListener("popstate", function () {
    if (modal.hidden || !pushed) return;
    pushed = false;
    if (!dirty) { finishClose(); return; }
    // Back with unsaved changes: ask, and stay if they want to.
    history.pushState({ chordSettings: true }, ""); pushed = true;
    close();
  });
  function guard() {
    if (!dirty) return Promise.resolve(true);
    return ask("Your changes on this page haven't been saved.", "Leave without saving?", "Leave");
  }

  /* ---- Loading a page into the right side ---- */
  function markCurrent(url) {
    var path = new URL(url, location.href).pathname, best = null;
    links.forEach(function (a) {
      var p = new URL(a.href).pathname;
      if (path.indexOf(p) === 0 && (!best || p.length > new URL(best.href).pathname.length)) best = a;
    });
    links.forEach(function (a) { if (a === best) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    if (best) {
      eyebrowEl.textContent = best.getAttribute("data-category") + (best.getAttribute("data-group") ? " · " + best.getAttribute("data-group") : "");
      // Bring it into view only if it is hidden; the list otherwise stays where it was.
      var a = best.getBoundingClientRect(), b = nav.getBoundingClientRect();
      if (a.top < b.top || a.bottom > b.bottom) nav.scrollTop += a.top - b.top - b.height / 3;
    }
  }
  function runScripts(root) {
    var queue = Array.prototype.slice.call(root.querySelectorAll("script"));
    function next() {
      var old = queue.shift();
      if (!old) { document.dispatchEvent(new CustomEvent("chord:content", { detail: { root: root } })); return; }
      var src = old.src;
      if (src && loadedScripts[scriptKey(src)]) { old.remove(); next(); return; }
      var s = document.createElement("script");
      Array.prototype.forEach.call(old.attributes, function (attr) { if (attr.name !== "defer") s.setAttribute(attr.name, attr.value); });
      if (src) { loadedScripts[scriptKey(src)] = true; s.async = false; s.onload = s.onerror = next; }
      else s.textContent = old.textContent;
      old.replaceWith(s);
      if (!src) next();
    }
    next();
  }
  function addHeadAssets(doc) {
    doc.querySelectorAll('head link[rel="stylesheet"]').forEach(function (link) {
      if (!document.querySelector('link[rel="stylesheet"][href="' + link.getAttribute("href") + '"]')) document.head.appendChild(link.cloneNode(true));
    });
    doc.querySelectorAll("head script[src]").forEach(function (s) {
      if (loadedScripts[scriptKey(s.src)]) return;
      loadedScripts[scriptKey(s.src)] = true;
      var copy = document.createElement("script");
      copy.src = s.src;
      document.head.appendChild(copy);
    });
  }
  function show(doc, url, options) {
    var content = doc.querySelector("[data-settings-content]");
    if (!content) return false;
    addHeadAssets(doc);
    if (window.chordShowMessages) window.chordShowMessages(doc.querySelector("[data-chord-msgs]"));
    var eyebrow = content.querySelector(".chord-eyebrow");
    if (eyebrow) eyebrow.remove();
    var heading = content.querySelector("h2, h1");
    titleEl.textContent = heading ? heading.textContent.trim() : "Settings";
    if (heading) heading.remove();
    body.classList.remove("is-in");
    body.innerHTML = content.innerHTML;
    void body.offsetWidth;
    body.classList.add("is-in");
    currentUrl = url;
    dirty = false;
    markCurrent(url);
    if (!options.keepScroll) scroller.scrollTop = 0;
    if (window.htmx) window.htmx.process(body);
    runScripts(body);
    if (!options.stayList) modal.classList.remove("is-list");
    return true;
  }
  function start() { busy += 1; progress.classList.add("is-on"); body.setAttribute("aria-busy", "true"); }
  function stop() { busy = Math.max(0, busy - 1); if (!busy) { progress.classList.remove("is-on"); body.removeAttribute("aria-busy"); } }
  function load(url, options, init) {
    options = options || {};
    if (!sameOrigin(url)) { location.href = url; return Promise.resolve(); }
    start();
    var request = Object.assign({ credentials: "same-origin", headers: { Accept: "text/html", "X-Requested-With": "XMLHttpRequest" } }, init || {});
    return fetch(url, request).then(function (response) {
      var type = response.headers.get("Content-Type") || "";
      if (type.indexOf("text/html") === -1) { location.href = response.url; return; }
      return response.text().then(function (html) {
        var doc = new DOMParser().parseFromString(html, "text/html");
        if (!show(doc, response.url, options)) {
          // Not a settings page: open it as a normal page.
          dirty = false;
          location.href = response.url;
        }
      });
    }).catch(function () {
      if (request.method && request.method !== "GET") {
        var note = document.createElement("div");
        note.innerHTML = '<div class="chord-msg chord-msg--danger" role="alert"><span class="chord-msg__icon" aria-hidden="true">!</span><p class="chord-msg__text"></p><button type="button" class="chord-msg__close" data-msg-close aria-label="Dismiss" hidden>×</button></div>';
        note.querySelector(".chord-msg__text").textContent = "That couldn't be saved. Check your connection and try again.";
        if (window.chordShowMessages) window.chordShowMessages(note);
      } else {
        location.href = url;
      }
    }).then(stop, stop);
  }
  function go(url) {
    if (url === currentUrl && !phone.matches) return;
    guard().then(function (ok) { if (ok) load(url, { keepNav: true }); });
  }

  /* ---- The left list ---- */
  nav.addEventListener("click", function (event) {
    var a = event.target.closest("[data-settings-link]");
    if (!a || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    if (phone.matches && a.href === currentUrl) { modal.classList.remove("is-list"); return; }
    go(a.href);
  });
  search.addEventListener("input", function () {
    var q = search.value.trim().toLowerCase(), any = false;
    modal.querySelectorAll("[data-settings-group]").forEach(function (group) {
      var shown = 0;
      var catText = group.querySelector(".chord-set__cat").textContent.toLowerCase();
      group.querySelectorAll("li").forEach(function (li) {
        var link = li.querySelector("a");
        if (!link) { li.hidden = !!q; return; }
        var match = !q || link.textContent.toLowerCase().indexOf(q) !== -1 || catText.indexOf(q) !== -1 || (link.getAttribute("data-group") || "").toLowerCase().indexOf(q) !== -1;
        li.hidden = !match;
        if (match) shown += 1;
      });
      group.hidden = !shown;
      if (shown) any = true;
    });
    none.hidden = any;
  });
  search.addEventListener("keydown", function (event) {
    if (event.key !== "Enter") return;
    event.preventDefault();
    var first = links.filter(function (a) { return !a.closest("li").hidden; })[0];
    if (first) go(first.href);
  });

  /* ---- Inside the content: links and forms stay in the modal ---- */
  body.addEventListener("click", function (event) {
    var a = event.target.closest("a[href]");
    if (!a || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.button) return;
    if (a.target || a.hasAttribute("download") || a.hasAttribute("data-confirm") || a.getAttribute("href").charAt(0) === "#") return;
    if (!sameOrigin(a.href)) return;
    event.preventDefault();
    guard().then(function (ok) { if (ok) load(a.href, {}); });
  });
  body.addEventListener("submit", function (event) {
    var form = event.target;
    if (event.defaultPrevented || form.target || form.hasAttribute("hx-post") || form.hasAttribute("hx-get")) return;
    var submitter = event.submitter;
    var asking = (submitter && submitter.hasAttribute("data-confirm")) || form.hasAttribute("data-confirm");
    if (asking && !form._confirmed) return; // components.js asks first, then sends it again.
    var action = new URL(form.getAttribute("action") || currentUrl, currentUrl);
    if (!sameOrigin(action.href)) return;
    event.preventDefault();
    var method = (form.getAttribute("method") || "get").toUpperCase();
    var data;
    try { data = new FormData(form, submitter); } catch (e) { data = new FormData(form); if (submitter && submitter.name) data.append(submitter.name, submitter.value); }
    if (submitter && submitter.classList.contains("btn")) { submitter.classList.add("is-busy"); submitter.setAttribute("aria-busy", "true"); }
    form._confirmed = false;
    if (method === "GET") {
      action.search = new URLSearchParams(data).toString();
      load(action.href, {});
    } else {
      dirty = false;
      load(action.href, { keepScroll: false }, { method: "POST", body: data });
    }
  });
  function noteChange(event) {
    var form = event.target.form || event.target.closest && event.target.closest("form");
    // Forms that save themselves (htmx switches) leave nothing unsaved.
    if (form && !form.hasAttribute("hx-post") && (form.getAttribute("method") || "get").toLowerCase() === "post") dirty = true;
  }
  body.addEventListener("input", noteChange);
  body.addEventListener("change", noteChange);

  /* ---- Header, keys, focus ---- */
  modal.querySelectorAll("[data-settings-close]").forEach(function (b) { b.addEventListener("click", close); });
  modal.querySelector("[data-settings-back]").addEventListener("click", function () {
    guard().then(function (ok) { if (ok) { dirty = false; modal.classList.add("is-list"); } });
  });
  function nestedOpen() { return document.querySelector("dialog[open], .modal.show") || document.querySelector(".chord-set .dropdown-menu.show"); }
  document.addEventListener("keydown", function (event) {
    if (modal.hidden) return;
    if (event.key === "Escape" && !nestedOpen()) {
      if (event.target === search && search.value) { search.value = ""; search.dispatchEvent(new Event("input")); return; }
      event.preventDefault();
      close();
      return;
    }
    if (event.key !== "Tab" || nestedOpen()) return;
    var items = Array.prototype.filter.call(
      modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'),
      function (el) { return el.offsetParent !== null; }
    );
    if (!items.length) return;
    var first = items[0], last = items[items.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    else if (!modal.contains(document.activeElement)) { event.preventDefault(); first.focus(); }
  });

  /* ---- The sidebar's Settings link opens it ---- */
  document.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-settings-open]");
    if (!trigger || event.ctrlKey || event.metaKey || event.shiftKey || event.button) return;
    event.preventDefault();
    open(trigger.href, trigger);
  });
  window.chordOpenSettings = function (url) { open(url); };
  phone.addEventListener("change", function () { if (!phone.matches) modal.classList.remove("is-list"); });
})();

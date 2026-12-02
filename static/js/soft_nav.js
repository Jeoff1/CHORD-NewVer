/* One page, many sections (UI/UX v5): tabs, filters, searches, pagination, calendar months and planning
 * steps change only the part of the page they belong to, not the whole screen.
 *
 * A page marks the part that changes: <div data-soft-region="NAME" data-soft-paths="/a/ /b/" ...>.
 * A link or GET form inside it (or inside an element with data-soft-nav="NAME", such as tabs kept
 * outside it) whose address is one of data-soft-paths (by default the page's own path) is fetched in
 * the background; the same region of the answer replaces this one. Elements with an id and
 * data-soft-sync (tabs, counts) are brought up to date in place, so the active tab's colour moves
 * smoothly. Everything else (sidebar, header, page title and buttons) stays as it is.
 * - History: data-soft-history="keep" keeps the address the person arrived at (the Bookings page: one
 *   address for its tabs); otherwise the address follows (a filter's query, a planning step's own
 *   page), so it can be shared and reloaded. Back and Forward bring each section back either way.
 * - A newer click cancels an older request, so a slow answer never replaces a newer choice. The
 *   region dims only while a request is actually running (after 120 ms).
 * - The server answers as for any page (same views, permissions and checks); if the answer has no such
 *   region, or anything fails, the browser simply opens the page. Without JavaScript every link and
 *   form works as a normal page.
 * window.chordSoftRefresh() reloads the current section in place (after a pop-up saves).
 */
(function () {
  "use strict";
  if (!window.fetch || !window.DOMParser || !window.history || !history.pushState) return;

  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Known by path: ?v=, the time the file changed (VersionedStaticFilesStorage), must not load a script twice.
  function scriptKey(src) { return src.split("?")[0]; }
  var loadedScripts = {};
  document.querySelectorAll("script[src]").forEach(function (s) { loadedScripts[scriptKey(s.src)] = true; });
  var controller = null, sequence = 0, posting = false, dirty = false;

  function regionNamed(name) { return document.querySelector('[data-soft-region="' + name + '"]'); }
  function firstRegion() { return document.querySelector("[data-soft-region]"); }

  function sourceOf(region) { return region.getAttribute("data-soft-url") || location.href; }

  function allowedPaths(region) {
    var paths = (region.getAttribute("data-soft-paths") || "").split(/\s+/).filter(Boolean);
    if (!paths.length) paths = [new URL(sourceOf(region), location.href).pathname];
    return paths;
  }

  function softTarget(el) {
    var region = el.closest("[data-soft-region]");
    if (region) return region.getAttribute("data-soft-region");
    var nav = el.closest("[data-soft-nav]");
    return nav ? nav.getAttribute("data-soft-nav") : null;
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

  /* Scripts in the new content run once each; an inline script waiting for DOMContentLoaded (which has
   * already happened) runs straight away. Then "chord:content" lets widgets set up the new content. */
  function runScripts(root) {
    var queue = Array.prototype.slice.call(root.querySelectorAll("script"));
    function next() {
      var old = queue.shift();
      if (!old) {
        document.dispatchEvent(new CustomEvent("chord:content", { detail: { root: root } }));
        root.dispatchEvent(new CustomEvent("htmx:afterSwap", { bubbles: true, detail: { soft: true } }));
        return;
      }
      if (old.src && loadedScripts[scriptKey(old.src)]) { old.remove(); next(); return; }
      var s = document.createElement("script");
      Array.prototype.forEach.call(old.attributes, function (attr) { if (attr.name !== "defer") s.setAttribute(attr.name, attr.value); });
      if (old.src) {
        loadedScripts[scriptKey(old.src)] = true;
        s.async = false;
        s.onload = s.onerror = next;
        old.replaceWith(s);
        return;
      }
      s.textContent = old.textContent;
      var add = document.addEventListener;
      document.addEventListener = function (type, fn, options) {
        if (type === "DOMContentLoaded") { window.setTimeout(fn, 0); return; }
        return add.call(document, type, fn, options);
      };
      try { old.replaceWith(s); } finally { document.addEventListener = add; }
      next();
    }
    next();
  }

  /* Tabs and counts: the same links get the new aria-current and text in place (so the colour change
   * animates); anything else that differs is replaced. */
  function sync(doc) {
    document.querySelectorAll("[data-soft-sync][id]").forEach(function (here) {
      var there = doc.getElementById(here.id);
      if (!there) return;
      var a = here.querySelectorAll("a[href]"), b = there.querySelectorAll("a[href]");
      var same = a.length && a.length === b.length && Array.prototype.every.call(a, function (link, i) { return link.getAttribute("href") === b[i].getAttribute("href"); });
      if (!same) { here.replaceWith(document.importNode(there, true)); return; }
      Array.prototype.forEach.call(a, function (link, i) {
        var current = b[i].getAttribute("aria-current");
        if (current) link.setAttribute("aria-current", current); else link.removeAttribute("aria-current");
        if (link.innerHTML !== b[i].innerHTML) link.innerHTML = b[i].innerHTML;
      });
    });
  }

  function keepInView(region) {
    var header = document.querySelector(".chord-hd");
    var offset = (header ? header.getBoundingClientRect().height : 0) + 12;
    var top = region.getBoundingClientRect().top;
    if (top < offset) window.scrollBy({ top: top - offset, behavior: reduced ? "auto" : "smooth" });
  }

  /* Puts the server's version of the region in place, with its tabs, title, messages and scripts. */
  function render(region, fresh, doc, url, options) {
    dirty = false;
    document.documentElement.classList.add("chord-seen"); // no entrance animations replayed
    addHeadAssets(doc);
    if (window.chordShowMessages) window.chordShowMessages(doc.querySelector("[data-chord-msgs]"));
    region.innerHTML = fresh.innerHTML;
    ["data-soft-paths", "data-soft-history"].forEach(function (attr) {
      if (fresh.hasAttribute(attr)) region.setAttribute(attr, fresh.getAttribute(attr));
    });
    region.setAttribute("data-soft-url", url);
    sync(doc);
    if (doc.title) document.title = doc.title;
    if (window.htmx) window.htmx.process(region);
    runScripts(region);
    if (!reduced && !options.quiet) {
      region.classList.remove("is-swapped");
      void region.offsetWidth;
      region.classList.add("is-swapped");
    }
  }

  /* Loads url into the region called name. how: "push" | "keep" | "none" (Back/Forward, refresh). */
  function go(name, url, how, options) {
    options = options || {};
    var region = regionNamed(name);
    if (!region) { location.href = url; return Promise.resolve(); }
    if (controller) controller.abort();
    controller = window.AbortController ? new AbortController() : null;
    var mine = ++sequence;
    var focusHref = document.activeElement && region.contains(document.activeElement) && document.activeElement.getAttribute("href");
    region.setAttribute("aria-busy", "true");
    var dim = window.setTimeout(function () { region.classList.add("is-loading"); }, 120);
    function done() { window.clearTimeout(dim); if (mine === sequence) { region.classList.remove("is-loading"); region.removeAttribute("aria-busy"); } }

    return fetch(url, { credentials: "same-origin", signal: controller ? controller.signal : undefined, headers: { Accept: "text/html", "X-Requested-With": "XMLHttpRequest" } })
      .then(function (response) {
        var type = response.headers.get("Content-Type") || "";
        if (!response.ok || type.indexOf("text/html") === -1) throw new Error("page");
        return response.text().then(function (html) {
          if (mine !== sequence) return; // a newer choice was made meanwhile
          var doc = new DOMParser().parseFromString(html, "text/html");
          var fresh = doc.querySelector('[data-soft-region="' + name + '"]');
          if (!fresh) throw new Error("no region");
          render(region, fresh, doc, response.url, options);
          if (how === "push" || how === "keep") {
            var address = how === "keep" ? location.href : response.url;
            history.pushState({ chordSoft: { name: name, url: response.url } }, "", address);
          }
          if (focusHref) {
            var again = region.querySelector('a[href="' + focusHref.replace(/"/g, '\\"') + '"]');
            if (again) again.focus({ preventScroll: true });
          }
          if (!options.keepScroll) keepInView(region);
        });
      })
      .then(done, function (error) {
        done();
        if (error && error.name === "AbortError") return;
        location.href = url;
      });
  }

  function howFor(region) { return region.getAttribute("data-soft-history") === "keep" ? "keep" : "push"; }

  function eligible(name, url) {
    var region = regionNamed(name);
    if (!region) return false;
    var target = new URL(url, location.href);
    if (target.origin !== location.origin) return false;
    return allowedPaths(region).indexOf(target.pathname) !== -1;
  }

  document.addEventListener("click", function (event) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    var link = event.target.closest && event.target.closest("a[href]");
    if (!link || link.target || link.hasAttribute("download") || link.hasAttribute("data-form-modal")) return;
    if (link.getAttribute("href").charAt(0) === "#" || link.closest("[data-settings-modal], .modal")) return;
    var name = softTarget(link);
    if (!name || !eligible(name, link.href)) return;
    event.preventDefault();
    if (posting) return; // a save is running; its answer comes first
    unsaved(regionNamed(name)).then(function (ok) { if (ok) go(name, link.href, howFor(regionNamed(name))); });
  });

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (event.defaultPrevented || !(form instanceof HTMLFormElement)) return;
    if ((form.getAttribute("method") || "get").toLowerCase() !== "get" || form.target || form.closest("[data-settings-modal], .modal")) return;
    var name = softTarget(form);
    if (!name) return;
    var action = new URL(form.getAttribute("action") || sourceOf(regionNamed(name) || document.body), location.href);
    if (!eligible(name, action.href)) return;
    event.preventDefault();
    var data;
    try { data = new FormData(form, event.submitter); } catch (e) { data = new FormData(form); }
    action.search = new URLSearchParams(data).toString();
    go(name, action.href, howFor(regionNamed(name)));
  });

  /* Saving in place (a region with data-soft-post: the planning steps). The form is sent to its own
   * address, as ever; what the server answers goes into the region:
   * - the same step, or a step it redirects to: shown, with its messages (or its errors and what was typed);
   * - the page that holds the steps (data-soft-home, the service): stay here, refreshed, with its messages;
   * - anywhere else (connecting Spotify): the browser goes there. */
  document.addEventListener("input", function (event) {
    if (event.target.closest("[data-pick-search]")) return; // searching a dropdown (pick.js) changes nothing
    var form = event.target.form, region = form && form.closest("[data-soft-region][data-soft-post]");
    if (region && form.method === "post" && !form.closest(".modal")) dirty = true;
  });
  function unsaved(region) {
    if (!dirty || !region || !region.hasAttribute("data-soft-post")) return Promise.resolve(true);
    var text = "What you typed on this step hasn't been saved.";
    if (window.chordConfirm) return window.chordConfirm(text, { title: "Leave without saving?", action: "Leave" });
    return Promise.resolve(window.confirm(text));
  }
  function problem(text) {
    var note = document.createElement("div");
    note.innerHTML = '<div class="chord-msg chord-msg--danger" role="alert"><span class="chord-msg__icon" aria-hidden="true">!</span><p class="chord-msg__text"></p><button type="button" class="chord-msg__close" data-msg-close aria-label="Dismiss" hidden>×</button></div>';
    note.querySelector(".chord-msg__text").textContent = text;
    if (window.chordShowMessages) window.chordShowMessages(note);
  }
  /* A Bootstrap modal inside the region (the empty song pool's notice) closes before its content goes. */
  function closeModals(region) {
    var el = region.querySelector(".modal.show");
    if (!el || !window.bootstrap) return Promise.resolve();
    return new Promise(function (resolve) {
      el.addEventListener("hidden.bs.modal", resolve, { once: true });
      window.bootstrap.Modal.getOrCreateInstance(el).hide();
    });
  }
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (event.defaultPrevented || !(form instanceof HTMLFormElement) || (form.getAttribute("method") || "get").toLowerCase() !== "post") return;
    var region = form.closest("[data-soft-region][data-soft-post]");
    if (!region || form.target || form.hasAttribute("hx-post")) return;
    event.preventDefault();
    if (posting) return;
    posting = true;
    if (controller) controller.abort();
    var mine = ++sequence;
    var submitter = event.submitter, data;
    try { data = new FormData(form, submitter); } catch (e) { data = new FormData(form); if (submitter && submitter.name) data.append(submitter.name, submitter.value); }
    var name = region.getAttribute("data-soft-region");
    var again = form.getAttribute("action");
    var action = new URL(again || sourceOf(region), location.href);
    region.setAttribute("aria-busy", "true");
    region.inert = true; // nothing typed while the answer is on its way, so nothing typed is lost
    function done() {
      posting = false;
      region.inert = false;
      region.removeAttribute("aria-busy");
      form._busy = false;
      if (submitter) { submitter.classList.remove("is-busy"); submitter.removeAttribute("aria-busy"); }
    }
    closeModals(region).then(function () {
      return fetch(action.href, { method: "POST", body: data, credentials: "same-origin", headers: { Accept: "text/html", "X-Requested-With": "XMLHttpRequest" } });
    }).then(function (response) {
      if (!response.ok) throw new Error("status " + response.status);
      return response.text().then(function (html) {
        done();
        if (mine !== sequence) return;
        var doc = new DOMParser().parseFromString(html, "text/html");
        var landed = new URL(response.url, location.href);
        var fresh = doc.querySelector('[data-soft-region="' + name + '"]');
        if (fresh) {
          render(region, fresh, doc, response.url, { quiet: true });
          history.replaceState({ chordSoft: { name: name, url: response.url } }, "", response.url);
          var target = region.querySelector(".is-invalid") || (again && region.querySelector('form[action="' + again + '"] [type="submit"]')) || region.querySelector("h1");
          if (target) {
            if (target.tagName === "H1") target.tabIndex = -1;
            target.focus({ preventScroll: !target.classList.contains("is-invalid") });
            if (target.classList.contains("is-invalid")) dirty = true;
          }
          return;
        }
        var msgs = doc.querySelector("[data-chord-msgs]");
        if (landed.pathname === region.getAttribute("data-soft-home")) {
          dirty = false;
          if (window.chordShowMessages) window.chordShowMessages(msgs);
          region.inert = true;
          return go(name, sourceOf(region), "none", { keepScroll: true, quiet: true }).then(function () {
            region.inert = false;
            var heading = region.querySelector("h1");
            if (heading) { heading.tabIndex = -1; heading.focus({ preventScroll: true }); }
          });
        }
        try { if (msgs) sessionStorage.setItem("chord-flash", msgs.innerHTML); } catch (e) { /* only the toast is lost */ }
        location.assign(landed.href);
      });
    }).catch(function (error) {
      done();
      problem(/403/.test(String(error && error.message)) ? "You don't have permission to do this." : "That couldn't be saved. Check your connection and try again.");
    });
  });

  window.addEventListener("popstate", function (event) {
    var state = event.state && event.state.chordSoft;
    if (!state || !regionNamed(state.name)) return;
    var region = regionNamed(state.name);
    if (sourceOf(region) === state.url) return;
    go(state.name, state.url, "none");
  });

  /* After a pop-up saves: the current section again, in place, keeping the tab, search, page and scroll. */
  window.chordSoftRefresh = function () {
    var region = firstRegion();
    if (region) return go(region.getAttribute("data-soft-region"), sourceOf(region), "none", { keepScroll: true, quiet: true });
    var main = document.getElementById("chord-main");
    if (!main) { location.reload(); return Promise.resolve(); }
    return fetch(location.href, { credentials: "same-origin", headers: { Accept: "text/html", "X-Requested-With": "XMLHttpRequest" } })
      .then(function (response) { if (!response.ok) throw new Error("page"); return response.text(); })
      .then(function (html) {
        var doc = new DOMParser().parseFromString(html, "text/html");
        var fresh = doc.getElementById("chord-main");
        if (!fresh) throw new Error("no main");
        document.documentElement.classList.add("chord-seen");
        addHeadAssets(doc);
        var msgs = fresh.querySelector("[data-chord-msgs]");
        if (msgs) msgs.remove();
        if (window.chordShowMessages) window.chordShowMessages(msgs);
        main.innerHTML = fresh.innerHTML;
        if (window.htmx) window.htmx.process(main);
        runScripts(main);
      })
      .catch(function () { location.reload(); });
  };

  // This entry in the history is a section too, so Back from another tab returns to it.
  var start = firstRegion();
  if (start) {
    var before = history.state && history.state.chordSoft;
    start.setAttribute("data-soft-url", location.href);
    history.replaceState(Object.assign({}, history.state || {}, { chordSoft: { name: start.getAttribute("data-soft-region"), url: location.href } }), "");
    // Where the address stays the same for every tab, a reload opens the tab that was showing.
    if (before && before.name === start.getAttribute("data-soft-region") && howFor(start) === "keep" && before.url !== location.href && eligible(before.name, before.url)) {
      history.replaceState(Object.assign({}, history.state, { chordSoft: before }), "");
      go(before.name, before.url, "none", { quiet: true, keepScroll: true });
    }
  }
})();

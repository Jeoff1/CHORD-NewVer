/* Add and Edit forms in a pop-up (UI/UX v5, the adviser: "Add" shouldn't take people to another page).
 *
 * A link with data-form-modal opens its form page in a CHORD modal instead of going there. The page is
 * fetched in the background and only its form ([data-modal-form] in form_page.html) is shown, with the
 * page's title and intro: the same fields, action, method, CSRF token and server checks, so there is no
 * second form to keep in step. Sending posts that same form in the background:
 * - errors: the server's page comes back with them; its form replaces the one in the modal, which stays
 *   open with what was typed, and focus moves to the first field with an error;
 * - saved: the server redirects as it always has; the pop-up closes, its message shows as a toast and
 *   only the page behind is refreshed in place (soft_nav.js), so the address, tab, search, page and
 *   scroll stay. (Without soft_nav.js it would go to that page and carry the toast over.)
 * Without JavaScript, or for any page that isn't a form page, the link opens the page as before.
 * A page with more than one form, or a list to choose from, marks its content data-modal-panel (its
 * value is the title, unless something in it has data-modal-title): all of it shows, its searches stay
 * inside, and a link to another form opens in the same pop-up. data-modal-done marks a result (the page
 * behind refreshes on closing) and data-modal-once one that can't be shown again (closing asks first).
 * Options on the link: data-modal-size="sm|md|lg" (default md).
 * Leaving with changes asks first (only when something was typed). Escape and the X close; focus
 * returns to the link. The Settings modal keeps its own forms (links inside it are left alone).
 */
(function () {
  "use strict";

  var FLASH_KEY = "chord-flash";

  /* Messages carried over from a save in the pop-up, shown as toasts on the page it led to. */
  function showCarriedMessages() {
    var html = null;
    try { html = sessionStorage.getItem(FLASH_KEY); sessionStorage.removeItem(FLASH_KEY); } catch (e) { return; }
    if (!html || !window.chordShowMessages) return;
    var holder = document.createElement("div");
    holder.innerHTML = html;
    window.chordShowMessages(holder);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", showCarriedMessages); else showCarriedMessages();

  if (!window.fetch || !window.DOMParser || !window.FormData) return;

  // Known by path: ?v=, the time the file changed (VersionedStaticFilesStorage), must not load a script twice.
  function scriptKey(src) { return src.split("?")[0]; }
  var loadedScripts = {};
  document.querySelectorAll("script[src]").forEach(function (s) { loadedScripts[scriptKey(s.src)] = true; });

  var modalEl = null, modal = null, opener = null, dirty = false, sending = false, closingOk = false;
  var currentUrl = null, opening = 0, needsRefresh = false, onceOnly = false;

  function build() {
    if (modalEl) return;
    modalEl = document.createElement("div");
    modalEl.className = "modal fade chord-modal chord-form-modal";
    modalEl.tabIndex = -1;
    modalEl.setAttribute("aria-hidden", "true");
    modalEl.setAttribute("aria-labelledby", "chord-form-modal-title");
    modalEl.innerHTML =
      '<div class="modal-dialog modal-dialog-centered modal-dialog-scrollable">' +
      '<div class="modal-content">' +
      '<div class="modal-header"><h2 class="modal-title h5" id="chord-form-modal-title">Loading</h2>' +
      '<button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>' +
      '<div class="modal-body" data-form-modal-body></div>' +
      '<div class="modal-footer" data-form-modal-foot hidden>' +
      '<button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">Cancel</button>' +
      '<button type="submit" class="btn btn-primary" data-form-modal-save>Save</button></div>' +
      "</div></div>";
    document.body.appendChild(modalEl);
    modal = window.bootstrap.Modal.getOrCreateInstance(modalEl);

    modalEl.addEventListener("hide.bs.modal", function (event) {
      if (closingOk || !dirty || sending) return;
      event.preventDefault();
      ask().then(function (ok) {
        if (!ok) return;
        closingOk = true;
        modal.hide();
      });
    });
    modalEl.addEventListener("hidden.bs.modal", function () {
      closingOk = false;
      dirty = false;
      opening += 1; // anything still loading for it is dropped
      body().innerHTML = "";
      if (needsRefresh && window.chordSoftRefresh) window.chordSoftRefresh();
      needsRefresh = onceOnly = false;
      if (opener && opener.focus && document.contains(opener)) opener.focus({ preventScroll: true });
    });
    modalEl.addEventListener("shown.bs.modal", focusFirst);
    modalEl.addEventListener("input", markDirty);
    modalEl.addEventListener("change", markDirty);
  }

  function body() { return modalEl.querySelector("[data-form-modal-body]"); }
  function foot() { return modalEl.querySelector("[data-form-modal-foot]"); }
  function saveButton() { return modalEl.querySelector("[data-form-modal-save]"); }

  function ask() {
    var message = onceOnly ? "The temporary passwords are shown only this once." : "What you typed in this form hasn't been saved.";
    if (window.chordConfirm) return window.chordConfirm(message, { title: onceOnly ? "Close this list?" : "Leave without saving?", action: onceOnly ? "Close" : "Leave" });
    return Promise.resolve(window.confirm(message));
  }

  function markDirty(event) {
    if (event.target.closest("[data-pick-search]")) return; // searching a dropdown (pick.js) changes nothing
    var form = event.target.form || (event.target.closest && event.target.closest("form"));
    if (form && (form.getAttribute("method") || "get").toLowerCase() === "post") dirty = true;
  }

  function focusFirst() {
    var root = body();
    var target = root.querySelector(".is-invalid") ||
      root.querySelector("input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled])");
    if (target && target.focus) target.focus({ preventScroll: false });
  }

  function setSize(size) {
    modalEl.classList.remove("chord-modal--sm", "chord-modal--md", "chord-modal--lg");
    modalEl.classList.add("chord-modal--" + (/^(sm|md|lg)$/.test(size) ? size : "md"));
  }

  function loading() {
    modalEl.querySelector(".modal-title").textContent = "Loading…";
    body().innerHTML = '<div class="chord-modal__loading" role="status"><span class="spinner-border" aria-hidden="true"></span><span>Opening the form…</span></div>';
    foot().hidden = true;
  }

  function failed(text) {
    var alertBox = body().querySelector("[data-form-modal-error]");
    if (!alertBox) {
      alertBox = document.createElement("div");
      alertBox.className = "alert alert-danger chord-modal__error";
      alertBox.setAttribute("role", "alert");
      alertBox.setAttribute("data-form-modal-error", "");
      body().insertBefore(alertBox, body().firstChild);
    }
    alertBox.textContent = text;
  }

  /* Stylesheets and scripts the form page needs (its form.media) that this page doesn't have yet. */
  function addHeadAssets(doc) {
    // The public church page has its own styles and scripts: the dashboard's must not join them.
    if (!document.getElementById("chord-main")) return;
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

  /* Scripts inside the form (a widget's own), run once each, then "chord:content" for anything listening. */
  function runScripts(root) {
    var queue = Array.prototype.slice.call(root.querySelectorAll("script"));
    function next() {
      var old = queue.shift();
      if (!old) {
        document.dispatchEvent(new CustomEvent("chord:content", { detail: { root: root } }));
        // As soft_nav.js does: sets up the searchable dropdowns (pick.js) and search boxes (components.js).
        root.dispatchEvent(new CustomEvent("htmx:afterSwap", { bubbles: true, detail: { soft: true } }));
        return;
      }
      if (old.src && loadedScripts[scriptKey(old.src)]) { old.remove(); next(); return; }
      var s = document.createElement("script");
      Array.prototype.forEach.call(old.attributes, function (attr) { if (attr.name !== "defer") s.setAttribute(attr.name, attr.value); });
      if (old.src) { loadedScripts[scriptKey(old.src)] = true; s.async = false; s.onload = s.onerror = next; } else { s.textContent = old.textContent; }
      old.replaceWith(s);
      if (!old.src) next();
    }
    next();
  }

  /* Puts the page's form, or its whole [data-modal-panel] (several forms, a list to choose from, a result),
   * into the modal; false when the page has neither (then it opens normally). */
  function show(doc, url) {
    var panel = doc.querySelector("[data-modal-panel]");
    var source = panel || doc.querySelector("form[data-modal-form]");
    if (!source) return false;
    addHeadAssets(doc);
    if (window.chordShowMessages) window.chordShowMessages(doc.querySelector("[data-chord-msgs]"));
    var title = doc.querySelector("[data-modal-title]");
    var intro = doc.querySelector("[data-modal-intro]");
    modalEl.querySelector(".modal-title").textContent = title ? title.textContent.trim() : (panel && panel.getAttribute("data-modal-panel")) || "Form";

    var content = document.importNode(source, true);
    content.querySelectorAll("[data-modal-title], [data-modal-intro], .chord-back-link").forEach(function (el) { el.remove(); });
    var main = content.matches("form") ? content : content.querySelector("form[data-modal-form]");
    var forms = Array.prototype.slice.call(content.querySelectorAll("form"));
    if (content.matches("form")) forms.push(content);
    forms.forEach(function (form) {
      form.setAttribute("action", new URL(form.getAttribute("action") || url, url).href);
      form.setAttribute("data-no-busy", "");
    });
    var save = saveButton();
    var cancel = foot().querySelector("[data-bs-dismiss]");
    save.hidden = !main;
    cancel.textContent = main ? "Cancel" : "Close";
    if (main) {
      main.id = "chord-form-modal-form";
      // The footer's buttons stand in for the form's own row (hidden in a modal by components.css).
      var ownSubmit = main.querySelector('.chord-form-actions [type="submit"]');
      save.textContent = ownSubmit ? ownSubmit.textContent.trim() : "Save";
      save.setAttribute("form", main.id);
      if (ownSubmit && ownSubmit.name) { save.name = ownSubmit.name; save.value = ownSubmit.value; } else { save.removeAttribute("name"); }
    }

    var root = body();
    root.innerHTML = "";
    if (intro) {
      var p = document.createElement("p");
      p.className = "chord-modal__intro";
      p.textContent = intro.textContent.trim();
      root.appendChild(p);
    }
    root.appendChild(content);
    root.scrollTop = 0;
    foot().hidden = false;
    currentUrl = url;
    // A result shown only once (temporary passwords): closing asks first, then refreshes the page behind.
    onceOnly = !!(panel && panel.hasAttribute("data-modal-once"));
    if (panel && panel.hasAttribute("data-modal-done")) { needsRefresh = true; dirty = onceOnly; }
    if (window.htmx) window.htmx.process(root);
    runScripts(root);
    return true;
  }

  function setBusy(on) {
    sending = on;
    var save = saveButton();
    save.classList.toggle("is-busy", on);
    save.disabled = on;
    if (on) save.setAttribute("aria-busy", "true"); else save.removeAttribute("aria-busy");
  }

  function fetchPage(url) {
    return fetch(url, { credentials: "same-origin", headers: { Accept: "text/html", "X-Requested-With": "XMLHttpRequest" } }).then(function (response) {
      var type = response.headers.get("Content-Type") || "";
      if (!response.ok || type.indexOf("text/html") === -1) throw new Error("page");
      return response.text().then(function (html) { return { response: response, doc: new DOMParser().parseFromString(html, "text/html") }; });
    });
  }

  /* Loads a page into the open modal. A page with nothing for a modal opens normally; a refusal that
   * redirects with a message shows that message here. */
  function load(url) {
    var mine = ++opening;
    return fetchPage(url).then(function (page) {
      if (mine !== opening) return; // closed, or something newer was opened
      if (!show(page.doc, page.response.url)) {
        var msgs = page.doc.querySelector("[data-chord-msgs]");
        if (!page.response.redirected || !msgs || !msgs.querySelector(".chord-msg")) throw new Error("no form");
        if (window.chordShowMessages) window.chordShowMessages(msgs);
        close(300);
        return;
      }
      if (modalEl.classList.contains("show")) focusFirst();
    }).catch(function () {
      if (mine !== opening) return;
      closingOk = true;
      window.location.href = url;
    });
  }

  function close(wait) {
    closingOk = true;
    dirty = false;
    window.setTimeout(function () { modal.hide(); }, wait || 0);
  }

  function open(link) {
    build();
    opener = link;
    dirty = false;
    needsRefresh = onceOnly = false;
    setSize(link.getAttribute("data-modal-size"));
    loading();
    modal.show();
    load(link.href);
  }

  function submit(event) {
    var form = event.target;
    if (event.defaultPrevented) return; // components.js is asking "Are you sure?" first; it sends again after.
    if (!(form instanceof HTMLFormElement) || !modalEl || !modalEl.contains(form)) return;
    event.preventDefault();
    if (sending) return;
    var submitter = event.submitter || saveButton();
    var data;
    try { data = new FormData(form, submitter); } catch (e) { data = new FormData(form); if (submitter && submitter.name) data.append(submitter.name, submitter.value); }
    var action = form.getAttribute("action") || currentUrl;
    if ((form.getAttribute("method") || "get").toLowerCase() === "get") {
      // A search inside the pop-up: its results show here, and the address stays.
      var search = new URL(action, location.href);
      search.search = new URLSearchParams(data).toString();
      load(search.href);
      return;
    }
    setBusy(true);
    if (submitter && submitter !== saveButton()) submitter.classList.add("is-busy");
    function idle() {
      setBusy(false);
      if (submitter) submitter.classList.remove("is-busy");
    }
    fetch(action, { method: "POST", body: data, credentials: "same-origin", headers: { Accept: "text/html", "X-Requested-With": "XMLHttpRequest" } })
      .then(function (response) {
        var type = response.headers.get("Content-Type") || "";
        if (type.indexOf("text/html") === -1) throw new Error("status " + response.status);
        return response.text().then(function (html) {
          var doc = new DOMParser().parseFromString(html, "text/html");
          var landed = new URL(response.url, location.href);
          var moved = response.redirected || landed.pathname !== new URL(action, location.href).pathname;
          var msgs = doc.querySelector("[data-chord-msgs]");
          if (!moved && doc.querySelector("form[data-modal-form], [data-modal-panel]")) {
            // The server found problems (its form comes back with them and what was typed), or shows a result.
            idle();
            dirty = true;
            show(doc, response.url);
            focusFirst();
            return;
          }
          if (response.status >= 400) throw new Error("status " + response.status);
          var refused = msgs && msgs.querySelector(".chord-msg--error, .chord-msg--danger");
          if (refused && !msgs.querySelector(".chord-msg--success")) {
            // The server refused: say why inside the pop-up, which stays open; the page behind may be out of date.
            idle();
            failed(refused.querySelector(".chord-msg__text").textContent.trim());
            if (window.chordSoftRefresh) window.chordSoftRefresh();
            return;
          }
          // Saved (UI/UX v5): stay on this page. The server's message shows as a toast, the pop-up
          // closes, and only this page's content is fetched again, keeping its tab, search, page and
          // scroll (static/js/soft_nav.js). The address never changes.
          idle();
          if (window.chordSoftRefresh) {
            needsRefresh = false;
            close();
            if (window.chordShowMessages && msgs) window.chordShowMessages(msgs);
            if (window.chordCarryToasts) window.chordCarryToasts(doc); // the church page's own toasts
            window.chordSoftRefresh();
            return;
          }
          closingOk = true;
          try { if (msgs) sessionStorage.setItem(FLASH_KEY, msgs.innerHTML); } catch (e) { /* the toast is lost, not the save */ }
          window.location.assign(landed.href);
        });
      })
      .catch(function (error) {
        idle();
        var text = String(error && error.message || "");
        failed(text.indexOf("403") !== -1 ? "You don't have permission to do this." : "That couldn't be saved. Check your connection and try again.");
      });
  }

  /* Links inside the pop-up: another form or list opens in it; any other page opens normally. */
  document.addEventListener("click", function (event) {
    var link = event.target.closest && event.target.closest("a[href]");
    if (!link || !modalEl || !modalEl.contains(link) || event.defaultPrevented || event.button !== 0) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (link.target || link.hasAttribute("download") || link.getAttribute("href").charAt(0) === "#") return;
    event.preventDefault();
    if (link.hasAttribute("data-modal-close")) { modal.hide(); return; }
    (dirty ? ask() : Promise.resolve(true)).then(function (ok) {
      if (!ok) return;
      dirty = false;
      load(link.href);
    });
  });

  document.addEventListener("submit", submit);

  document.addEventListener("click", function (event) {
    var link = event.target.closest && event.target.closest("a[data-form-modal]");
    if (!link || event.defaultPrevented || event.button !== 0) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (link.closest("[data-settings-modal]") || !window.bootstrap) return;
    if (new URL(link.href, location.href).origin !== location.origin) return;
    event.preventDefault();
    open(link);
  });
})();

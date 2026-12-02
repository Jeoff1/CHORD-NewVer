/* The church page's editing tools (Church CMS, UI/UX owner, 28 Nov 2026), loaded only for the people
 * who manage the church (church/homepage.html):
 * - the camera menus on the cover and logo: choosing a picture shows it at once and uploads it (the
 *   page shows "Uploading…" while the real request runs); Remove posts straight away;
 * - the editor modal (church/includes/profile_editor.html): a prompt before closing with unsaved
 *   changes, and the Save button's spinner while the form is sent; it reopens on its own when saving
 *   failed (the cover and logo are changed on the page, not in the modal: 29 Nov 2026);
 * - the ••• menu (Edit Profile, View as Visitor); View as Visitor hides every editing tool until Exit
 *   preview (a floating pill);
 * - toasts for a picture that can't be used (profile.js times the page's own messages).
 * Nothing here decides what is saved: church:profile_edit checks everything on the server. */
(function () {
  "use strict";

  var IMAGE = /^image\/(png|jpeg|gif|webp)$/;
  var LIMITS = { logo: 2 * 1024 * 1024, banner: 5 * 1024 * 1024 };

  function problem(file, kind) {
    if (!IMAGE.test(file.type) || (kind === "banner" && file.type === "image/gif")) {
      return kind === "banner" ? "Choose a JPG, PNG or WebP image." : "Choose a PNG, JPEG, GIF or WebP image.";
    }
    if (file.size > LIMITS[kind]) {
      return (kind === "banner" ? "The banner must be 5 MB or smaller." : "The logo must be 2 MB or smaller.");
    }
    return "";
  }

  /* ---- Camera menus on the cover and the logo ---- */
  document.addEventListener("click", function (event) {
    document.querySelectorAll("[data-pic-menu]").forEach(function (box) {
      if (box.contains(event.target)) return;
      var toggle = box.querySelector("[data-pic-toggle]"), list = box.querySelector('[role="menu"]');
      if (list) list.hidden = true;
      if (toggle) toggle.setAttribute("aria-expanded", "false");
    });
  });
  function setUpMenus() {
    document.querySelectorAll("[data-pic-menu]").forEach(function (box) {
      var toggle = box.querySelector("[data-pic-toggle]");
      var list = box.querySelector('[role="menu"]');
      if (!toggle || !list) return;
      function close() { list.hidden = true; toggle.setAttribute("aria-expanded", "false"); }
      toggle.addEventListener("click", function (event) {
        event.stopPropagation();
        var opening = list.hidden;
        document.querySelectorAll("[data-pic-menu] [role='menu']").forEach(function (other) { other.hidden = true; });
        list.hidden = !opening;
        toggle.setAttribute("aria-expanded", opening ? "true" : "false");
        if (opening) { var first = list.querySelector('[role="menuitem"]'); if (first) first.focus(); }
      });
      box.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && !list.hidden) { close(); toggle.focus(); }
        if ((event.key === "Enter" || event.key === " ") && event.target.matches("label[role='menuitem']")) {
          event.preventDefault();
          event.target.querySelector("input[type=file]").click();
        }
      });
      box.querySelectorAll("[data-pic-input]").forEach(function (input) {
        input.addEventListener("change", function () {
          var file = input.files[0];
          if (!file) return;
          var kind = input.getAttribute("data-pic-input");
          var error = problem(file, kind);
          if (error) { toast(error, "error"); input.value = ""; return; }
          var url = URL.createObjectURL(file);
          if (kind === "banner") {
            var banner = document.querySelector(".pf-banner");
            banner.classList.add("pf-banner--image");
            banner.innerHTML = '<img class="pf-banner__img pf-fade-in" alt="" src="' + url + '">';
          } else {
            toggle.classList.remove("pf-logo--none");
            var current = toggle.querySelector("img, [data-logo-fallback]");
            var img = document.createElement("img");
            img.alt = ""; img.src = url; img.className = "pf-fade-in";
            if (current) current.replaceWith(img); else toggle.prepend(img);
          }
          close();
          box.classList.add("is-uploading");
          box.insertAdjacentHTML("beforeend", '<span class="pf-uploading" role="status"><span class="pf-spin" aria-hidden="true"></span>Uploading…</span>');
          postInPlace(input.form);
        });
      });
    });
  }

  /* ---- Saving without leaving the page (UI/UX v5) ----
   * The editor, the picture uploads and the Remove buttons post in the background. The server answers
   * as before. Saved (or a picture refused): it redirects with its message waiting, so this page is
   * fetched again and only the church's content, the editor's fields and the messages are replaced:
   * the address (with ?from=dashboard), the scroll and the open section stay. The editor's errors come
   * back as the page with the editor open; only the editor is replaced. If the background post fails,
   * the form is sent the normal way. */
  var reEditor = null;
  function refresh() {
    return fetch(location.href, { credentials: "same-origin", headers: { Accept: "text/html" } })
      .then(function (response) { if (!response.ok) throw new Error("page"); return response.text(); })
      .then(function (html) {
        var doc = new DOMParser().parseFromString(html, "text/html");
        var main = document.getElementById("pf-main"), fresh = doc.getElementById("pf-main");
        if (!main || !fresh) throw new Error("no main");
        var open = main.querySelector('.pf-tab[aria-selected="true"]');
        main.innerHTML = fresh.innerHTML;
        document.title = doc.title;
        var editor = doc.querySelector("#pf-editor [data-editor-form]");
        if (editor && reEditor) reEditor(editor, false);
        setUpMenus();
        setUpPreview();
        document.dispatchEvent(new CustomEvent("chord:content", { detail: { root: main } }));
        var tab = open && document.getElementById(open.id);
        if (tab) tab.click();
        carryToasts(doc);
      })
      .catch(function () { window.location.reload(); });
  }
  window.chordSoftRefresh = refresh; // after a pop-up saves (form_modal.js)
  // The server's own toasts, with their icons. A pop-up that saved and came back to this page hands them over too.
  function carryToasts(doc) {
    doc.querySelectorAll(".pf-toast").forEach(function (el) {
      var region = document.querySelector(".pf-toasts");
      if (!region) { region = document.createElement("div"); region.className = "pf-toasts"; region.setAttribute("aria-live", "polite"); document.body.prepend(region); }
      el = document.importNode(el, true);
      region.appendChild(el);
      arm(el);
    });
  }
  window.chordCarryToasts = carryToasts;

  function postInPlace(form, onErrors) {
    return fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin", redirect: "manual", headers: { "X-Requested-With": "XMLHttpRequest" } })
      .then(function (response) {
        if (response.type === "opaqueredirect" || (response.status >= 300 && response.status < 400)) return refresh().then(function () { return true; });
        return response.text().then(function (html) {
          var doc = new DOMParser().parseFromString(html, "text/html");
          if (onErrors && onErrors(doc)) return false;
          window.location.reload();
        });
      }, function () { HTMLFormElement.prototype.submit.call(form); });
  }
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (event.defaultPrevented || !(form instanceof HTMLFormElement) || form.hasAttribute("data-editor-form")) return;
    // The pictures, and Church Officials' Up, Down, Hide, Show and Remove (data-profile-post).
    if (!form.hasAttribute("data-profile-post") && !/\/church\/profile\/edit\/?$/.test(new URL(form.action, location.href).pathname)) return;
    event.preventDefault();
    var button = event.submitter;
    if (button) { button.disabled = true; button.classList.add("is-busy"); }
    postInPlace(form);
  });

  /* ---- The editor modal ---- */
  function setUpEditor() {
    var modalEl = document.getElementById("pf-editor");
    var form = modalEl && modalEl.querySelector("[data-editor-form]");
    if (!form || !window.bootstrap) return;
    var modal = window.bootstrap.Modal.getOrCreateInstance(modalEl);
    var dirty = false, sending = false, discarding = false;
    var discard = form.querySelector("[data-discard]");

    form.addEventListener("input", function () { dirty = true; });
    form.addEventListener("change", function () { dirty = true; });

    modalEl.addEventListener("hide.bs.modal", function (event) {
      if (dirty && !sending && !discarding) {
        event.preventDefault();
        discard.hidden = false;
        discard.querySelector("[data-discard-no]").focus();
      }
    });
    modalEl.addEventListener("hidden.bs.modal", function () { discarding = false; discard.hidden = true; });
    function bindDiscard() {
      discard = form.querySelector("[data-discard]");
      discard.querySelector("[data-discard-yes]").addEventListener("click", function () { discarding = true; dirty = false; form.reset(); modal.hide(); });
      discard.querySelector("[data-discard-no]").addEventListener("click", function () { discard.hidden = true; });
    }
    bindDiscard();

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (sending) return;
      sending = true;
      var save = form.querySelector("[data-save]");
      save.disabled = true;
      save.innerHTML = '<span class="pf-spin" aria-hidden="true"></span>Saving…';
      postInPlace(form, function (doc) {
        // Errors: the server's editor, with its messages and what was typed, replaces this one.
        var fresh = doc.querySelector("#pf-editor [data-editor-form]");
        if (!fresh) return false;
        reEditor(fresh, true);
        var invalid = form.querySelector(".is-invalid");
        if (invalid) invalid.focus();
        return true;
      }).then(function (saved) { if (saved) modal.hide(); });
    });

    reEditor = function (fresh, changed) {
      form.innerHTML = fresh.innerHTML;
      bindDiscard();
      sending = false;
      dirty = changed;
      document.dispatchEvent(new CustomEvent("chord:content", { detail: { root: form } }));
    };

    if (modalEl.hasAttribute("data-open-on-load")) {
      dirty = true;
      modal.show();
      var invalid = form.querySelector(".is-invalid");
      if (invalid) modalEl.addEventListener("shown.bs.modal", function () { invalid.focus(); }, { once: true });
    }
  }

  /* ---- View as visitor ---- */
  function setUpPreview() {
    var start = document.querySelector("[data-visitor-preview]");
    var bar = document.querySelector("[data-preview-bar]");
    if (!start || !bar) return;
    // The ••• menu closes once an item is chosen (UI/UX owner, 29 Nov 2026).
    document.querySelectorAll("[data-more-menu] [role='menuitem']").forEach(function (item) {
      item.addEventListener("click", function () {
        var box = item.closest("[data-more-menu]");
        box.querySelector('[role="menu"]').hidden = true;
        box.querySelector("[data-pic-toggle]").setAttribute("aria-expanded", "false");
      });
    });
    start.addEventListener("click", function () {
      document.body.classList.add("pf-previewing");
      bar.hidden = false;
      bar.querySelector("[data-visitor-exit]").focus();
    });
    bar.querySelector("[data-visitor-exit]").addEventListener("click", function () {
      document.body.classList.remove("pf-previewing");
      bar.hidden = true;
      var toggle = document.querySelector("[data-more-menu] [data-pic-toggle]");
      (toggle || start).focus();
    });
  }

  /* ---- Toasts ---- */
  function toast(text, kind) {
    var region = document.querySelector(".pf-toasts");
    if (!region) { region = document.createElement("div"); region.className = "pf-toasts"; region.setAttribute("aria-live", "polite"); document.body.prepend(region); }
    var el = document.createElement("div");
    el.className = "pf-toast pf-toast--" + (kind || "success");
    el.setAttribute("role", kind === "error" ? "alert" : "status");
    el.innerHTML = '<span class="pf-toast__text"></span><button type="button" class="pf-toast__close" aria-label="Dismiss" data-toast-close>&times;</button><span class="pf-toast__bar" aria-hidden="true"></span>';
    el.querySelector(".pf-toast__text").textContent = text;
    region.appendChild(el);
    arm(el);
  }
  function arm(el) {
    var gone = function () { el.classList.add("is-leaving"); window.setTimeout(function () { el.remove(); }, 260); };
    var timer = window.setTimeout(gone, 5000);
    el.querySelector("[data-toast-close]").addEventListener("click", function () { window.clearTimeout(timer); gone(); });
  }

  function start() {
    setUpMenus();
    setUpEditor();
    setUpPreview();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

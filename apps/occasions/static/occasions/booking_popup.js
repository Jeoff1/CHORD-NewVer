/*
 * New booking and Request a booking as a pop-up over the Bookings page (occasions/includes/booking_popup.html;
 * the owner, 1 Dec 2026), one step at a time. Next sends the form in the background with "check" (nothing is
 * saved; PopupFormMixin in occasions/views.py) and goes on only when the steps so far have no errors, so a
 * clash shows on the When step. The last step saves in the background and goes to the page the server names;
 * errors bring back the first step that has one. There is no step list (the owner, 1 Dec 2026): Back goes
 * back, and "Step 1 of 4" in the footer says where the person is. UI/UX v5: the step's name and a progress bar
 * beside it, Cancel on the first step, and the fields slide in from the right going on (left going back).
 * Any link to the form's own page opens the pop-up instead. Without this script those links open that page.
 */
(function () {
  "use strict";

  var box = document.querySelector("[data-step-modal]");
  if (!box || !window.bootstrap) return;
  // Straight under <body>, so nothing in the page (an animation, a card) can draw over it.
  document.body.appendChild(box);
  var modal = window.bootstrap.Modal.getOrCreateInstance(box);
  var url = box.getAttribute("data-popup-url");

  document.addEventListener("click", function (event) {
    if (event.defaultPrevented || event.button !== 0) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    var link = event.target.closest && event.target.closest("a[href]");
    if (!link || link.getAttribute("href") !== url) return;
    event.preventDefault();
    modal.show();
  });

  var form = box.querySelector("[data-step-form]");
  var panels = Array.prototype.slice.call(box.querySelectorAll("[data-step]"));
  if (!form || !panels.length) return;   // no booking type yet: the pop-up only says so

  var back = box.querySelector("[data-step-back]");
  var next = box.querySelector("[data-step-next]");
  var save = box.querySelector("[data-step-submit]");
  var count = box.querySelector("[data-step-count]");
  var nameLabel = box.querySelector("[data-step-name-label]");
  var bar = box.querySelector("[data-step-bar]");
  var cancel = box.querySelector("[data-step-cancel]");
  var alertBox = box.querySelector("[data-step-alert]");
  var last = panels.length;
  var current = 1;
  var busy = false;
  var leaving = false;

  // --- Moving between steps --------------------------------------------------------------------

  // The step's name, from its panel's heading for screen readers ("Step 2 of 4: When").
  function stepName(step) {
    var legend = panels[step - 1].querySelector("legend");
    var text = legend ? legend.textContent : "";
    return text.slice(text.indexOf(":") + 1).trim();
  }

  // UI/UX v5: only the fields move (forward slides in from the right, back from the left); the footer
  // shows the step's name and a progress bar, and Cancel on the first step where Back is later.
  function show(step) {
    var direction = step > current ? "is-forward" : step < current ? "is-back" : "";
    current = step;
    panels.forEach(function (panel, i) {
      panel.hidden = i + 1 !== step;
      panel.classList.remove("is-forward", "is-back");
      if (i + 1 === step && direction) {
        void panel.offsetWidth;
        panel.classList.add(direction);
      }
    });
    back.hidden = step === 1;
    if (cancel) cancel.hidden = step !== 1;
    next.hidden = step === last;
    save.hidden = step !== last;
    count.textContent = "Step " + step + " of " + last;
    if (nameLabel) nameLabel.textContent = "· " + stepName(step);
    if (bar) bar.style.setProperty("--chord-step-progress", Math.round((step / last) * 100) + "%");
    focusStep();
  }

  // Opening again starts from a clean first step's view of the footer (the fields keep what was typed).
  box.addEventListener("show.bs.modal", function () { if (current === 1) show(1); });

  function focusStep() {
    var panel = panels[current - 1];
    var target = panel.querySelector(".is-invalid") ||
      panel.querySelector("input:not([type=hidden]), select, textarea");
    if (target) target.focus();
  }

  box.addEventListener("shown.bs.modal", focusStep);
  back.addEventListener("click", function () { if (!busy && current > 1) show(current - 1); });

  // --- Errors --------------------------------------------------------------------------------

  function fieldBox(name) { return form.querySelector('[data-field="' + name + '"]'); }

  function stepOf(name) {
    var field = fieldBox(name);
    var panel = field && field.closest("[data-step]");
    return panel ? parseInt(panel.getAttribute("data-step"), 10) : 0;
  }

  function clearField(field) {
    field.querySelectorAll("[data-client-error]").forEach(function (el) { el.remove(); });
    field.querySelectorAll(".is-invalid").forEach(function (input) {
      input.classList.remove("is-invalid");
      input.removeAttribute("aria-invalid");
      var before = input.getAttribute("data-describedby");
      if (before) input.setAttribute("aria-describedby", before); else input.removeAttribute("aria-describedby");
      input.removeAttribute("data-describedby");
    });
  }

  function clearErrors() {
    alertBox.hidden = true;
    alertBox.textContent = "";
    form.querySelectorAll("[data-field]").forEach(clearField);
  }

  function showAlert(text) {
    alertBox.textContent = text;
    alertBox.hidden = false;
  }

  // Shows the errors of fields in steps up to ``upTo``; returns the first step with one, or 0.
  function showErrors(errors, upTo) {
    var first = 0;
    var general = [];
    Object.keys(errors).forEach(function (name) {
      var step = stepOf(name);
      if (!step) { general = general.concat(errors[name]); return; }
      if (step > upTo) return;
      var field = fieldBox(name);
      var group = field.firstElementChild || field;
      var help = group.querySelector(":scope > .form-text");
      var id = "popup-error-" + name;
      var message = document.createElement("div");
      message.className = "invalid-feedback d-block";
      message.id = id;
      message.setAttribute("data-client-error", "");
      message.textContent = errors[name].join(" ");
      group.insertBefore(message, help);
      field.querySelectorAll("input:not([type=hidden]), select, textarea").forEach(function (input) {
        input.classList.add("is-invalid");
        input.setAttribute("aria-invalid", "true");
        var before = input.getAttribute("aria-describedby") || "";
        input.setAttribute("data-describedby", before);
        input.setAttribute("aria-describedby", (before + " " + id).trim());
      });
      if (!first || step < first) first = step;
    });
    if (general.length && upTo === last) showAlert(general.join(" "));
    return first;
  }

  // Typing in a field with an error clears that error.
  form.addEventListener("input", function (event) {
    var field = event.target.closest && event.target.closest("[data-field]");
    if (field && field.querySelector("[data-client-error]")) clearField(field);
  });

  // --- Talking to the server -----------------------------------------------------------------

  function setBusy(button, on) {
    busy = on;
    button.classList.toggle("is-busy", on);
    if (on) button.setAttribute("aria-busy", "true"); else button.removeAttribute("aria-busy");
    back.disabled = on;
    if (cancel) cancel.disabled = on;
  }

  function send(checkOnly) {
    var data = new FormData(form);
    if (checkOnly) data.append("check", "1");
    return fetch(form.action, {
      method: "POST",
      body: data,
      headers: { Accept: "application/json" },
      credentials: "same-origin",
    }).then(function (response) {
      if (response.status !== 200 && response.status !== 400) throw new Error("status " + response.status);
      return response.json().then(function (body) { return { status: response.status, body: body || {} }; });
    });
  }

  function failed() {
    showAlert("That didn't go through. Check your connection and try again.");
  }

  function goNext() {
    if (busy || current >= last) return;
    setBusy(next, true);
    send(true).then(function (result) {
      clearErrors();
      var bad = showErrors(result.body.errors || {}, current);
      if (bad) {
        if (bad !== current) show(bad); else focusStep();
        return;
      }
      show(current + 1);
    }).catch(failed).then(function () { setBusy(next, false); });
  }

  next.addEventListener("click", goNext);

  // Enter in a box goes to the next step; on the last step it saves.
  form.addEventListener("keydown", function (event) {
    if (event.key !== "Enter" || event.isComposing) return;
    var target = event.target;
    if (target.tagName !== "INPUT" || /^(button|submit|checkbox|radio|file)$/.test(target.type)) return;
    event.preventDefault();
    if (current < last) goNext(); else if (form.requestSubmit) form.requestSubmit(save);
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (current < last) { goNext(); return; }
    if (busy) return;
    setBusy(save, true);
    send(false).then(function (result) {
      if (result.status === 200 && result.body.redirect) {
        // UI/UX v5: stay on the Bookings page. The pop-up closes and starts fresh next time, and only
        // the list under the tabs is fetched again (soft_nav.js), with the server's toast; the address
        // never changes. Without soft_nav.js, go to the page the server names, as before.
        if (window.chordSoftRefresh) {
          setBusy(save, false);
          modal.hide();
          form.reset();
          clearErrors();
          show(1);
          window.chordSoftRefresh();
          return;
        }
        leaving = true;
        window.location.assign(result.body.redirect);
        return;
      }
      clearErrors();
      var bad = showErrors(result.body.errors || {}, last);
      if (bad) show(bad); else focusStep();
    }).catch(failed).then(function () { if (!leaving) setBusy(save, false); });
  });
})();

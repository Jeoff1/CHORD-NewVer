/* Searchable dropdowns for long lists (owner, 2 Dec 2026), and the line under a System Role.
 * [data-pick] wraps a <details> whose panel holds checkboxes, radio buttons or links. They are the real
 * controls, so without JavaScript the dropdown still opens and the form still posts. This adds:
 * - the search box, which hides the choices (and headings) that don't match;
 * - for checkboxes, the chosen ones as chips with a remove button; for radio buttons, the chosen name;
 * - the keyboard: Down and Up move through the choices, Enter or Space picks, Escape closes;
 * - closing on a click or Tab outside, or once one of a single choice is picked.
 * Nothing here decides anything: the server checks every request. */
(function () {
  "use strict";

  function all(root, selector) { return Array.prototype.slice.call(root.querySelectorAll(selector)); }
  function words(text) { return text.trim().replace(/\s+/g, " "); }

  function setUpPick(pick) {
    if (pick._ready) return;
    pick._ready = true;
    var many = pick.hasAttribute("data-pick-many");
    var details = pick.querySelector("details");
    var summary = pick.querySelector("summary");
    var label = pick.querySelector("[data-pick-label]");
    var chips = pick.querySelector("[data-pick-chosen]");
    var search = pick.querySelector("[data-pick-search] input");
    var none = pick.querySelector("[data-pick-none]");
    var options = all(pick, "[data-pick-option]");
    var placeholder = pick.getAttribute("data-pick-placeholder");
    function control(option) { return option.querySelector("input") || option; }
    function nameOf(option) { return words(option.textContent); }
    function shown() { return options.filter(function (option) { return !option.hidden; }); }

    function close(refocus) {
      if (!details.open) return;
      details.open = false;
      if (refocus) summary.focus();
    }

    /* ---- What is chosen ---- */
    function sync() {
      var chosen = options.filter(function (option) { var input = option.querySelector("input"); return input && input.checked; });
      if (chips) {
        chips.textContent = "";
        chosen.forEach(function (option) {
          var chip = document.createElement("li");
          chip.className = "chord-chip chord-pick__chip";
          chip.appendChild(document.createTextNode(nameOf(option)));
          var remove = document.createElement("button");
          remove.type = "button";
          remove.className = "chord-pick__remove";
          remove.setAttribute("aria-label", "Remove " + nameOf(option));
          remove.innerHTML = '<svg aria-hidden="true" focusable="false" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"></path></svg>';
          remove.addEventListener("click", function () {
            var place = chosen.indexOf(option);
            var input = control(option);
            input.checked = false;
            input.dispatchEvent(new Event("change", { bubbles: true }));
            var left = all(chips, "button");
            (left[Math.min(place, left.length - 1)] || summary).focus();
          });
          chip.appendChild(remove);
          chips.appendChild(chip);
        });
        label.textContent = chosen.length ? chosen.length + " chosen" : placeholder;
      } else if (placeholder !== null) {
        label.textContent = chosen.length ? nameOf(chosen[0]) : placeholder;
      }
    }

    /* ---- Search ---- */
    function filter() {
      var query = words(search.value).toLowerCase();
      options.forEach(function (option) { option.hidden = query !== "" && nameOf(option).toLowerCase().indexOf(query) < 0; });
      all(pick, "[data-pick-group]").forEach(function (group) {
        group.hidden = !group.querySelector("[data-pick-option]:not([hidden])");
      });
      none.hidden = shown().length > 0;
    }
    if (search) {
      search.closest("[data-pick-search]").hidden = false;
      search.addEventListener("input", filter);
      /* The clear button empties the box itself (components.js). */
      search.parentNode.addEventListener("click", function (event) { if (event.target !== search) window.setTimeout(filter, 0); });
    }

    details.addEventListener("toggle", function () {
      if (!details.open || !search) return;
      search.value = "";
      search.dispatchEvent(new Event("input"));
      search.focus();
      pick.querySelector(".chord-pick__panel").scrollIntoView({ block: "nearest" });
    });

    /* ---- Picking ---- */
    pick.addEventListener("change", function (event) {
      if (event.target === search) return;
      sync();
      if (!many && event.target.type === "radio") close(true);
    });

    function choose(option) {
      var target = control(option);
      target.click();
      /* An already chosen radio button changes nothing, but picking it is still an answer. */
      if (target.type === "radio") close(true);
    }

    pick.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && details.open) {
        event.preventDefault();
        event.stopPropagation();
        close(true);
        return;
      }
      if (!details.open || event.target.closest("[data-pick-chosen]")) return;
      var list = shown();
      var here = list.findIndex(function (option) { return option.contains(event.target); });
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        var next = here + (event.key === "ArrowDown" ? 1 : -1);
        if (next < 0 && search) search.focus();
        else if (list[next]) control(list[next]).focus();
      } else if (event.key === "Enter") {
        if (event.target === search) {
          /* Never sends the form; with one match left, picks it. */
          event.preventDefault();
          if (list.length === 1) choose(list[0]);
          else if (list[0]) control(list[0]).focus();
        } else if (here >= 0 && list[here].querySelector("input")) {
          event.preventDefault();
          choose(list[here]);
        }
      }
    });

    /* ---- Leaving ---- */
    document.addEventListener("click", function (event) { if (details.open && !event.composedPath().includes(pick)) close(false); });
    pick.addEventListener("focusout", function (event) { if (event.relatedTarget && !pick.contains(event.relatedTarget)) close(false); });
    var form = pick.closest("form");
    if (form) form.addEventListener("reset", function () { window.setTimeout(sync, 0); });
    window.addEventListener("pageshow", sync);
    sync();
  }

  function setUpNote(note) {
    var select = note.parentNode.querySelector("select");
    if (!select || note._ready) return;
    note._ready = true;
    function sync() {
      var option = select.options[select.selectedIndex];
      var text = (option && option.getAttribute("data-note")) || "";
      if (note.textContent !== text) note.textContent = text;
    }
    select.addEventListener("change", sync);
    window.addEventListener("pageshow", sync);
    sync();
  }

  function start(root) {
    all(root, "[data-pick]").forEach(setUpPick);
    all(root, "[data-select-note]").forEach(setUpNote);
  }
  document.addEventListener("htmx:afterSwap", function (event) { start(event.target); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { start(document); }); else start(document);
})();

// A church profile's own script (church/homepage.html, loaded with defer).
// It turns the sections into tabs and clamps long texts behind Read more.
// Without it every section shows, one under another, with its full text.
(function () {
  "use strict";

  // Again when the church's content is brought up to date in place (profile_edit.js, UI/UX v5).
  document.addEventListener("chord:content", function (event) {
    if (event.detail && event.detail.root && event.detail.root.id === "pf-main") setUp();
  });
  setUp();

  function setUp() {
    // --- Read more ------------------------------------------------------------
    document.querySelectorAll("[data-more]").forEach(function (button) {
      var target = document.getElementById(button.getAttribute("data-more"));
      if (!target) return;
      target.classList.add("pf-clamped");
      button.hidden = false;
      button.addEventListener("click", function () {
        var open = target.classList.toggle("pf-clamped") === false;
        button.setAttribute("aria-expanded", String(open));
        button.textContent = open ? "Read less" : "Read more";
      });
    });

    // --- Tabs -------------------------------------------------------------------
    var list = document.querySelector(".pf-tabs");
    if (!list) return;
    var tabs = Array.prototype.slice.call(list.querySelectorAll('[role="tab"]'));
    if (tabs.length < 2) return; // one section: no tabs needed, it just shows
    list.hidden = false;

    function select(tab, focus) {
      tabs.forEach(function (other) {
        var on = other === tab;
        other.setAttribute("aria-selected", String(on));
        other.tabIndex = on ? 0 : -1;
        document.getElementById(other.getAttribute("aria-controls")).hidden = !on;
      });
      if (focus) tab.focus();
    }
    tabs.forEach(function (tab, index) {
      tab.addEventListener("click", function () { select(tab); });
      tab.addEventListener("keydown", function (event) {
        var step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
        if (event.key === "Home") step = -index;
        if (event.key === "End") step = tabs.length - 1 - index;
        if (step === undefined) return;
        event.preventDefault();
        select(tabs[(index + step + tabs.length) % tabs.length], true);
      });
    });
    // A link to something inside a section (#pf-calendar) opens that section.
    var wanted = location.hash.length > 1 && document.getElementById(location.hash.slice(1));
    var at = wanted && tabs.filter(function (tab) { return document.getElementById(tab.getAttribute("aria-controls")).contains(wanted); })[0];
    select(at || tabs[0]);
  }
})();

/* The calendar (UI/UX v6): choosing a marked day shows only that day's services and opens them; "Show the whole
 * month" brings the rest back. Delegated, so it works after the month changes in place. */
(function () {
  "use strict";
  function show(box, date) {
    var label = "";
    box.querySelectorAll("[data-cal-date]").forEach(function (item) {
      var on = !date || item.getAttribute("data-cal-date") === date;
      item.hidden = !on;
      var details = item.querySelector("details");
      if (details) details.open = !!date && on;
      if (date && on) label = item.getAttribute("data-cal-label");
    });
    box.querySelectorAll("[data-cal-day]").forEach(function (day) {
      if (day.getAttribute("data-cal-day") === date) day.setAttribute("aria-current", "date"); else day.removeAttribute("aria-current");
    });
    var heading = box.querySelector("[data-cal-heading]"), all = box.querySelector("[data-cal-all]");
    if (heading) heading.textContent = label || heading.getAttribute("data-month");
    if (all) all.hidden = !date;
  }
  document.addEventListener("click", function (event) {
    var day = event.target.closest && event.target.closest("[data-cal-day]");
    var all = event.target.closest && event.target.closest("[data-cal-all]");
    if (!day && !all) return;
    var box = (day || all).closest("#pf-calendar");
    if (!box) return;
    event.preventDefault();
    show(box, day ? day.getAttribute("data-cal-day") : null);
    if (day) {
      var first = box.querySelector("[data-cal-date]:not([hidden]) summary");
      if (first) { first.focus({ preventScroll: true }); first.scrollIntoView({ block: "nearest" }); }
    }
  });
})();

/* The page's messages as toasts (28 Nov 2026): each leaves after five seconds or when dismissed.
 * They slide in from the top (profile.css); reduced motion skips the movement. */
(function () {
  "use strict";
  function arm(toast) {
    var gone = function () { toast.classList.add("is-leaving"); window.setTimeout(function () { toast.remove(); }, 260); };
    var timer = window.setTimeout(gone, 5000);
    var close = toast.querySelector("[data-toast-close]");
    if (close) close.addEventListener("click", function () { window.clearTimeout(timer); gone(); });
  }
  function start() { document.querySelectorAll(".pf-toast").forEach(arm); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

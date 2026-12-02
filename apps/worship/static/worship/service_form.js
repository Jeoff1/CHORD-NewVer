// A new worship service's date and time (the owner, 28 Nov 2026): the form
// arrives with the chosen template's next usual day and time filled in.
// Choosing another template fills in that template's, until the person
// changes the date or time themselves; after that their choice stays.
// Delegated on the document (UI/UX v5), so it works the same when the form
// opens in a pop-up (static/js/form_modal.js) as on its own page; loaded
// once however often the form is shown.
(function () {
  "use strict";
  if (window.chordServiceForm) return;
  window.chordServiceForm = true;

  document.addEventListener("input", function (event) {
    var box = event.target;
    if (box.id !== "id_starts_at_0" && box.id !== "id_starts_at_1") return;
    if (box.form) box.form.setAttribute("data-time-chosen", "");
  });

  document.addEventListener("change", function (event) {
    var template = event.target;
    if (template.id !== "id_template" || !template.form) return;
    var form = template.form;
    if (form.hasAttribute("data-time-chosen")) return;
    var date = form.querySelector("#id_starts_at_0");
    var time = form.querySelector("#id_starts_at_1");
    var option = template.options[template.selectedIndex];
    var next = option && option.getAttribute("data-next-start");
    if (!date || !time || !next) return;
    var parts = next.split("T");
    date.value = parts[0];
    time.value = parts[1];
  });
})();

/* CHORD's file upload (core/widgets/file_input.html; UI/UX owner, 29 Nov 2026): shows the chosen file's name
 * and size, and for an image a preview in place of the current thumbnail; choosing a file undoes Remove.
 * Delegated on the document, so it also works on content loaded later (the Settings modal). Loaded by
 * every file widget, so it guards against running twice. Nothing here decides anything: the server
 * validates the file. */
(function () {
  "use strict";
  if (window.chordFileInputs) return;
  window.chordFileInputs = true;

  function size(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return Math.round(bytes / 1024) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  document.addEventListener("change", function (event) {
    var input = event.target;
    if (!input.matches || !input.matches('.chord-file input[type="file"]')) return;
    var box = input.closest("[data-chord-file]");
    var chosen = box.querySelector("[data-file-chosen]");
    var file = input.files && input.files[0];
    box.classList.toggle("has-chosen", !!file);
    chosen.textContent = file ? file.name + " · " + size(file.size) : "No file chosen";
    if (!file) return;
    var remove = box.querySelector('.chord-file__remove input[type="checkbox"]');
    if (remove) remove.checked = false;
    if (!/^image\//.test(file.type)) return;
    var thumb = box.querySelector("[data-file-thumb]");
    if (!thumb) {
      thumb = document.createElement("img");
      thumb.className = "chord-file__thumb chord-file__thumb--new";
      thumb.alt = "";
      thumb.setAttribute("data-file-thumb", "");
      box.querySelector(".chord-file__pick").prepend(thumb);
    }
    if (/logo/.test(input.name)) thumb.classList.add("chord-file__thumb--round");
    thumb.src = URL.createObjectURL(file);
    thumb.classList.remove("is-new");
    void thumb.offsetWidth;
    thumb.classList.add("is-new");
  });
})();

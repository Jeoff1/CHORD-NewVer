/* Crop before upload (UI/UX owner, 29 Nov 2026; after Facebook's profile-picture positioning): a file input
 * with data-crop="logo" (a circle guide, saved at 512 × 512 px) or data-crop="banner" (a 3:1 guide, saved
 * at 1920 × 640 px) opens this dialog when a PNG, JPEG or WebP image is chosen. Drag to move it, zoom with
 * the slider, the buttons, the mouse wheel or + and -; the arrow keys move it; Reset centres it again.
 * "Use photo" draws the chosen area on a canvas and puts that image in the same input, then lets the
 * page carry on as before (its preview, its upload, its validation); Cancel clears the choice. GIFs and
 * other files go through untouched. No library; nothing is sent anywhere until the page's own form is.
 * Loaded by several templates, so it guards against running twice. */
(function () {
  "use strict";
  if (window.chordImageCrop) return;
  window.chordImageCrop = true;

  var KINDS = {
    logo: { w: 512, h: 512, round: true, title: "Position your logo", note: "Saved as a 512 × 512 px square; it shows as a circle." },
    banner: { w: 1920, h: 640, round: false, title: "Position your cover photo", note: "Saved at 1920 × 640 px (3:1)." },
  };
  var CROPPABLE = /^image\/(png|jpeg|webp)$/;
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var dialog, stage, img, guide, zoomInput, titleEl, noteEl;
  var state = null;

  function build() {
    dialog = document.createElement("dialog");
    dialog.className = "chord-crop";
    dialog.setAttribute("aria-labelledby", "chord-crop-title");
    dialog.innerHTML =
      '<div class="chord-crop__head"><h2 class="chord-crop__title" id="chord-crop-title"></h2>' +
      '<button type="button" class="chord-crop__x" data-crop-cancel aria-label="Cancel">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.3 6.3a1 1 0 0 1 1.4 0L12 10.6l4.3-4.3a1 1 0 1 1 1.4 1.4L13.4 12l4.3 4.3a1 1 0 0 1-1.4 1.4L12 13.4l-4.3 4.3a1 1 0 0 1-1.4-1.4l4.3-4.3-4.3-4.3a1 1 0 0 1 0-1.4z"/></svg></button></div>' +
      '<div class="chord-crop__stage" tabindex="0" aria-label="Image position. Drag, or use the arrow keys; + and - zoom."><img class="chord-crop__img" alt="" draggable="false"><span class="chord-crop__guide" aria-hidden="true"></span></div>' +
      '<p class="chord-crop__hint">Drag to reposition. Zoom to fit the part you want.</p>' +
      '<div class="chord-crop__zoom"><button type="button" class="chord-crop__step" data-crop-zoom="-1" aria-label="Zoom out">−</button>' +
      '<input type="range" min="1" max="4" step="0.01" value="1" aria-label="Zoom" data-crop-range>' +
      '<button type="button" class="chord-crop__step" data-crop-zoom="1" aria-label="Zoom in">+</button></div>' +
      '<p class="chord-crop__note"></p>' +
      '<div class="chord-crop__foot"><button type="button" class="btn btn-link chord-crop__reset" data-crop-reset>Reset</button>' +
      '<span class="chord-crop__spacer"></span><button type="button" class="btn btn-outline-secondary" data-crop-cancel>Cancel</button>' +
      '<button type="button" class="btn btn-primary" data-crop-ok>Use photo</button></div>';
    document.body.appendChild(dialog);
    stage = dialog.querySelector(".chord-crop__stage");
    img = dialog.querySelector(".chord-crop__img");
    guide = dialog.querySelector(".chord-crop__guide");
    zoomInput = dialog.querySelector("[data-crop-range]");
    titleEl = dialog.querySelector(".chord-crop__title");
    noteEl = dialog.querySelector(".chord-crop__note");

    dialog.querySelectorAll("[data-crop-cancel]").forEach(function (b) { b.addEventListener("click", cancel); });
    dialog.addEventListener("cancel", function (event) { event.preventDefault(); cancel(); });
    dialog.querySelector("[data-crop-ok]").addEventListener("click", confirm);
    dialog.querySelector("[data-crop-reset]").addEventListener("click", function () { setZoom(1, true); });
    dialog.querySelectorAll("[data-crop-zoom]").forEach(function (b) {
      b.addEventListener("click", function () { setZoom(state.zoom + 0.2 * +b.getAttribute("data-crop-zoom")); });
    });
    zoomInput.addEventListener("input", function () { setZoom(+zoomInput.value); });

    var drag = null;
    stage.addEventListener("pointerdown", function (event) {
      if (!state) return;
      drag = { id: event.pointerId, x: event.clientX, y: event.clientY, ox: state.x, oy: state.y };
      stage.setPointerCapture(event.pointerId);
      stage.classList.add("is-dragging");
    });
    stage.addEventListener("pointermove", function (event) {
      if (!drag || event.pointerId !== drag.id) return;
      state.x = drag.ox + (event.clientX - drag.x);
      state.y = drag.oy + (event.clientY - drag.y);
      draw();
    });
    function endDrag() { drag = null; stage.classList.remove("is-dragging"); }
    stage.addEventListener("pointerup", endDrag);
    stage.addEventListener("pointercancel", endDrag);
    stage.addEventListener("wheel", function (event) {
      if (!state) return;
      event.preventDefault();
      setZoom(state.zoom - event.deltaY * 0.0015);
    }, { passive: false });
    stage.addEventListener("keydown", function (event) {
      if (!state) return;
      var step = event.shiftKey ? 40 : 10, moved = true;
      if (event.key === "ArrowLeft") state.x += step;
      else if (event.key === "ArrowRight") state.x -= step;
      else if (event.key === "ArrowUp") state.y += step;
      else if (event.key === "ArrowDown") state.y -= step;
      else if (event.key === "+" || event.key === "=") setZoom(state.zoom + 0.1);
      else if (event.key === "-") setZoom(state.zoom - 0.1);
      else moved = false;
      if (moved) { event.preventDefault(); draw(); }
    });
  }

  /* The guide is the stage's inner area (a padding all round shows the rest of the image, dimmed). */
  function layout(kind) {
    var pad = 28, vw = Math.min(window.innerWidth, 900);
    var gw, gh;
    if (kind.round) { gw = gh = Math.max(180, Math.min(320, vw - 120)); }
    else { gw = Math.max(240, Math.min(660, vw - 90)); gh = Math.round(gw / 3); }
    stage.style.width = gw + pad * 2 + "px";
    stage.style.height = gh + pad * 2 + "px";
    guide.style.left = guide.style.top = pad + "px";
    guide.style.width = gw + "px";
    guide.style.height = gh + "px";
    guide.classList.toggle("is-round", kind.round);
    return { pad: pad, gw: gw, gh: gh };
  }

  function clamp() {
    var s = state, dw = s.nw * s.base * s.zoom, dh = s.nh * s.base * s.zoom;
    s.x = Math.min(0, Math.max(s.box.gw - dw, s.x));
    s.y = Math.min(0, Math.max(s.box.gh - dh, s.y));
    return { dw: dw, dh: dh };
  }
  function draw() {
    var size = clamp();
    img.style.width = size.dw + "px";
    img.style.height = size.dh + "px";
    img.style.transform = "translate(" + (state.box.pad + state.x) + "px," + (state.box.pad + state.y) + "px)";
    zoomInput.value = state.zoom;
  }
  function setZoom(zoom, recentre) {
    var s = state, before = s.zoom;
    zoom = Math.min(4, Math.max(1, zoom));
    var cx = s.box.gw / 2, cy = s.box.gh / 2;
    if (recentre) {
      s.zoom = zoom;
      s.x = (s.box.gw - s.nw * s.base * zoom) / 2;
      s.y = (s.box.gh - s.nh * s.base * zoom) / 2;
    } else {
      // Keep the point under the guide's centre where it is.
      s.x = cx - (cx - s.x) * (zoom / before);
      s.y = cy - (cy - s.y) * (zoom / before);
      s.zoom = zoom;
    }
    draw();
  }

  function open(input, file, kindName) {
    if (!dialog) build();
    var kind = KINDS[kindName];
    var url = URL.createObjectURL(file);
    titleEl.textContent = kind.title;
    noteEl.textContent = kind.note;
    var box = layout(kind);
    img.onload = function () {
      var nw = img.naturalWidth, nh = img.naturalHeight;
      state = { input: input, file: file, kind: kind, url: url, nw: nw, nh: nh, box: box, zoom: 1, x: 0, y: 0,
                base: Math.max(box.gw / nw, box.gh / nh) };
      setZoom(1, true);
    };
    img.onerror = function () { URL.revokeObjectURL(url); pass(input); };
    img.src = url;
    dialog.classList.remove("is-closing");
    dialog.showModal();
    stage.focus({ preventScroll: true });
  }
  function shut() {
    dialog.classList.add("is-closing");
    window.setTimeout(function () {
      dialog.classList.remove("is-closing");
      if (dialog.open) dialog.close();
      if (state) URL.revokeObjectURL(state.url);
      state = null;
    }, reduced ? 0 : 150);
  }
  function pass(input) {
    // Let the page handle the file it now holds, as if it had just been chosen.
    input._chordCropped = true;
    input.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function cancel() {
    if (!state) { if (dialog.open) dialog.close(); return; }
    var input = state.input;
    input.value = "";
    shut();
    input.focus({ preventScroll: true });
  }
  function confirm() {
    if (!state) return;
    var s = state, kind = s.kind, scale = s.base * s.zoom;
    var canvas = document.createElement("canvas");
    canvas.width = kind.w;
    canvas.height = kind.h;
    var ctx = canvas.getContext("2d");
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, -s.x / scale, -s.y / scale, s.box.gw / scale, s.box.gh / scale, 0, 0, kind.w, kind.h);
    var type = s.file.type === "image/jpeg" ? "image/jpeg" : (s.file.type === "image/webp" ? "image/webp" : "image/png");
    canvas.toBlob(function (blob) {
      var input = s.input;
      if (blob && window.DataTransfer) {
        try {
          if (blob.type !== type) type = blob.type;
          var ext = type.split("/")[1].replace("jpeg", "jpg");
          var name = s.file.name.replace(/\.[^.]+$/, "") + "." + ext;
          var transfer = new DataTransfer();
          transfer.items.add(new File([blob], name, { type: type, lastModified: Date.now() }));
          input.files = transfer.files;
        } catch (e) { /* keep the original file */ }
      }
      shut();
      pass(input);
    }, type, 0.92);
  }

  document.addEventListener("change", function (event) {
    var input = event.target;
    if (!input.matches || !input.matches('input[type="file"][data-crop]')) return;
    if (input._chordCropped) { input._chordCropped = false; return; }
    var file = input.files && input.files[0];
    var kind = input.getAttribute("data-crop");
    if (!file || !KINDS[kind] || !CROPPABLE.test(file.type) || typeof HTMLDialogElement === "undefined") return;
    // Hold the page's own handling until the image is positioned.
    event.stopImmediatePropagation();
    open(input, file, kind);
  }, true);
})();

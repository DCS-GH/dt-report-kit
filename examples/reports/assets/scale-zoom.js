/* dt-report-kit: click a diagram or picture to open it full-screen. Mouse wheel or pinch zooms at the pointer, drag moves,
   double-click zooms in, + / - / 0 zoom from the keyboard, Esc closes. A link to "<page>.html#fig-<hash>" opens that diagram
   enlarged (the Word version links each diagram that way). No dependencies; publish.py inlines this file into every page. */
(function () {
  "use strict";
  var SEL = "main figure > svg, main figure > img, main p > img";
  var dlg, stage, content, level, s = 1, x = 0, y = 0, w = 0, h = 0, drag = null;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function apply() {
    content.style.transform = "translate(" + x + "px," + y + "px) scale(" + s + ")";
    level.textContent = Math.round(s * 100) + " %";
  }
  function fit() {
    var r = stage.getBoundingClientRect();
    s = Math.min(r.width / w, r.height / h) * 0.95;
    x = (r.width - w * s) / 2; y = (r.height - h * s) / 2;
    apply();
  }
  function actual() {
    var r = stage.getBoundingClientRect();
    s = 1; x = (r.width - w) / 2; y = (r.height - h) / 2;
    apply();
  }
  function zoomAt(f, cx, cy) {
    var ns = Math.max(0.05, Math.min(s * f, 20));
    x = cx - (cx - x) * ns / s; y = cy - (cy - y) * ns / s; s = ns;
    apply();
  }
  function zoomCentre(f) {
    var r = stage.getBoundingClientRect();
    zoomAt(f, r.width / 2, r.height / 2);
  }
  function build() {
    dlg = el("dialog", "dt-zoom");
    dlg.setAttribute("aria-label", "Enlarged view");
    var bar = el("div", "dt-zoom-bar");
    bar.appendChild(el("span", "dt-zoom-hint", "Wheel or pinch to zoom · drag to move · Esc to close"));
    function button(text, title, fn) {
      var b = el("button", "dt-zoom-btn", text);
      b.type = "button"; b.title = title; b.setAttribute("aria-label", title);
      b.addEventListener("click", fn);
      bar.appendChild(b);
    }
    button("\u2212", "Zoom out", function () { zoomCentre(1 / 1.25); });
    level = el("span", "dt-zoom-level");
    bar.appendChild(level);
    button("+", "Zoom in", function () { zoomCentre(1.25); });
    button("Fit", "Fit to window", fit);
    button("100 %", "Actual size", actual);
    button("\u2715", "Close", function () { dlg.close(); });
    stage = el("div", "dt-zoom-stage");
    content = el("div", "dt-zoom-content");
    stage.appendChild(content);
    dlg.appendChild(bar); dlg.appendChild(stage);
    document.body.appendChild(dlg);

    stage.addEventListener("wheel", function (e) {
      e.preventDefault();
      var r = stage.getBoundingClientRect();
      zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
    stage.addEventListener("pointerdown", function (e) {
      drag = { px: e.clientX, py: e.clientY, x: x, y: y };
      stage.setPointerCapture(e.pointerId);
      stage.classList.add("dragging");
    });
    stage.addEventListener("pointermove", function (e) {
      if (!drag) return;
      x = drag.x + e.clientX - drag.px; y = drag.y + e.clientY - drag.py;
      apply();
    });
    function end() { drag = null; stage.classList.remove("dragging"); }
    stage.addEventListener("pointerup", end);
    stage.addEventListener("pointercancel", end);
    stage.addEventListener("dblclick", function (e) {
      var r = stage.getBoundingClientRect();
      zoomAt(2, e.clientX - r.left, e.clientY - r.top);
    });
    dlg.addEventListener("keydown", function (e) {
      if (e.key === "+" || e.key === "=") zoomCentre(1.25);
      else if (e.key === "-") zoomCentre(1 / 1.25);
      else if (e.key === "0") fit();
    });
    window.addEventListener("resize", function () { if (dlg.open) fit(); });
    dlg.addEventListener("close", function () {
      content.textContent = "";
      if (location.hash.indexOf("#fig-") === 0 && history.replaceState) history.replaceState(null, "", location.pathname + location.search);
    });
  }
  function naturalSize(node) {
    if (node.tagName.toLowerCase() === "img") return [node.naturalWidth || node.width, node.naturalHeight || node.height];
    var vb = node.viewBox && node.viewBox.baseVal;
    if (vb && vb.width && vb.height) return [vb.width, vb.height];
    var b = node.getBoundingClientRect();
    return [b.width, b.height];
  }
  function open(node) {
    if (!dlg) build();
    var wh = naturalSize(node);
    w = wh[0] || 1; h = wh[1] || 1;
    var c = node.cloneNode(true);
    c.removeAttribute("style");
    if (c.tagName.toLowerCase() === "svg") { c.setAttribute("width", w); c.setAttribute("height", h); }
    c.style.width = w + "px"; c.style.height = h + "px"; c.style.maxWidth = "none";
    content.textContent = "";
    content.style.width = w + "px"; content.style.height = h + "px";
    content.appendChild(c);
    dlg.showModal();
    fit();
  }
  function init() {
    var nodes = document.querySelectorAll(SEL);
    Array.prototype.forEach.call(nodes, function (n) {
      if (n.closest("a")) return;
      var host = n.closest("figure") || n;
      if (host.classList.contains("dt-zoomable")) return;
      host.classList.add("dt-zoomable");
      host.setAttribute("tabindex", "0");
      host.setAttribute("role", "button");
      host.setAttribute("aria-label", "Enlarge " + (n.getAttribute("alt") || "diagram"));
      host.title = "Click to enlarge";
      host.addEventListener("click", function (e) { if (!e.target.closest("a")) open(n); });
      host.addEventListener("keydown", function (e) {
        if (e.target === host && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); open(n); }
      });
    });
    fromHash();
    window.addEventListener("hashchange", fromHash);
  }
  function fromHash() {
    var m = /^#fig-([0-9a-f]{16})$/.exec(location.hash);
    if (!m || (dlg && dlg.open)) return;
    var f = document.querySelector('figure[data-mermaid="' + m[1] + '"]');
    var t = f && f.querySelector(":scope > svg, :scope > img");
    if (t) { f.scrollIntoView(); open(t); }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();

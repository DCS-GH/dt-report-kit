/* dt-report-kit walkthrough player (kit-owned; see references/design-system.md "Walkthrough").
   Drives <figure class="mermaid-figure walkthrough"> produced by scripts/filters/mermaid.lua: one step at a time, the step's
   edges and nodes highlighted in the inlined Mermaid SVG, a packet travelling along each active edge, Back / Replay /
   Play all / Next. No dependencies; inlined into the standalone HTML by kitlib.make_standalone. Honours
   prefers-reduced-motion (highlight only, no packet). Without this script every step is simply listed beside the diagram. */
(function () {
  "use strict";
  var REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var PACKET_MS = 1100, STEP_MS = 2600, SVG = "http://www.w3.org/2000/svg", XLINK = "http://www.w3.org/1999/xlink";

  function edgePaths(svg, id) {
    var out = [], all = svg.querySelectorAll("path[data-id], path[id]");
    for (var i = 0; i < all.length; i++) {
      var p = all[i], pid = p.getAttribute("id") || "";
      if (p.getAttribute("data-id") === id || pid === id || /-/.test(pid) && pid.slice(pid.lastIndexOf("-") + 1) === id && /^mmd-/.test(pid)) out.push(p);
    }
    return out;
  }

  function nodeGroups(svg, id) {
    var out = [], all = svg.querySelectorAll("g[id]"), re = new RegExp("-(flowchart|graph)-" + id.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "-\\d+$");
    for (var i = 0; i < all.length; i++) if (re.test(all[i].getAttribute("id"))) out.push(all[i]);
    return out;
  }

  function targetNode(svg, path) {
    try {
      var len = path.getTotalLength(), pt = path.getPointAtLength(len).matrixTransform(path.getScreenCTM());
      var groups = svg.querySelectorAll("g.node, g.icon-shape"), best = null, bestD = Infinity;
      for (var i = 0; i < groups.length; i++) {
        var r = groups[i].getBoundingClientRect(), pad = 10;
        if (pt.x < r.left - pad || pt.x > r.right + pad || pt.y < r.top - pad || pt.y > r.bottom + pad) continue;
        var d = Math.hypot(pt.x - (r.left + r.right) / 2, pt.y - (r.top + r.bottom) / 2);
        if (d < bestD) { bestD = d; best = groups[i]; }
      }
      return best;
    } catch (e) { return null; }
  }

  function clearClass(root, cls) {
    var els = root.querySelectorAll("." + cls);
    for (var i = 0; i < els.length; i++) els[i].classList.remove(cls);
  }

  function packetOn(svg, path, delayMs) {
    if (REDUCED) return;
    if (!path.id) path.id = "wt-edge-" + Math.random().toString(36).slice(2);
    var c = document.createElementNS(SVG, "circle");
    c.setAttribute("class", "wt-packet"); c.setAttribute("r", "6"); c.setAttribute("opacity", "0");
    var am = document.createElementNS(SVG, "animateMotion");
    am.setAttribute("dur", PACKET_MS + "ms"); am.setAttribute("fill", "freeze"); am.setAttribute("begin", "indefinite");
    am.setAttribute("calcMode", "spline"); am.setAttribute("keyTimes", "0;1"); am.setAttribute("keySplines", "0.4 0 0.2 1");
    var mp = document.createElementNS(SVG, "mpath");
    mp.setAttributeNS(XLINK, "xlink:href", "#" + path.id); mp.setAttribute("href", "#" + path.id);
    am.appendChild(mp);
    var fade = document.createElementNS(SVG, "animate");
    fade.setAttribute("attributeName", "opacity"); fade.setAttribute("values", "0;1;1;0"); fade.setAttribute("keyTimes", "0;0.08;0.9;1");
    fade.setAttribute("dur", PACKET_MS + "ms"); fade.setAttribute("fill", "freeze"); fade.setAttribute("begin", "indefinite");
    c.appendChild(am); c.appendChild(fade);
    // the packet must sit in the same coordinate space as the edge: the edge path's parent group (edges live inside <g class="root">)
    (path.parentNode || svg).appendChild(c);
    var start = function () {
      if (typeof am.beginElement !== "function") return;
      am.beginElement(); fade.beginElement();
      setTimeout(function () { if (c.parentNode) c.parentNode.removeChild(c); }, PACKET_MS + 60);
    };
    setTimeout(start, delayMs);
  }

  function Player(fig) {
    var self = this;
    this.fig = fig;
    this.svg = fig.querySelector(".wt-stage svg");
    this.steps = Array.prototype.slice.call(fig.querySelectorAll(".wt-step"));
    this.counter = fig.querySelector(".wt-counter");
    this.controls = fig.querySelector(".wt-controls");
    this.btn = { prev: fig.querySelector(".wt-prev"), next: fig.querySelector(".wt-next"), replay: fig.querySelector(".wt-replay"), play: fig.querySelector(".wt-play") };
    this.i = 0; this.timer = null; this.packets = [];
    if (!this.svg || !this.steps.length) return;
    fig.classList.add("wt-ready");
    this.controls.removeAttribute("hidden");
    var list = fig.querySelector(".wt-steps");
    list.setAttribute("aria-live", "polite");
    fig.setAttribute("tabindex", "0");
    this.dots = document.createElement("div"); this.dots.className = "wt-dots"; this.dots.setAttribute("role", "tablist");
    this.steps.forEach(function (_, k) {
      var d = document.createElement("button"); d.type = "button"; d.className = "wt-dot"; d.setAttribute("role", "tab");
      d.setAttribute("aria-label", "Step " + (k + 1)); d.addEventListener("click", function () { self.stop(); self.go(k); });
      self.dots.appendChild(d);
    });
    this.controls.parentNode.insertBefore(this.dots, this.controls);
    this.btn.prev.addEventListener("click", function () { self.stop(); self.go(self.i - 1); });
    this.btn.next.addEventListener("click", function () { self.stop(); self.go(self.i + 1); });
    this.btn.replay.addEventListener("click", function () { self.stop(); self.go(self.i, true); });
    this.btn.play.addEventListener("click", function () { self.timer ? self.stop() : self.play(); });
    fig.addEventListener("keydown", function (e) {
      if (e.target.tagName === "BUTTON" && e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      if (e.key === "ArrowRight") { self.stop(); self.go(self.i + 1); e.preventDefault(); }
      else if (e.key === "ArrowLeft") { self.stop(); self.go(self.i - 1); e.preventDefault(); }
      else if (e.key === " " && e.target === fig) { self.timer ? self.stop() : self.play(); e.preventDefault(); }
    });
    this.go(0, false);
    if (fig.getAttribute("data-walkthrough") === "autoplay" && !REDUCED) {
      // start when the figure scrolls into view, not on page load
      if ("IntersectionObserver" in window) {
        var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); self.play(); } }, { threshold: 0.5 });
        io.observe(fig);
      } else this.play();
    }
  }

  Player.prototype.go = function (k, animate) {
    var n = this.steps.length; if (k < 0 || k >= n) return;
    this.i = k; var step = this.steps[k], svg = this.svg, fig = this.fig;
    this.steps.forEach(function (s, j) { s.classList.toggle("is-active", j === k); });
    Array.prototype.forEach.call(this.dots.children, function (d, j) { d.classList.toggle("is-active", j === k); d.setAttribute("aria-selected", j === k ? "true" : "false"); d.classList.toggle("is-done", j < k); });
    this.counter.textContent = "Step " + (k + 1) + " of " + n;
    this.btn.prev.disabled = k === 0; this.btn.next.disabled = k === n - 1;
    clearClass(svg, "wt-active"); clearClass(svg, "wt-done");
    var old = svg.querySelectorAll(".wt-packet"); for (var i = 0; i < old.length; i++) old[i].parentNode.removeChild(old[i]);
    var edges = (step.getAttribute("data-edges") || "").split(/\s+/).filter(Boolean);
    var nodes = (step.getAttribute("data-nodes") || "").split(/\s+/).filter(Boolean);
    // earlier steps stay faintly marked so the path so far remains readable
    for (var j = 0; j < k; j++) {
      (this.steps[j].getAttribute("data-edges") || "").split(/\s+/).filter(Boolean).forEach(function (id) { edgePaths(svg, id).forEach(function (p) { p.classList.add("wt-done"); }); });
    }
    fig.classList.add("wt-playing");
    var delay = 0;
    edges.forEach(function (id) {
      var paths = edgePaths(svg, id);
      paths.forEach(function (p) { p.classList.add("wt-active"); if (animate !== false) packetOn(svg, p, delay); });
      if (paths.length) delay += PACKET_MS * 0.8;
    });
    nodes.forEach(function (id) { nodeGroups(svg, id).forEach(function (g) { g.classList.add("wt-active"); }); });
    // the node an active edge points at lights up as well (found by geometry: the arrow ends at the node's border)
    if (!nodes.length) edges.forEach(function (id) { edgePaths(svg, id).forEach(function (p) { var g = targetNode(svg, p); if (g) g.classList.add("wt-active"); }); });
    fig.classList.toggle("wt-has-edges", edges.length > 0);
  };

  Player.prototype.play = function () {
    var self = this;
    if (this.i >= this.steps.length - 1) this.go(0, true); else this.go(this.i, true);
    this.btn.play.textContent = "Pause"; this.btn.play.classList.add("is-playing");
    this.timer = setInterval(function () {
      if (self.i >= self.steps.length - 1) { self.stop(); return; }
      self.go(self.i + 1, true);
    }, STEP_MS);
  };

  Player.prototype.stop = function () {
    if (this.timer) clearInterval(this.timer);
    this.timer = null; this.btn.play.textContent = "Play all"; this.btn.play.classList.remove("is-playing");
  };

  function init() {
    var figs = document.querySelectorAll("figure.walkthrough");
    for (var i = 0; i < figs.length; i++) if (!figs[i].classList.contains("wt-ready")) new Player(figs[i]);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();

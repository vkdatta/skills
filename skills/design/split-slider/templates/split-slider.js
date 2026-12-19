/* split-slider.js — split-track slider with a bar handle (from Delluna's badge maker).
   Zero dependencies. Needs split-slider.css.

   1) Markup only:
        <div data-split-slider data-label="Size" data-min="10" data-max="100"
             data-step="1" data-value="50" data-unit="%"></div>
      Listen:   el.addEventListener("input", e => e.detail.value)
      Read/set: el.value  /  el.value = 70

   2) JS API (state lives in your code):
        const s = SplitSlider.create(host, { label, min, max, step, get, set, format });
        s.paint();   // call after you change state elsewhere
      label / min / max / format may be plain values or functions.
*/
(function (root) {
  "use strict";
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var val = function (v) { return typeof v === "function" ? v() : v; };
  var decimals = function (n) { var s = String(n); var i = s.indexOf("."); return i < 0 ? 0 : s.length - i - 1; };

  function create(host, o) {
    host.classList.add("ss-field");
    host.innerHTML =
      '<div class="ss-lab"><span></span><output></output></div>' +
      '<div class="ss-slider" role="slider" tabindex="0"><i class="a"></i><i class="b"></i><i class="t"></i></div>';
    var el = host.querySelector(".ss-slider");
    var lab = host.querySelector(".ss-lab span");
    var out = host.querySelector("output");
    var step = o.step || 1, dp = decimals(step);
    var fmt = o.format || function (v) { return v; };

    function set(v) {
      var snapped = Math.round(v / step) * step;
      o.set(+clamp(snapped, val(o.min), val(o.max)).toFixed(dp));
    }
    function at(e) {
      var r = el.getBoundingClientRect(), a = val(o.min), b = val(o.max);
      set(a + clamp((e.clientX - r.left) / r.width, 0, 1) * (b - a));
    }
    el.onpointerdown = function (e) { el.setPointerCapture(e.pointerId); at(e); };
    el.onpointermove = function (e) { if (el.hasPointerCapture(e.pointerId)) at(e); };
    el.onkeydown = function (e) {
      var d = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[e.key];
      if (d) { e.preventDefault(); set(o.get() + d * step); return; }
      if (e.key === "Home") { e.preventDefault(); set(val(o.min)); }
      if (e.key === "End") { e.preventDefault(); set(val(o.max)); }
    };

    function paint() {
      var a = val(o.min), b = val(o.max), v = o.get();
      el.style.setProperty("--p", clamp((v - a) / (b - a), 0, 1) * 100 + "%");
      lab.textContent = val(o.label) || "";
      out.textContent = fmt(v);
      el.setAttribute("aria-label", val(o.label) || "Slider");
      el.setAttribute("aria-valuemin", a);
      el.setAttribute("aria-valuemax", b);
      el.setAttribute("aria-valuenow", v);
    }
    paint();
    return { paint: paint, el: el };
  }

  /* declarative mode: <div data-split-slider ...> */
  function auto(scope) {
    (scope || document).querySelectorAll("[data-split-slider]:not([data-ss-ready])").forEach(function (host) {
      var d = host.dataset, unit = d.unit || "";
      var min = +(d.min || 0), max = +(d.max || 100), cur = +(d.value || min);
      var api = create(host, {
        label: d.label || "", min: min, max: max, step: +(d.step || 1),
        get: function () { return cur; },
        set: function (v) {
          if (v === cur) return;
          cur = v; api.paint();
          host.dispatchEvent(new CustomEvent("input", { bubbles: true, detail: { value: v } }));
        },
        format: function (v) { return v + unit; }
      });
      Object.defineProperty(host, "value", {
        get: function () { return cur; },
        set: function (v) { cur = clamp(+v, min, max); api.paint(); }
      });
      host.setAttribute("data-ss-ready", "");
    });
  }

  var SplitSlider = { create: create, auto: auto, clamp: clamp };
  if (typeof module === "object" && module.exports) module.exports = SplitSlider;
  root.SplitSlider = SplitSlider;
  if (typeof document !== "undefined") {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { auto(); });
    else auto();
  }
})(typeof window !== "undefined" ? window : this);

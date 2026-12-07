/* Theme toggle: honors the OS preference by default, remembers manual choice. */
(function () {
  "use strict";

  var root = document.documentElement;
  var btn = document.getElementById("theme-toggle");
  if (!btn) return;

  function isDark() { return root.getAttribute("data-theme") !== "light"; }

  function sync() {
    btn.setAttribute("aria-pressed", String(!isDark()));
    var label = isDark() ? "Switch to light theme" : "Switch to dark theme";
    btn.setAttribute("title", label);
    btn.setAttribute("aria-label", label);
  }

  btn.addEventListener("click", function () {
    var next = isDark() ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (e) { /* private mode */ }
    sync();
  });

  sync();
})();

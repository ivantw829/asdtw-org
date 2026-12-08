/* 倡議者名錄的身份與特質篩選（directory.html 三語）。
 * 沒有 JavaScript 時，篩選按鈕維持 hidden，頁面照常列出全部倡議者與盟友。
 * 按鈕是切換按鈕（aria-pressed），篩選結果以 role="status" 告知報讀器；焦點留在按下的按鈕上，不移動。
 * 選擇的特質寫進網址 ?trait=<代號>，重新整理、分享連結或上一頁時保留；不存任何資料、不連外部。
 */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var box = document.querySelector("[data-directory-filter]");
    if (!box) return;
    var cards = Array.prototype.slice.call(document.querySelectorAll(".profile-card[data-traits]"));
    if (!cards.length) return;
    var sections = Array.prototype.slice.call(document.querySelectorAll(".directory-section"));
    var buttons = Array.prototype.slice.call(box.querySelectorAll("button[data-trait]"));
    var status = box.querySelector("[data-directory-filter-status]");
    var keys = buttons.map(function (b) { return b.getAttribute("data-trait"); });
    var activeKey = null;
    var activeVt = null;
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");

    function current() {
      var m = /[?&]trait=([a-z0-9-]+)/.exec(window.location.search);
      return m && keys.indexOf(m[1]) !== -1 ? m[1] : "";
    }

    function apply(key, announce) {
      activeKey = key;
      var shown = 0;
      cards.forEach(function (li) {
        var list = (li.getAttribute("data-traits") || "").split(/\s+/);
        var hide = key !== "" && list.indexOf(key) === -1;
        li.hidden = hide;
        if (!hide) shown += 1;
      });
      sections.forEach(function (sec) {
        var anyVisible = Array.prototype.some.call(
          sec.querySelectorAll(".profile-card[data-traits]"),
          function (li) { return !li.hidden; }
        );
        sec.hidden = !anyVisible;
      });
      var label = "";
      buttons.forEach(function (b) {
        var on = b.getAttribute("data-trait") === key;
        b.setAttribute("aria-pressed", String(on));
        if (on) label = b.getAttribute("data-label");
      });
      if (announce && status) {
        var tpl = box.getAttribute(key ? "data-status" : "data-status-all");
        var msg = tpl.replace("{t}", label).replace("{n}", String(shown));
        status.textContent = "";
        window.setTimeout(function () { status.textContent = msg; }, 50);
      }
    }

    function switchTo(key) {
      if (key === activeKey) return;
      if (typeof document.startViewTransition === "function" && !(reduceMotion && reduceMotion.matches)) {
        var root = document.documentElement;
        root.setAttribute("data-vt", "filter");
        var vt = document.startViewTransition(function () { apply(key, true); });
        activeVt = vt;
        var clean = function () {
          if (activeVt === vt) {
            root.removeAttribute("data-vt");
            activeVt = null;
          }
        };
        vt.finished.then(clean, clean);
      } else {
        apply(key, true);
      }
    }

    box.addEventListener("click", function (e) {
      var btn = e.target.closest("button[data-trait]");
      if (!btn) return;
      var key = btn.getAttribute("data-trait");
      switchTo(key);
      var url = window.location.pathname + (key ? "?trait=" + key : "") + window.location.hash;
      try { window.history.replaceState(null, "", url); } catch (err) { /* 忽略 */ }
    });

    box.hidden = false;
    apply(current(), false);
  });
})();

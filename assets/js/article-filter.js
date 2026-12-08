/* 文章列表的分類篩選（articles.html 三語）。
 * 沒有 JavaScript 時，篩選按鈕維持 hidden，列表照常列出全部文章。
 * 按鈕是切換按鈕（aria-pressed），篩選結果以 role="status" 告知報讀器；焦點留在按下的按鈕上，不移動。
 * 選擇的分類寫進網址 ?category=<代號>，重新整理、分享連結或上一頁時保留；不存任何資料、不連外部。
 */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var box = document.querySelector("[data-article-filter]");
    if (!box) return;
    var list = box.parentNode.querySelector(".article-cards");
    if (!list) return;
    var buttons = Array.prototype.slice.call(box.querySelectorAll("button[data-category]"));
    var items = Array.prototype.slice.call(list.children);
    var status = box.querySelector("[data-article-filter-status]");
    var keys = buttons.map(function (b) { return b.getAttribute("data-category"); });
    var activeKey = null;
    var activeVt = null;
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");

    function current() {
      var m = /[?&]category=([a-z0-9-]+)/.exec(window.location.search);
      return m && keys.indexOf(m[1]) !== -1 ? m[1] : "";
    }

    function apply(key, announce) {
      activeKey = key;
      var shown = 0;
      items.forEach(function (li) {
        var hide = key !== "" && li.getAttribute("data-category") !== key;
        li.hidden = hide;
        if (!hide) shown += 1;
      });
      var label = "";
      buttons.forEach(function (b) {
        var on = b.getAttribute("data-category") === key;
        b.setAttribute("aria-pressed", String(on));
        if (on) label = b.getAttribute("data-label");
      });
      if (announce && status) {
        var tpl = box.getAttribute(key ? "data-status" : "data-status-all");
        var msg = tpl.replace("{c}", label).replace("{n}", String(shown));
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
      var btn = e.target.closest("button[data-category]");
      if (!btn) return;
      var key = btn.getAttribute("data-category");
      switchTo(key);
      var url = window.location.pathname + (key ? "?category=" + key : "") + window.location.hash;
      try { window.history.replaceState(null, "", url); } catch (err) { /* 忽略 */ }
    });

    box.hidden = false;
    apply(current(), false);
  });
})();

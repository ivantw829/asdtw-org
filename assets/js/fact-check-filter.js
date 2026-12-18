/* 外籍移工事實查核專區的主題與判定篩選（migrant-fact-check.html 三語）。
 * 沒有 JavaScript 時，篩選列維持 hidden，頁面照常列出全部說法，頁首的主題跳轉連結可用。
 * 有 JavaScript 時：篩選列取代主題跳轉連結；主題是一排切換按鈕（aria-pressed），判定是下拉選單，兩個條件同時成立才顯示。
 * 按鈕與選項的條數由這裡計算（在另一個條件目前的選擇下），頁面不必手動維護；有篩選時隱藏「先看這幾個數字」，結果緊接在篩選列下方。
 * 結果條數寫進 role="status"（畫面上也看得到），焦點不移動；沒有說法的主題區一併隱藏。
 * 選擇寫進網址 ?topic=<代號>&verdict=<代號>，重新整理、分享連結或上一頁時保留；不存任何資料、不連外部。
 */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var box = document.querySelector("[data-fact-filter]");
    if (!box) return;
    var cards = Array.prototype.slice.call(document.querySelectorAll(".claim-card[data-topic][data-verdict]"));
    if (!cards.length) return;
    var sections = Array.prototype.slice.call(document.querySelectorAll(".claim-section"));
    var topicButtons = Array.prototype.slice.call(box.querySelectorAll("button[data-filter-topic]"));
    var select = box.querySelector("select[data-filter-verdict]");
    var options = select ? Array.prototype.slice.call(select.options) : [];
    var status = box.querySelector("[data-fact-filter-status]");
    var empty = box.querySelector("[data-fact-empty]");
    var overview = document.querySelector("[data-fact-overview]");
    var jumps = document.querySelector("[data-fact-jumps]");
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
    var countFormat = box.getAttribute("data-count-format") || " ({n})";
    var state = { topic: null, verdict: null };
    var activeVt = null;

    var topicKeys = topicButtons.map(function (b) { return b.getAttribute("data-filter-topic"); });
    var verdictKeys = options.map(function (o) { return o.value; });

    function fromUrl(name, keys) {
      var m = new RegExp("[?&]" + name + "=([a-z0-9-]+)").exec(window.location.search);
      return m && keys.indexOf(m[1]) !== -1 ? m[1] : "";
    }

    function matches(card, topic, verdict) {
      return (topic === "" || card.getAttribute("data-topic") === topic) &&
        (verdict === "" || card.getAttribute("data-verdict") === verdict);
    }

    function count(topic, verdict) {
      var n = 0;
      cards.forEach(function (c) { if (matches(c, topic, verdict)) n += 1; });
      return n;
    }

    function fmt(n) { return countFormat.replace("{n}", String(n)); }

    /* 每個主題按鈕顯示「在目前的判定下」有幾條，每個判定選項顯示「在目前的主題下」有幾條；0 條的仍可選（結果會顯示提示） */
    function updateCounts() {
      topicButtons.forEach(function (b) {
        var span = b.querySelector("[data-count]");
        if (span) span.textContent = fmt(count(b.getAttribute("data-filter-topic"), state.verdict));
      });
      options.forEach(function (o) {
        o.textContent = o.getAttribute("data-label") + fmt(count(state.topic, o.value));
      });
    }

    function apply(topic, verdict, announce) {
      state.topic = topic;
      state.verdict = verdict;
      var shown = 0;
      cards.forEach(function (c) {
        var hide = !matches(c, topic, verdict);
        c.hidden = hide;
        if (!hide) shown += 1;
      });
      sections.forEach(function (sec) {
        sec.hidden = !sec.querySelector(".claim-card:not([hidden])");
      });
      if (overview) overview.hidden = topic !== "" || verdict !== "";
      if (empty) empty.hidden = shown !== 0;
      var tLabel = "";
      topicButtons.forEach(function (b) {
        var on = b.getAttribute("data-filter-topic") === topic;
        b.setAttribute("aria-pressed", String(on));
        if (on) tLabel = b.getAttribute("data-label");
      });
      var vLabel = "";
      if (select) {
        select.value = verdict;
        options.forEach(function (o) { if (o.value === verdict) vLabel = o.getAttribute("data-label"); });
      }
      updateCounts();
      if (status) {
        var msg = box.getAttribute("data-status").replace("{t}", tLabel).replace("{v}", vLabel).replace("{n}", String(shown));
        if (announce) {
          /* 先清空再寫入，報讀器才會唸出與上次相同的結果 */
          status.textContent = "";
          window.setTimeout(function () { status.textContent = msg; }, 50);
        } else {
          status.textContent = msg;
        }
      }
    }

    function writeUrl() {
      var q = [];
      if (state.topic) q.push("topic=" + state.topic);
      if (state.verdict) q.push("verdict=" + state.verdict);
      var url = window.location.pathname + (q.length ? "?" + q.join("&") : "");
      try { window.history.replaceState(null, "", url); } catch (err) { /* 忽略 */ }
    }

    function switchTo(topic, verdict) {
      if (topic === state.topic && verdict === state.verdict) return;
      /* 先更新狀態：轉場的回呼是非同步執行，連續快速操作時，下一次要讀到這一次的選擇 */
      state.topic = topic;
      state.verdict = verdict;
      writeUrl();
      if (typeof document.startViewTransition === "function" && !(reduceMotion && reduceMotion.matches)) {
        var root = document.documentElement;
        root.setAttribute("data-vt", "filter");
        var vt = document.startViewTransition(function () { apply(topic, verdict, true); });
        activeVt = vt;
        var clean = function () {
          if (activeVt === vt) {
            root.removeAttribute("data-vt");
            activeVt = null;
          }
        };
        vt.finished.then(clean, clean);
      } else {
        apply(topic, verdict, true);
      }
    }

    box.addEventListener("click", function (e) {
      var btn = e.target.closest("button[data-filter-topic]");
      if (btn) switchTo(btn.getAttribute("data-filter-topic"), state.verdict);
    });
    if (select) {
      select.addEventListener("change", function () { switchTo(state.topic, select.value); });
    }

    /* 網址指向某一條或某個主題（#id）而它被篩掉時，清除篩選，確保看得到 */
    function hiddenTarget() {
      var el = window.location.hash ? document.getElementById(window.location.hash.slice(1)) : null;
      return el && el.closest("[hidden]") ? el : null;
    }
    box.hidden = false;
    if (jumps) jumps.hidden = true;
    apply(fromUrl("topic", topicKeys), fromUrl("verdict", verdictKeys), false);
    if (hiddenTarget()) apply("", "", false);
    window.addEventListener("hashchange", function () {
      var el = hiddenTarget();
      if (!el) return;
      apply("", "", true);
      writeUrl();
      el.scrollIntoView();
    });
  });
})();

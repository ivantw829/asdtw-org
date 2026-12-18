/* 外籍移工事實查核專區的側邊欄（migrant-fact-check.html 三語）。
 * 沒有 JavaScript 時，側邊欄維持 hidden，頁面照常列出全部說法，頁首的主題跳轉連結可用。
 * 有 JavaScript 時：側邊欄取代主題跳轉連結，一次只顯示一項：預設「先看重點數字」，點主題只列出該主題的說法，「全部說法」列出全部；
 * 判定下拉選單再依判定篩選（選了判定而目前在重點數字時，改列全部說法）。各按鈕與選項的條數由這裡計算，頁面不必手動維護。
 * 結果寫進 role="status"（畫面上也看得到），焦點留在按鈕上；切換後若內容開頭已捲出畫面，捲回內容開頭。
 * 網址指向某一條說法（例如點了重點數字的問題）時，自動切到它的主題。
 * 選擇寫進網址 ?topic=<代號>&verdict=<代號>，重新整理、分享連結或上一頁時保留；不存任何資料、不連外部。
 */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var box = document.querySelector("[data-fact-filter]");
    var layout = document.querySelector("[data-fact-layout]");
    var main = document.querySelector("[data-fact-main]");
    if (!box || !layout || !main) return;
    var cards = Array.prototype.slice.call(document.querySelectorAll(".claim-card[data-topic][data-verdict]"));
    if (!cards.length) return;
    var sections = Array.prototype.slice.call(document.querySelectorAll(".claim-section"));
    var topicButtons = Array.prototype.slice.call(box.querySelectorAll("button[data-filter-topic]"));
    var select = box.querySelector("select[data-filter-verdict]");
    var options = select ? Array.prototype.slice.call(select.options) : [];
    var status = document.querySelector("[data-fact-filter-status]");
    var empty = document.querySelector("[data-fact-empty]");
    var overview = document.querySelector("[data-fact-overview]");
    var jumps = document.querySelector("[data-fact-jumps]");
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
    var countFormat = box.getAttribute("data-count-format") || " ({n})";
    var OVERVIEW = "overview";
    var ALL = "all";
    var state = { topic: null, verdict: null };
    var activeVt = null;

    var topicKeys = topicButtons.map(function (b) { return b.getAttribute("data-filter-topic"); });
    var verdictKeys = options.map(function (o) { return o.value; });

    function fromUrl(name, keys) {
      var m = new RegExp("[?&]" + name + "=([a-z0-9-]+)").exec(window.location.search);
      return m && keys.indexOf(m[1]) !== -1 ? m[1] : "";
    }

    function matches(card, topic, verdict) {
      if (topic === OVERVIEW) return false;
      return (topic === ALL || card.getAttribute("data-topic") === topic) &&
        (verdict === "" || card.getAttribute("data-verdict") === verdict);
    }

    function count(topic, verdict) {
      var n = 0;
      cards.forEach(function (c) { if (matches(c, topic, verdict)) n += 1; });
      return n;
    }

    function fmt(n) { return countFormat.replace("{n}", String(n)); }

    /* 主題按鈕顯示「在目前的判定下」有幾條；判定選項顯示「在目前的主題下」有幾條（在重點數字時以全部說法計算） */
    function updateCounts() {
      topicButtons.forEach(function (b) {
        var span = b.querySelector("[data-count]");
        if (span) span.textContent = fmt(count(b.getAttribute("data-filter-topic"), state.verdict));
      });
      var base = state.topic === OVERVIEW ? ALL : state.topic;
      options.forEach(function (o) {
        o.textContent = o.getAttribute("data-label") + fmt(count(base, o.value));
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
      if (overview) overview.hidden = topic !== OVERVIEW;
      if (empty) empty.hidden = topic === OVERVIEW || shown !== 0;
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
        var msg = topic === OVERVIEW ? tLabel :
          box.getAttribute("data-status").replace("{t}", tLabel).replace("{v}", vLabel).replace("{n}", String(shown));
        status.hidden = topic === OVERVIEW;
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
      if (state.topic && state.topic !== OVERVIEW) q.push("topic=" + state.topic);
      if (state.verdict) q.push("verdict=" + state.verdict);
      var url = window.location.pathname + (q.length ? "?" + q.join("&") : "");
      try { window.history.replaceState(null, "", url); } catch (err) { /* 忽略 */ }
    }

    /* 內容開頭已捲出畫面上方時，捲回內容開頭（側邊欄在寬螢幕上固定，焦點不動） */
    function revealMain() {
      if (main.getBoundingClientRect().top < 0) {
        main.scrollIntoView({ block: "start", behavior: reduceMotion && reduceMotion.matches ? "auto" : "smooth" });
      }
    }

    function switchTo(topic, verdict) {
      if (verdict !== "" && topic === OVERVIEW) topic = ALL;
      if (topic === OVERVIEW) verdict = "";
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
        vt.updateCallbackDone.then(revealMain, function () { /* 忽略 */ });
      } else {
        apply(topic, verdict, true);
        revealMain();
      }
    }

    box.addEventListener("click", function (e) {
      var btn = e.target.closest("button[data-filter-topic]");
      if (btn) switchTo(btn.getAttribute("data-filter-topic"), btn.getAttribute("data-filter-topic") === OVERVIEW ? "" : state.verdict);
    });
    if (select) {
      select.addEventListener("change", function () { switchTo(state.topic, select.value); });
    }

    /* 網址指向的東西被隱藏時，切到看得到它的選擇：說法卡片 → 它的主題；主題標題 → 該主題；重點數字 → 重點；其他 → 全部 */
    function revealHash() {
      var el = window.location.hash ? document.getElementById(window.location.hash.slice(1)) : null;
      if (!el || !main.contains(el) || !el.closest("[hidden]")) return false;
      var card = el.closest(".claim-card");
      var sec = el.closest(".claim-section");
      var topic = card ? card.getAttribute("data-topic") :
        sec ? sec.querySelector(".claim-card").getAttribute("data-topic") :
        overview && overview.contains(el) ? OVERVIEW : ALL;
      apply(topic, "", false);
      writeUrl();
      return el;
    }

    box.hidden = false;
    layout.setAttribute("data-fact-ready", "");
    if (jumps) jumps.hidden = true;
    var startTopic = fromUrl("topic", topicKeys) || OVERVIEW;
    var startVerdict = fromUrl("verdict", verdictKeys);
    if (startVerdict && startTopic === OVERVIEW) startTopic = ALL;
    apply(startTopic, startVerdict, false);
    var target = revealHash();
    if (target) target.scrollIntoView();
    window.addEventListener("hashchange", function () {
      var el = revealHash();
      if (!el) return;
      el.scrollIntoView();
    });
  });
})();

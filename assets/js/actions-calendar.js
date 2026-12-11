/* 行動紀錄頁的月曆（actions.html 三語）。
 * 時間軸 <ol class="timeline"> 是唯一來源：月曆讀每筆行動「時間」欄的 <time datetime> 產生，新增行動時不必另外維護。
 * 沒有 JavaScript 時，月曆與「顯示全部」按鈕維持 hidden，頁面照常列出全部行動。
 * 有行動的日子是切換按鈕（aria-pressed）：按下只留當天的行動，再按一次或按「顯示全部」還原；
 * 結果以 role="status" 告知報讀器，焦點留在按下的按鈕上。所選日期寫進網址 ?date=YYYY-MM-DD。
 * 「今天」取自訪客裝置的日期，只用來標示與決定一開始顯示的月份；不存任何資料、不連外部。
 * 介面文字都在 [data-actions-calendar] 的 data-* 屬性裡（三語各自翻譯）。
 */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var box = document.querySelector("[data-actions-calendar]");
    var list = document.querySelector("ol.timeline");
    if (!box || !list) return;

    function pad2(n) { return (n < 10 ? "0" : "") + n; }
    function iso(y, m, d) { return y + "-" + pad2(m + 1) + "-" + pad2(d); }
    function parse(s) {
      var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || "");
      if (!m) return null;
      var d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
      return d.getMonth() === Number(m[2]) - 1 ? d : null;
    }
    function isoOf(d) { return iso(d.getFullYear(), d.getMonth(), d.getDate()); }

    /* ---------- 讀時間軸 ---------- */
    var items = [];
    var byDate = {};
    Array.prototype.forEach.call(list.children, function (li) {
      var dd = li.querySelector("dd");
      var heading = li.querySelector("h3");
      if (!dd || !heading) return;
      var days = Array.prototype.map.call(dd.querySelectorAll("time[datetime]"), function (t) {
        return parse(t.getAttribute("datetime"));
      }).filter(Boolean).sort(function (a, b) { return a - b; });
      if (!days.length) return;
      var item = { li: li, title: heading.textContent.trim(), dates: [] };
      // 一筆有起訖兩個 <time> 時，中間每一天都算
      for (var d = new Date(days[0]); d <= days[days.length - 1]; d.setDate(d.getDate() + 1)) {
        var key = isoOf(d);
        item.dates.push(key);
        (byDate[key] = byDate[key] || []).push(item);
      }
      items.push(item);
    });
    if (!items.length) return;

    var allDates = Object.keys(byDate).sort();
    var now = new Date();
    var todayIso = isoOf(now);
    var thisMonth = now.getFullYear() * 12 + now.getMonth();
    function monthIndex(key) { return Number(key.slice(0, 4)) * 12 + Number(key.slice(5, 7)) - 1; }
    var minMonth = Math.min(monthIndex(allDates[0]), thisMonth);
    var maxMonth = Math.max(monthIndex(allDates[allDates.length - 1]), thisMonth);

    /* ---------- 介面文字 ---------- */
    var months = (box.getAttribute("data-months") || "").split(",");
    function text(name, vars) {
      var s = box.getAttribute("data-" + name) || "";
      Object.keys(vars || {}).forEach(function (k) { s = s.split("{" + k + "}").join(String(vars[k])); });
      return s;
    }
    function dateVars(y, m, d) { return { y: y, m: m + 1, d: d, M: months[m] || "" }; }
    function monthTitle(mi) { return text("month-title", dateVars(Math.floor(mi / 12), mi % 12, 1)); }
    function fullDate(key) { return text("date-full", dateVars(Number(key.slice(0, 4)), Number(key.slice(5, 7)) - 1, Number(key.slice(8, 10)))); }

    var heading = document.getElementById("list");
    var headingText = heading ? heading.textContent : "";
    var clearBtn = document.querySelector("[data-actions-clear]");
    var status = document.querySelector("[data-actions-status]");
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
    var activeVt = null;

    function say(msg) {
      if (!status) return;
      status.textContent = "";
      window.setTimeout(function () { status.textContent = msg; }, 50);
    }

    /* ---------- 月曆骨架（只建一次，換月只重畫日期格，焦點才不會跑掉） ---------- */
    function el(tag, cls, txt) {
      var n = document.createElement(tag);
      if (cls) n.className = cls;
      if (txt != null) n.textContent = txt;
      return n;
    }
    function navButton(dir, label, glyph) {
      var b = el("button", "cal-nav");
      b.type = "button";
      b.setAttribute("data-cal-dir", String(dir));
      b.setAttribute("aria-label", label);
      var g = el("span", null, glyph);
      g.setAttribute("aria-hidden", "true");
      b.appendChild(g);
      return b;
    }
    var card = el("div", "cal-card");
    var head = el("div", "cal-head");
    var prevBtn = navButton(-1, text("prev"), "‹");
    var nextBtn = navButton(1, text("next"), "›");
    var title = el("p", "cal-title");
    title.tabIndex = -1;
    head.appendChild(prevBtn);
    head.appendChild(title);
    head.appendChild(nextBtn);
    var weekdays = el("div", "cal-weekdays");
    weekdays.setAttribute("aria-hidden", "true");
    (box.getAttribute("data-weekdays") || "").split(",").forEach(function (w) { weekdays.appendChild(el("span", null, w)); });
    var grid = el("div", "cal-grid");
    var foot = el("div", "cal-foot");
    var legend = el("p", "cal-legend");
    var dot = el("span", "cal-legend-dot");
    dot.setAttribute("aria-hidden", "true");
    legend.appendChild(dot);
    legend.appendChild(document.createTextNode(text("legend")));
    var backBtn = el("button", "cal-back", text("back"));
    backBtn.type = "button";
    foot.appendChild(legend);
    foot.appendChild(backBtn);
    card.appendChild(head);
    card.appendChild(weekdays);
    card.appendChild(grid);
    card.appendChild(foot);
    box.appendChild(card);

    var view = thisMonth;
    var selected = "";

    function renderGrid() {
      var y = Math.floor(view / 12);
      var m = view % 12;
      title.textContent = monthTitle(view);
      prevBtn.disabled = view <= minMonth;
      nextBtn.disabled = view >= maxMonth;
      backBtn.hidden = view === thisMonth;
      while (grid.firstChild) grid.removeChild(grid.firstChild);
      var lead = new Date(y, m, 1).getDay();
      var total = new Date(y, m + 1, 0).getDate();
      var i;
      for (i = 0; i < lead; i++) {
        var padCell = el("span", "cal-cell");
        padCell.setAttribute("aria-hidden", "true");
        grid.appendChild(padCell);
      }
      for (i = 1; i <= total; i++) {
        var key = iso(y, m, i);
        var evs = byDate[key];
        var cell;
        if (evs) {
          var titles = evs.map(function (e) { return e.title; }).join(text("sep"));
          var label = text("day", { date: fullDate(key), n: evs.length, titles: titles });
          cell = el("button", "cal-cell cal-day");
          cell.type = "button";
          cell.setAttribute("data-cal-date", key);
          cell.setAttribute("aria-pressed", String(key === selected));
          cell.setAttribute("aria-label", key === todayIso ? text("today", { label: label }) : label);
          cell.appendChild(el("span", null, String(i)));
          cell.appendChild(el("span", "cal-dot"));
        } else {
          // 沒有行動的日子只是版面，報讀器略過；有行動的日子按鈕自帶完整日期
          cell = el("span", "cal-cell cal-day", String(i));
          cell.setAttribute("aria-hidden", "true");
        }
        if (key === todayIso) cell.className += " is-today";
        grid.appendChild(cell);
      }
    }

    /* ---------- 篩選 ---------- */
    function apply(key, announce) {
      selected = key;
      var shown = 0;
      items.forEach(function (item) {
        var hide = key !== "" && item.dates.indexOf(key) === -1;
        item.li.hidden = hide;
        if (!hide) shown += 1;
      });
      if (heading) heading.textContent = key ? text("heading", { date: fullDate(key) }) : headingText;
      if (clearBtn) clearBtn.hidden = !key;
      Array.prototype.forEach.call(grid.querySelectorAll("button[data-cal-date]"), function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-cal-date") === key));
      });
      if (announce) say(key ? text("status", { date: fullDate(key), n: shown }) : text("status-all", { n: shown }));
    }

    function switchTo(key) {
      if (key === selected) return;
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
        // 連續快按時前一次轉場會被略過，ready 會 reject：接住，不在主控台留錯誤
        if (vt.ready) vt.ready.catch(function () { /* 忽略 */ });
      } else {
        apply(key, true);
      }
    }

    function setUrl(key) {
      var url = window.location.pathname + (key ? "?date=" + key : "");
      try { window.history.replaceState(null, "", url); } catch (err) { /* 忽略 */ }
    }

    function moveTo(mi, focusTitle) {
      view = Math.max(minMonth, Math.min(maxMonth, mi));
      var active = document.activeElement;
      renderGrid();
      // 按下的按鈕剛被停用或隱藏時，把焦點放回月曆裡，不讓它掉回頁面開頭
      if (focusTitle || (active && active.disabled)) {
        if (active === prevBtn && !nextBtn.disabled) nextBtn.focus();
        else if (active === nextBtn && !prevBtn.disabled) prevBtn.focus();
        else title.focus();
      }
      say(text("month-status", { date: monthTitle(view) }));
    }

    box.addEventListener("click", function (e) {
      var nav = e.target.closest("button[data-cal-dir]");
      if (nav) {
        moveTo(view + Number(nav.getAttribute("data-cal-dir")), false);
        return;
      }
      if (e.target.closest(".cal-back")) {
        moveTo(thisMonth, true);
        return;
      }
      var day = e.target.closest("button[data-cal-date]");
      if (!day) return;
      var key = day.getAttribute("data-cal-date");
      key = key === selected ? "" : key;
      switchTo(key);
      setUrl(key);
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        var pressed = grid.querySelector('button[aria-pressed="true"]');
        switchTo("");
        setUrl("");
        // 「顯示全部」按下後會隱藏：焦點移到剛才選的日期，不在本月就移到清單標題
        if (pressed) pressed.focus();
        else if (heading) { heading.tabIndex = -1; heading.focus(); }
      });
    }

    /* ---------- 初始狀態 ---------- */
    function hashTarget() {
      var id = window.location.hash.slice(1);
      if (!id) return null;
      for (var i = 0; i < items.length; i++) if (items[i].li.id === id) return items[i];
      return null;
    }
    // 從首頁或文章連到 #<id> 時，目標那筆一定要看得到：不套用日期篩選
    window.addEventListener("hashchange", function () {
      var target = hashTarget();
      if (target && target.li.hidden) {
        apply("", false);
        target.li.scrollIntoView();
      }
    });

    var target = hashTarget();
    var q = /[?&]date=(\d{4}-\d{2}-\d{2})(?:&|$)/.exec(window.location.search);
    var initial = !target && q && byDate[q[1]] ? q[1] : "";
    if (initial) {
      view = monthIndex(initial);
    } else if (target) {
      view = monthIndex(target.dates[0]);
    } else {
      // 最近一筆今天（含）以後的行動；都過了就顯示最新一筆所在的月份
      var upcoming = allDates.filter(function (k) { return k >= todayIso; })[0];
      view = monthIndex(upcoming || allDates[allDates.length - 1]);
    }
    renderGrid();
    box.hidden = false;
    apply(initial, false);
  });
})();

/* 閱讀設定（字級、配色）。
 * 沒有 JavaScript 時，網站仍以預設樣式完整可讀；這支程式只負責「記住並套用使用者的偏好」。
 * 偏好只存在這個瀏覽器的 localStorage，不會傳到任何伺服器。
 */
(function () {
  "use strict";
  var root = document.documentElement;
  var KEY = "asdtw-prefs";

  var MSG = {
    zh: {
      text: { "1": "已切換為標準字級", "2": "已切換為大字級", "3": "已切換為特大字級", "4": "已切換為最大字級" },
      theme: { "system": "已切換為跟隨系統配色", "default": "已切換為淺色", "dark": "已切換為深色", "high": "已切換為高對比" },
      reset: "已還原為預設設定",
      sep: "。", nostore: "這個瀏覽器目前無法儲存設定，換頁後會恢復預設。"
    },
    en: {
      text: { "1": "Switched to default text size", "2": "Switched to large text size", "3": "Switched to extra large text size", "4": "Switched to largest text size" },
      theme: { "system": "Switched to match system theme", "default": "Switched to light theme", "dark": "Switched to dark theme", "high": "Switched to high contrast theme" },
      reset: "Reset to default settings",
      sep: ". ", nostore: "This browser cannot save your settings right now, so they will reset when you open another page."
    },
    ja: {
      text: { "1": "標準の文字サイズに切り替えました", "2": "大の文字サイズに切り替えました", "3": "特大の文字サイズに切り替えました", "4": "最大の文字サイズに切り替えました" },
      theme: { "system": "システムに合わせた配色に切り替えました", "default": "ライト配色に切り替えました", "dark": "ダーク配色に切り替えました", "high": "ハイコントラスト配色に切り替えました" },
      reset: "初期設定に戻しました",
      sep: "。", nostore: "このブラウザーでは現在設定を保存できないため、ページを移動すると初期設定に戻ります。"
    }
  };

  function locale() {
    var lang = (root.getAttribute("lang") || "").toLowerCase();
    if (lang.indexOf("en") === 0) return "en";
    if (lang.indexOf("ja") === 0) return "ja";
    return "zh";
  }

  var TEXTS = ["1", "2", "3", "4"];
  var THEMES = ["default", "dark", "high"];

  // 只接受認得的值：儲存的內容壞掉或被改過時（例如字級是數字或不存在的代號），當作沒有設定，
  // 否則會套上沒有對應樣式的屬性，面板上也沒有任何按鈕顯示為已選取
  function load() {
    var p = {};
    try {
      var v = JSON.parse(localStorage.getItem(KEY) || "{}");
      if (v && typeof v === "object") {
        if (TEXTS.indexOf(String(v.text)) !== -1) p.text = String(v.text);
        if (THEMES.indexOf(String(v.theme)) !== -1) p.theme = String(v.theme);
      }
    } catch (e) { /* 讀不到（儲存空間被封鎖）或不是 JSON：用預設值 */ }
    return p;
  }
  // 回傳有沒有真的存進去（瀏覽器封鎖儲存空間或空間已滿時會失敗），讓面板如實告知
  function save(p) {
    try {
      var json = JSON.stringify(p);
      localStorage.setItem(KEY, json);
      return localStorage.getItem(KEY) === json;
    } catch (e) {
      return false;
    }
  }
  function apply(p) {
    if (p.text) root.setAttribute("data-text", p.text);
    if (p.theme) root.setAttribute("data-theme", p.theme);
  }

  var prefs = load();
  apply(prefs); // 在 <head> 載入時立刻套用，避免畫面閃動

  document.addEventListener("DOMContentLoaded", function () {
    var panel = document.querySelector("[data-prefs]");
    if (!panel) return;
    panel.hidden = false;

    var status = panel.querySelector("[data-prefs-status]");
    var dict = MSG[locale()];

    function sync() {
      var text = prefs.text || "1";
      var theme = prefs.theme || "system"; // 沒有手動選擇時，配色由 style.css 的 media query 依系統設定決定
      panel.querySelectorAll("[data-pref-text]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-pref-text") === text));
      });
      panel.querySelectorAll("[data-pref-theme]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-pref-theme") === theme));
      });
    }
    // 設定存不進去時：畫面上顯示一句說明（只加一次），報讀器的播報也附上同一句
    var note = null;
    function announce(msg, saved) {
      if (!saved && !note && status && status.parentNode) {
        note = document.createElement("p");
        note.className = "prefs-note";
        note.textContent = dict.nostore;
        status.parentNode.insertBefore(note, status);
      }
      if (saved && note) { note.parentNode.removeChild(note); note = null; }
      if (!status) return;
      var full = saved ? msg : msg + dict.sep + dict.nostore;
      status.textContent = "";
      window.setTimeout(function () { status.textContent = full; }, 50);
    }

    panel.addEventListener("click", function (e) {
      var btn = e.target.closest("button");
      if (!btn) return;
      var msg;
      if (btn.hasAttribute("data-pref-text")) {
        var size = btn.getAttribute("data-pref-text");
        if (TEXTS.indexOf(size) === -1) return;
        prefs.text = size;
        msg = dict.text[size];
      } else if (btn.hasAttribute("data-pref-theme")) {
        var theme = btn.getAttribute("data-pref-theme");
        if (theme === "system") {
          delete prefs.theme;
          root.removeAttribute("data-theme");
        } else if (THEMES.indexOf(theme) !== -1) {
          prefs.theme = theme;
        } else {
          return;
        }
        msg = dict.theme[theme];
      } else if (btn.hasAttribute("data-pref-reset")) {
        prefs = {};
        root.removeAttribute("data-text");
        root.removeAttribute("data-theme");
        msg = dict.reset;
      } else {
        return;
      }
      apply(prefs);
      announce(msg, save(prefs));
      sync();
    });

    sync();
  });
})();

/* 文章留言（giscus，留言存放在 GitHub Discussions）。
 * 只在文章頁載入（<head> 以 defer 引用）。這是本站唯一載入的第三方腳本，見無障礙與聯絡頁的隱私說明。
 * 原文與英、日譯文以 slug 對應同一串留言（mapping: specific）。
 * 留言區的主題跟著本站的配色（預設／深色／高對比）即時切換。
 * CONFIG 的 repoId、categoryId 留空時不載入 giscus，只顯示頁面上的靜態說明。
 */
(function () {
  "use strict";
  var CONFIG = {
    repo: "ivantw829/asdtw-org",
    repoId: "R_kgDOVqOT3Q",
    category: "文章留言",
    categoryId: "DIC_kwDOVqOT3c4DMTPI"
  };
  var ORIGIN = "https://giscus.app";
  var THEMES = { "default": "light", "dark": "dark", "high": "dark_high_contrast" };

  var root = document.documentElement;
  var section = document.querySelector("[data-comments]");
  if (!section || !CONFIG.repoId || !CONFIG.categoryId) return;
  var mount = section.querySelector("[data-comments-mount]");
  var term = section.getAttribute("data-term");
  if (!mount || !term) return;

  function mq(q) { return window.matchMedia && window.matchMedia(q).matches; }
  // 與 prefs.js 的 currentTheme() 相同：手動選的配色優先，其次依系統設定
  function theme() {
    var t = root.getAttribute("data-theme");
    if (!t) t = mq("(prefers-contrast: more)") ? "high" : (mq("(prefers-color-scheme: dark)") ? "dark" : "default");
    return THEMES[t] || THEMES["default"];
  }
  function lang() {
    var l = (root.getAttribute("lang") || "").toLowerCase();
    if (l.indexOf("en") === 0) return "en";
    if (l.indexOf("ja") === 0) return "ja";
    return "zh-TW";
  }

  var s = document.createElement("script");
  s.src = ORIGIN + "/client.js";
  s.async = true;
  s.crossOrigin = "anonymous";
  var attrs = {
    "repo": CONFIG.repo, "repo-id": CONFIG.repoId, "category": CONFIG.category, "category-id": CONFIG.categoryId,
    "mapping": "specific", "term": term, "strict": "1", "reactions-enabled": "1", "emit-metadata": "0",
    "input-position": "top", "theme": theme(), "lang": lang(), "loading": "lazy"
  };
  Object.keys(attrs).forEach(function (k) { s.setAttribute("data-" + k, attrs[k]); });
  mount.appendChild(s);

  // giscus 的 iframe 標題固定是英文「Comments」：改用本區的標題（已依頁面語系），讓螢幕閱讀器念出同語言的頁框名稱
  var heading = section.querySelector("h2");
  var label = heading ? heading.textContent.trim() : "";
  function retitle() {
    var frame = mount.querySelector("iframe.giscus-frame");
    if (frame && label && frame.getAttribute("title") !== label) frame.setAttribute("title", label);
  }
  if (label && window.MutationObserver) {
    new MutationObserver(retitle).observe(mount, { childList: true, subtree: true, attributes: true, attributeFilter: ["title"] });
  }

  var current = attrs.theme;
  function sync() {
    var next = theme();
    if (next === current) return;
    var frame = section.querySelector("iframe.giscus-frame");
    if (!frame || !frame.contentWindow) return;
    current = next;
    frame.contentWindow.postMessage({ giscus: { setConfig: { theme: next } } }, ORIGIN);
  }
  if (window.MutationObserver) {
    new MutationObserver(sync).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
  }
  ["(prefers-contrast: more)", "(prefers-color-scheme: dark)"].forEach(function (q) {
    var m = window.matchMedia && window.matchMedia(q);
    if (m && m.addEventListener) m.addEventListener("change", sync);
  });
})();

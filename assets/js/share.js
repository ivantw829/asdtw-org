/* 文章頁頂端的「分享」按鈕，按下即複製本文連結（標記由 authoring/i18n.py 的 share_html() 產生，預設 hidden，有 JS 才顯示）。
 * 只在文章頁載入（<head> 以 defer 引用）。複製的是 <link rel="canonical"> 的網址（不帶 .html、不帶查詢字串與錨點）。
 * 隱私：只把網址寫進讀者自己的剪貼簿，不連到任何外部主機、不送出也不儲存資料。
 * 結果寫進 role="status"（報讀器會念出來），畫面上以按鈕下方的小提示泡顯示幾秒；焦點留在按鈕上。
 */
(function () {
  "use strict";
  var box = document.querySelector("[data-share]");
  if (!box) return;
  var btn = box.querySelector("[data-share-copy]");
  var status = box.querySelector("[data-share-status]");
  if (!btn || !status) return;

  var canonical = document.querySelector('link[rel="canonical"]');
  var url = (canonical && canonical.href) || (location.origin + location.pathname);
  var timer = null;

  function show(ok) {
    if (timer) clearTimeout(timer);
    box.toggleAttribute("data-copied", ok);
    // 先清空再寫入，連按兩次時報讀器也會再念一次
    status.textContent = "";
    setTimeout(function () { status.textContent = status.getAttribute(ok ? "data-done" : "data-fail") || ""; }, 50);
    timer = setTimeout(function () {
      status.textContent = "";
      box.removeAttribute("data-copied");
    }, ok ? 4000 : 10000);
  }

  // 不支援 Clipboard API（或沒有權限）時，退回選取隱藏文字框再 execCommand("copy")
  function legacyCopy() {
    var ta = document.createElement("textarea");
    ta.value = url;
    ta.setAttribute("readonly", "");
    ta.setAttribute("aria-hidden", "true");
    ta.className = "visually-hidden";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    btn.focus();
    return ok;
  }

  btn.addEventListener("click", function () {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(url).then(function () { show(true); }, function () { show(legacyCopy()); });
    } else {
      show(legacyCopy());
    }
  });

  box.hidden = false;
})();

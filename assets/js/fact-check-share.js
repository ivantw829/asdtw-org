/* 外籍移工事實查核：每條說法的「分享」與「下載圖片」按鈕，以及分享圖的繪製。
 * 載入的頁面：三語 migrant-fact-check.html（專區）與 fact-check/<id>.html（每條說法的專屬頁，由 authoring/build-claims.py 產生）。
 * 按鈕由這裡加在每張 .claim-card 的「事實」之後；沒有 JavaScript 時不出現，頁面照常可讀。
 * 「分享」：分享這條說法的專屬網址（/fact-check/<id>），連結預覽圖就是這條說法的結果圖；
 *   裝置支援時交給系統的分享選單，不支援時複製連結。
 * 「下載圖片」：在讀者的瀏覽器以 <canvas> 繪製直式分享圖（1080×1350 PNG），存成 <檔名前綴>-<id>.png。
 * 圖由 assets/js/fact-check-card.js（window.FactCheckCard.render）繪製，要在本程式之前以 defer 載入；
 *   連結預覽用的橫式圖（1200×630）由 authoring/build-og.py --claims 以同一個繪圖函式產生後提交，網頁本身不畫橫式圖。
 * 圖片內容取自卡片：說法、判定（文字＋形狀圖示）、事實，加上頁名、站名與專屬網址。
 * 介面文字放在 [data-fact-main] 的 data-share-* 屬性；結果寫進按鈕旁的 role="status"（畫面上以提示泡顯示幾秒），焦點留在按鈕上。
 * 隱私：不連到任何外部主機、不送出也不儲存資料；圖片只在讀者自己的裝置上產生。
 */
(function () {
  "use strict";
  /* ---------------------------------------------------------------- 頁面上的按鈕 */
  document.addEventListener("DOMContentLoaded", function () {
    var main = document.querySelector("[data-fact-main][data-share]");
    if (!main || !window.FactCheckCard) return;
    var cards = Array.prototype.slice.call(main.querySelectorAll(".claim-card[id][data-verdict]"));
    if (!cards.length) return;

    var T = {
      share: main.getAttribute("data-share") || "Share",
      download: main.getAttribute("data-share-download") || "Download image",
      copied: main.getAttribute("data-share-copied") || "",
      saved: main.getAttribute("data-share-saved") || "",
      fail: main.getAttribute("data-share-fail") || "",
      file: main.getAttribute("data-share-file") || "fact-check",
      base: main.getAttribute("data-share-base") || "/fact-check/",
      more: main.getAttribute("data-share-more") || "",
      kicker: main.getAttribute("data-share-kicker") || ""
    };
    // 專屬網址一律用正式網域（取自 canonical），本機預覽時也一樣
    var canonical = document.querySelector('link[rel="canonical"]');
    var origin = canonical ? canonical.href.replace(/^([a-z]+:\W+[^/]+).*$/i, "$1") : location.origin;
    var siteMeta = document.querySelector('meta[property="og:site_name"]');
    var siteName = siteMeta ? siteMeta.getAttribute("content") : document.title;
    var serif = getComputedStyle(document.querySelector("h1") || document.body).fontFamily;
    var sans = getComputedStyle(document.body).fontFamily;
    var sep = /^(ja|zh)/.test(document.documentElement.lang) ? "：" : ": ";

    /* 只取看得見的文字：去掉只給報讀器的 .visually-hidden 與標籤 */
    function textOf(el, dropSelector) {
      if (!el) return "";
      var c = el.cloneNode(true);
      Array.prototype.forEach.call(c.querySelectorAll(".visually-hidden" + (dropSelector ? "," + dropSelector : "")), function (x) {
        x.parentNode.removeChild(x);
      });
      return c.textContent.replace(/\s+/g, " ").trim();
    }

    function dataOf(card) {
      var head = document.getElementById(card.getAttribute("aria-labelledby") || "") || card.querySelector("h3");
      var verdict = card.querySelector(".verdict");
      var answer = card.querySelector(".claim-answer");
      var vPrefix = verdict ? verdict.querySelector(".visually-hidden") : null;
      var url = origin + T.base + card.id;
      return {
        id: card.id,
        site: siteName,
        kicker: T.kicker,
        claimLabel: textOf(head && head.querySelector(".claim-label")),
        claim: textOf(head, ".claim-label"),
        verdictKey: card.getAttribute("data-verdict"),
        verdictPrefix: vPrefix ? vPrefix.textContent : "",
        verdict: textOf(verdict),
        factLabel: textOf(answer && answer.querySelector(".claim-label")),
        fact: textOf(answer, ".claim-label"),
        more: T.more,
        url: url,
        shownUrl: url.replace(/^[a-z]+:\W+/i, ""),
        serif: serif,
        sans: sans
      };
    }

    /* 同步把 canvas 轉成檔案（不等非同步的 toBlob，下載在按鈕事件裡就完成） */
    function toFile(canvas, name) {
      var url = canvas.toDataURL("image/png");
      var bin = atob(url.split(",")[1]);
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i);
      var blob = new Blob([bytes], { type: "image/png" });
      try {
        return new File([blob], name, { type: "image/png" });
      } catch (e) {
        blob.name = name;
        return blob;
      }
    }

    function say(box, msg, ok) {
      var status = box.querySelector("[data-share-status]");
      if (!status) return;
      clearTimeout(box._timer);
      status.textContent = "";
      setTimeout(function () { status.textContent = msg; }, 50);
      box._timer = setTimeout(function () { status.textContent = ""; }, ok ? 4000 : 10000);
    }

    function copy(text, done) {
      function legacy() {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.setAttribute("aria-hidden", "true");
        ta.className = "visually-hidden";
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
        document.body.removeChild(ta);
        return ok;
      }
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(legacy()); });
      } else {
        done(legacy());
      }
    }

    function download(file) {
      var a = document.createElement("a");
      var href = URL.createObjectURL(file);
      a.href = href;
      a.download = file.name;
      a.hidden = true;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(href); }, 10000);
    }

    function onShare(card, box, btn) {
      var d = dataOf(card);
      function fallback() {
        copy(d.url, function (ok) {
          say(box, ok ? T.copied : T.fail, ok);
          btn.focus();
        });
      }
      if (navigator.share) {
        navigator.share({ title: d.claim, text: d.claim + "\n" + d.verdictPrefix + d.verdict, url: d.url }).catch(function (err) {
          if (err && err.name === "AbortError") return; // 讀者自己關掉分享選單
          fallback();
        });
        return;
      }
      fallback();
    }

    function onDownload(card, box) {
      var d = dataOf(card);
      try {
        download(toFile(window.FactCheckCard.render(d, "portrait"), T.file + "-" + d.id + ".png"));
        say(box, T.saved, true);
      } catch (e) {
        say(box, T.fail, false);
      }
    }

    function button(kind, label, title) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "claim-share-btn";
      b.setAttribute("data-share-act", kind);
      b.appendChild(document.createTextNode(label));
      var sr = document.createElement("span");
      sr.className = "visually-hidden";
      sr.textContent = sep + title;
      b.appendChild(sr);
      return b;
    }

    cards.forEach(function (card) {
      var answer = card.querySelector(".claim-answer");
      if (!answer) return;
      var title = dataOf(card).claim.replace(/^[「“"]|[」”"]$/g, "");
      var box = document.createElement("div");
      box.className = "claim-share";
      var shareBtn = button("share", T.share, title);
      var dlBtn = button("download", T.download, title);
      var status = document.createElement("p");
      status.className = "share-status";
      status.setAttribute("role", "status");
      status.setAttribute("data-share-status", "");
      box.appendChild(shareBtn);
      box.appendChild(dlBtn);
      box.appendChild(status);
      shareBtn.addEventListener("click", function () { onShare(card, box, shareBtn); });
      dlBtn.addEventListener("click", function () { onDownload(card, box); });
      answer.parentNode.insertBefore(box, answer.nextSibling);
    });
  });
})();

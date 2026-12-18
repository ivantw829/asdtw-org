/* 外籍移工事實查核：說法分享圖的繪製（<canvas>）。只定義 window.FactCheckCard.render(資料, 版面)，不碰頁面。
 * 使用者：
 *   assets/js/fact-check-share.js     讀者按「下載圖片」時畫直式圖（"portrait"，1080×1350）
 *   authoring/og/claim-card.html      build-og.py --claims 以無頭 Chrome 畫橫式連結預覽圖（"landscape"，1200×630）並提交
 * 改這支程式會讓所有預覽圖被判定過期並重產（data/fact-check-og.json 的雜湊包含它）；按鈕行為寫在 fact-check-share.js，改那支不用重產。
 * 資料：{ site, kicker, claimLabel, claim, verdictKey, verdict, factLabel, fact, more, shownUrl, serif, sans }
 * 隱私：只在讀者自己的裝置上繪圖，不連外、不送出也不儲存資料。
 */
(function () {
  "use strict";

  /* 色票：與 style.css 頂端的淺色 token 相同。分享圖一律用淺色，不跟著讀者選的配色 */
  var C = {
    bg: "#f8f6ec", surface: "#fffdf8", surface2: "#f3ecdc", text: "#2b2620", muted: "#52493c",
    line: "#e4dac4", border: "#857860", accent: "#f2c230", accentInk: "#6b3f00", onAccent: "#2b2620",
    teal: "#4a7b7f", ink: "#26281f", paper: "#f8f6ec"
  };

  /* ---------- 斷行：中日文逐字、英文以單字為單位，避頭尾標點 ---------- */
  var NO_START = "，。、；：！？」』）〉》】,.;:!?)]}…ー々ゃゅょっァィゥェォャュョッ”’";
  var NO_END = "「『（〈《【([“‘";
  function tokenize(s) {
    return s.match(/[^\s\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef]+|\s+|[\s\S]/g) || [];
  }
  function wrap(ctx, text, width) {
    var lines = [];
    var line = "";
    function push(tok) {
      var next = line + tok;
      if (!line || ctx.measureText(next).width <= width || NO_START.indexOf(tok.charAt(0)) !== -1) {
        line = next;
        return;
      }
      var carry = "";
      // 行尾不放開頭括號：帶到下一行
      while (line && NO_END.indexOf(line.charAt(line.length - 1)) !== -1) {
        carry = line.charAt(line.length - 1) + carry;
        line = line.slice(0, -1);
      }
      lines.push(line.trim());
      line = carry + tok;
    }
    tokenize(text).forEach(function (tok) {
      if (/^\s+$/.test(tok)) {
        if (line) line += " ";
        return;
      }
      // 比一整行還寬的英文長字：逐字拆開
      if (ctx.measureText(tok).width > width && tok.length > 1) {
        tok.split("").forEach(push);
        return;
      }
      push(tok);
    });
    if (line.trim()) lines.push(line.trim());
    return lines;
  }

  /* 放不下時截斷最後一行並加上刪節號 */
  function clamp(ctx, lines, max, width) {
    if (lines.length <= max) return lines;
    var out = lines.slice(0, max);
    var last = out[max - 1];
    while (last && ctx.measureText(last + "…").width > width) last = last.slice(0, -1);
    out[max - 1] = last.replace(/[\s，、。,.;；：:]+$/, "") + "…";
    return out;
  }

  function font(weight, size, family) { return weight + " " + size + "px " + family; }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function poly(ctx, x, y, s, pts) {
    ctx.beginPath();
    for (var i = 0; i < pts.length; i += 2) {
      var px = x + pts[i] / 100 * s, py = y + pts[i + 1] / 100 * s;
      if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py);
    }
    ctx.closePath();
    ctx.fill();
  }

  /* 判定圖示：與 style.css 的 .verdict-icon 同樣的形狀（叉、半實心圓、三角、勾、虛線圓、菱形） */
  function icon(ctx, key, x, y, s, color) {
    ctx.save();
    ctx.fillStyle = color;
    ctx.strokeStyle = color;
    var lw = Math.max(2, s * 0.13);
    ctx.lineWidth = lw;
    var cx = x + s / 2, cy = y + s / 2, r = s / 2 - lw / 2;
    if (key === "false") {
      poly(ctx, x, y, s, [20, 0, 50, 30, 80, 0, 100, 20, 70, 50, 100, 80, 80, 100, 50, 70, 20, 100, 0, 80, 30, 50, 0, 20]);
    } else if (key === "partly") {
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.arc(cx, cy, r, Math.PI / 2, Math.PI * 1.5); ctx.closePath(); ctx.fill();
    } else if (key === "misleading") {
      poly(ctx, x, y, s, [50, 0, 100, 100, 0, 100]);
    } else if (key === "mostly") {
      poly(ctx, x, y, s, [6, 52, 22, 36, 40, 54, 78, 14, 94, 30, 40, 86]);
    } else if (key === "unverified") {
      ctx.setLineDash([s * 0.16, s * 0.12]);
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
    } else {
      var d = s * 0.42;
      ctx.beginPath();
      ctx.moveTo(cx, cy - d); ctx.lineTo(cx + d, cy); ctx.lineTo(cx, cy + d); ctx.lineTo(cx - d, cy);
      ctx.closePath(); ctx.stroke();
    }
    ctx.restore();
  }

  function badgeStyle(key) {
    if (key === "false") return { bg: C.ink, fg: C.paper, border: C.ink, edge: C.ink };
    if (key === "partly" || key === "misleading") return { bg: C.accent, fg: C.onAccent, border: C.accent, edge: C.accent };
    if (key === "mostly") return { bg: C.surface, fg: C.text, border: C.teal, edge: C.teal };
    if (key === "unverified") return { bg: C.surface, fg: C.text, border: C.border, edge: C.border, dashed: true };
    return { bg: C.surface2, fg: C.text, border: C.border, edge: C.border };
  }

  /* 識別黃硬陰影＋卡片＋左側判定色條 */
  function card(ctx, x, y, w, h, edgeColor, edge) {
    ctx.fillStyle = C.accent;
    roundRect(ctx, x + 14, y + 14, w, h, 28);
    ctx.fill();
    ctx.fillStyle = C.surface;
    roundRect(ctx, x, y, w, h, 28);
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = C.line;
    ctx.stroke();
    ctx.save();
    roundRect(ctx, x, y, w, h, 28);
    ctx.clip();
    ctx.fillStyle = edgeColor;
    ctx.fillRect(x, y, edge, h);
    ctx.restore();
  }

  /* 頁首：墨黑名字標籤（站名） */
  function nameTag(ctx, d, x, y, size, h) {
    ctx.font = font(700, size, d.sans);
    var w = ctx.measureText(d.site).width + size * 1.6;
    ctx.fillStyle = C.ink;
    roundRect(ctx, x, y, w, h, h / 2);
    ctx.fill();
    ctx.fillStyle = C.paper;
    ctx.fillText(d.site, x + size * 0.8, y + h / 2 + size * 0.36);
    return w;
  }

  function badge(ctx, d, x, y, size, h, iconS, maxW) {
    var bs = badgeStyle(d.verdictKey);
    ctx.font = font(700, size, d.sans);
    var w = Math.min(maxW, ctx.measureText(d.verdict).width + iconS + size * 0.4 + size * 1.5);
    ctx.fillStyle = bs.bg;
    roundRect(ctx, x, y, w, h, h / 2);
    ctx.fill();
    ctx.lineWidth = 4;
    ctx.strokeStyle = bs.border;
    if (bs.dashed) ctx.setLineDash([12, 8]);
    roundRect(ctx, x + 2, y + 2, w - 4, h - 4, h / 2 - 2);
    ctx.stroke();
    ctx.setLineDash([]);
    icon(ctx, d.verdictKey, x + size * 0.65, y + (h - iconS) / 2, iconS, bs.fg);
    ctx.fillStyle = bs.fg;
    ctx.fillText(d.verdict, x + size * 0.65 + iconS + size * 0.4, y + h / 2 + size * 0.36);
  }

  function dashed(ctx, x, y, w) {
    ctx.strokeStyle = C.line;
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 8]);
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + w, y); ctx.stroke();
    ctx.setLineDash([]);
  }

  /* 說法＋判定＋事實的區塊（直式與橫式共用） */
  var LH1 = 1.42, LH2 = 1.62;
  function blockHeight(n1, s1, n2, s2, labelS, badgeH) {
    return labelS + 18 + n1 * Math.round(s1 * LH1) + 28 + badgeH + 32 + 28 + labelS + 14 + n2 * Math.round(s2 * LH2);
  }
  function drawBlock(ctx, d, x, y, w, L, labelS, b) {
    ctx.fillStyle = C.muted;
    ctx.font = font(700, labelS, d.sans);
    y += labelS;
    ctx.fillText(d.claimLabel, x, y);
    y += 18;
    ctx.fillStyle = C.text;
    ctx.font = font(700, L.s1, d.serif);
    L.claim.forEach(function (ln) {
      y += Math.round(L.s1 * LH1);
      ctx.fillText(ln, x, y - Math.round(L.s1 * 0.32));
    });
    y += 28;
    badge(ctx, d, x, y, b.font, b.h, b.icon, w);
    y += b.h + 32;
    dashed(ctx, x, y, w);
    y += 28 + labelS;
    ctx.fillStyle = C.accentInk;
    ctx.font = font(700, labelS, d.sans);
    ctx.fillText(d.factLabel, x, y);
    y += 14;
    ctx.fillStyle = C.text;
    ctx.font = font(600, L.s2, d.sans);
    L.fact.forEach(function (ln) {
      y += Math.round(L.s2 * LH2);
      ctx.fillText(ln, x, y - Math.round(L.s2 * 0.42));
    });
  }

  /* 依內容長度調整字級，放得下為止；事實縮得比說法慢。到最小字級仍放不下時（只有橫式會發生）截斷事實 */
  function fit(ctx, d, w, maxH, r, labelS, badgeH) {
    var L;
    for (var t = 1; ; t = Math.max(0, t - 0.02)) {
      var s1 = Math.round(r.s1min + (r.s1max - r.s1min) * t);
      var s2 = Math.round(r.s2min + (r.s2max - r.s2min) * Math.pow(t, 0.5));
      ctx.font = font(700, s1, d.serif);
      var claim = wrap(ctx, d.claim, w);
      ctx.font = font(600, s2, d.sans);
      var fact = wrap(ctx, d.fact, w);
      L = { s1: s1, s2: s2, claim: claim, fact: fact };
      L.h = blockHeight(claim.length, s1, fact.length, s2, labelS, badgeH);
      if (L.h <= maxH || t === 0) break;
    }
    if (L.h > maxH) {
      // 先確保事實至少留兩行：說法太長時也截斷說法
      var claimMax = Math.max(1, Math.floor((maxH - blockHeight(0, L.s1, 2, L.s2, labelS, badgeH)) / Math.round(L.s1 * LH1)));
      ctx.font = font(700, L.s1, d.serif);
      L.claim = clamp(ctx, L.claim, claimMax, w);
      var room = maxH - blockHeight(L.claim.length, L.s1, 0, L.s2, labelS, badgeH);
      ctx.font = font(600, L.s2, d.sans);
      L.fact = clamp(ctx, L.fact, Math.max(1, Math.floor(room / Math.round(L.s2 * LH2))), w);
      L.h = blockHeight(L.claim.length, L.s1, L.fact.length, L.s2, labelS, badgeH);
    }
    return L;
  }

  /* 直式 1080×1350：給 Instagram、Threads 等貼文用，讓讀者下載 */
  function portrait(ctx, d) {
    var W = 1080, H = 1350, M = 72;
    ctx.fillStyle = C.bg;
    ctx.fillRect(0, 0, W, H);
    nameTag(ctx, d, M, M, 30, 60);
    ctx.font = font(700, 30, d.sans);
    ctx.fillStyle = C.accentInk;
    ctx.fillText(wrap(ctx, d.kicker, W - 2 * M)[0] || "", M, M + 116);

    var x = M, y = 232, w = W - 2 * M, h = H - y - 166;
    var edge = 16, pad = 48;
    card(ctx, x, y, w, h, badgeStyle(d.verdictKey).edge, edge);
    var b = { font: 40, h: 84, icon: 38 };
    var innerX = x + edge + pad, innerW = w - edge - 2 * pad;
    var L = fit(ctx, d, innerW, h - 2 * pad, { s1max: 72, s1min: 36, s2max: 46, s2min: 26 }, 26, b.h);
    drawBlock(ctx, d, innerX, y + pad + Math.max(0, Math.floor((h - 2 * pad - L.h) / 2)), innerW, L, 26, b);

    var fy = y + h + 14 + 64;
    ctx.fillStyle = C.muted;
    ctx.font = font(600, 28, d.sans);
    ctx.fillText(d.more, M, fy);
    ctx.fillStyle = C.text;
    ctx.font = font(700, 34, d.sans);
    ctx.fillText(d.shownUrl, M, fy + 52);
  }

  /* 橫式 1200×630：連結預覽圖（og:image） */
  function landscape(ctx, d) {
    var W = 1200, H = 630, M = 48;
    ctx.fillStyle = C.bg;
    ctx.fillRect(0, 0, W, H);
    // 連結預覽本身會顯示網域，這裡只放站名與頁名
    var tagW = nameTag(ctx, d, M, 40, 24, 48);
    ctx.font = font(700, 24, d.sans);
    ctx.fillStyle = C.accentInk;
    ctx.fillText(d.kicker, M + tagW + 18, 40 + 24 + 9);

    var x = M, y = 112, w = W - 2 * M - 14, h = H - y - M - 14;
    var edge = 14, pad = 36;
    card(ctx, x, y, w, h, badgeStyle(d.verdictKey).edge, edge);
    var b = { font: 30, h: 62, icon: 28 };
    var innerX = x + edge + pad, innerW = w - edge - 2 * pad;
    var L = fit(ctx, d, innerW, h - 2 * pad, { s1max: 52, s1min: 30, s2max: 32, s2min: 22 }, 20, b.h);
    drawBlock(ctx, d, innerX, y + pad + Math.max(0, Math.floor((h - 2 * pad - L.h) / 2)), innerW, L, 20, b);
  }

  /* d：{ site, kicker, claimLabel, claim, verdictKey, verdict, factLabel, fact, more, shownUrl, serif, sans } */
  function render(d, layout) {
    var canvas = document.createElement("canvas");
    var land = layout === "landscape";
    canvas.width = land ? 1200 : 1080;
    canvas.height = land ? 630 : 1350;
    var ctx = canvas.getContext("2d");
    ctx.textBaseline = "alphabetic";
    if (land) landscape(ctx, d); else portrait(ctx, d);
    return canvas;
  }

  window.FactCheckCard = { render: render };

})();

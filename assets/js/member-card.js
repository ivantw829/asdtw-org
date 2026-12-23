/* 社員證產生器（只在含 [data-member-card] 的文章頁以 defer 載入）。
 * 全程在使用者瀏覽器本機的 <canvas> 繪製並匯出 PNG，不傳送照片與填寫的文字、不發出外部請求、不儲存任何資料。
 * 沒有 JavaScript 時，產生器維持 hidden，頁面顯示 [data-member-card-fallback] 提示框。
 *
 * 版面：左右兩個色塊，照片放在跨在交界上的「左閉右開」圓環裡，環在左右兩側的顏色互換，開口與圓點朝向姓名。
 * 卡片上的固定文字一律中英並列，三個語系的頁面做出來的卡片相同。
 */
(function () {
  "use strict";

  /* 85.6 × 54 公釐（一般證件卡），每公釐 20 像素 */
  var W = 1712, H = 1080, CORNER = 64;
  var SPLIT = 430;                      // 左右色塊的交界，也是圓環的圓心
  var RING = { x: SPLIT, y: 590, r: 330 };
  var COL = { x: 850, w: 766 };         // 右側文字欄
  var FONT = '"Noto Sans TC", "PingFang TC", "Microsoft JhengHei", "Heiti TC", system-ui, sans-serif';

  /* 字數上限（使用者看得到的一個字算一個，表情符號也算一個）。介面上不提示，超過就輸入不進去 */
  var NAME_MAX = 12;
  var NO_MAX = 16;

  /* 色票取自品牌識別。right 決定文字色與標誌版本：米白底用深字標誌，炭灰底用淺字標誌 */
  var IVORY = "#FFF6EC", CHARCOAL = "#3A3A3C";
  var LIGHT = { bg: IVORY, text: CHARCOAL, muted: "#6B6460", line: "#E6DBCB", lockup: "dark" };
  var DARK = { bg: CHARCOAL, text: IVORY, muted: "#C9C3BA", line: "#5C5C60", lockup: "light" };
  var THEMES = {
    coral: { left: "#E8695A", onLeft: "#FFFFFF", right: LIGHT },
    rainbow: { left: "#444447", onLeft: IVORY, right: DARK, rainbow: true },
    charcoal: { left: CHARCOAL, onLeft: IVORY, right: LIGHT },
    ivory: { left: IVORY, onLeft: CHARCOAL, right: DARK },
    sky: { left: "#A5CCF0", onLeft: CHARCOAL, right: DARK },
    cream: { left: "#FCE9A0", onLeft: CHARCOAL, right: DARK },
    pink: { left: "#F8C8DC", onLeft: CHARCOAL, right: DARK },
    mint: { left: "#A8DDB5", onLeft: CHARCOAL, right: DARK },
    lavender: { left: "#C9B3E6", onLeft: CHARCOAL, right: DARK }
  };
  var STRIPES = ["#F7A6A0", "#FBC99A", "#FCE9A0", "#A8DDB5", "#A5CCF0", "#C9B3E6"];

  var ASSETS = {
    dark: "/assets/img/brand/lockup-dark.svg",
    light: "/assets/img/brand/lockup-light.svg",
    rainbow: "/assets/img/brand/lockup-rainbow-clear.svg",
    ring: "/assets/img/frames/ring.svg"
  };
  /* 橫式組合（1600 × 400）裡整組與標誌本身的範圍 */
  var LOCKUP_BOX = { x: 140, y: 108, w: 1322, h: 184 };
  var MARK_BOX = { x: 140, y: 108, w: 332, h: 184 };

  /* ---------- 文字 ---------- */
  function chars(s) {
    if (typeof Intl !== "undefined" && Intl.Segmenter) {
      return Array.from(new Intl.Segmenter().segment(s), function (g) { return g.segment; });
    }
    return Array.from(s);
  }
  function clean(s) { return s.replace(/\s+/g, " ").trim(); }

  function setFont(ctx, size, weight, spacing) {
    ctx.font = weight + " " + size + "px " + FONT;
    if ("letterSpacing" in ctx) ctx.letterSpacing = (spacing || 0) + "px";
  }
  /* 放不進欄寬時縮小字級，並往上移一點，讓縮小後的字仍在原本的高度中間 */
  function fitText(ctx, text, x, y, width, size, weight) {
    setFont(ctx, size, weight);
    var w = ctx.measureText(text).width;
    if (w > width) {
      var small = Math.floor(size * width / w);
      setFont(ctx, small, weight);
      y -= (size - small) * 0.36;
    }
    ctx.fillText(text, x, y, width);
  }

  /* ---------- 繪製卡片 ---------- */
  function ready(img) { return img && img.complete && img.naturalWidth > 0; }

  function drawRing(ctx, color) {
    // 與頭像框「開口環」相同的比例：環寬 64、開口在右上 45 度、圓點半徑 30（以直徑 1003 為準）
    var u = RING.r / 501.5;
    ctx.strokeStyle = ctx.fillStyle = color;
    ctx.lineWidth = 64 * u;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.arc(RING.x, RING.y, 470 * u, -34.3 * Math.PI / 180, (360 - 55.7) * Math.PI / 180);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(RING.x + 332.3 * u, RING.y - 332.3 * u, 30 * u, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawPhoto(ctx, side, imgs, photo) {
    var r = RING.r * 440 / 501.5;       // 剛好塞進環的內緣，開口處露出底色
    ctx.save();
    ctx.beginPath();
    ctx.arc(RING.x, RING.y, r, 0, Math.PI * 2);
    ctx.clip();
    ctx.fillStyle = side.bg;
    ctx.fillRect(RING.x - r, RING.y - r, r * 2, r * 2);
    ctx.imageSmoothingQuality = "high";
    if (photo.img) {
      var iw = photo.img.naturalWidth, ih = photo.img.naturalHeight;
      var s = Math.max(2 * r / iw, 2 * r / ih) * photo.zoom / 100;
      ctx.drawImage(photo.img,
        RING.x - iw * s / 2 + photo.panX / 100 * r,
        RING.y - ih * s / 2 + photo.panY / 100 * r, iw * s, ih * s);
    } else {
      // 沒有照片時放社群標誌
      var logo = imgs[photo.logo];
      var mw = r * 1.3, mh = mw * MARK_BOX.h / MARK_BOX.w;
      if (ready(logo)) {
        ctx.drawImage(logo, MARK_BOX.x, MARK_BOX.y, MARK_BOX.w, MARK_BOX.h, RING.x - mw / 2, RING.y - mh / 2, mw, mh);
      }
    }
    ctx.restore();
  }

  function drawField(ctx, side, zh, en, value, x, y, width, size, filled) {
    ctx.fillStyle = side.muted;
    setFont(ctx, 36, 700, 3);
    ctx.fillText(zh, x, y);
    var w = ctx.measureText(zh).width;
    setFont(ctx, 28, 500, 3);
    ctx.fillText(en, x + w + 12, y);
    ctx.fillStyle = filled ? side.text : side.muted;
    fitText(ctx, value, x, y + 24 + size * 0.88, width, size, 700);
  }

  function drawCard(canvas, imgs, state) {
    var ctx = canvas.getContext("2d");
    if (!ctx) return;
    var t = THEMES[state.theme], side = t.right;
    var logoKey = t.rainbow ? "rainbow" : side.lockup;
    ctx.clearRect(0, 0, W, H);
    ctx.save();
    ctx.textBaseline = "alphabetic";

    // 圓角卡片，角落透明
    ctx.beginPath();
    ctx.moveTo(CORNER, 0);
    ctx.arcTo(W, 0, W, H, CORNER);
    ctx.arcTo(W, H, 0, H, CORNER);
    ctx.arcTo(0, H, 0, 0, CORNER);
    ctx.arcTo(0, 0, W, 0, CORNER);
    ctx.closePath();
    ctx.clip();
    ctx.fillStyle = side.bg;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = t.left;
    ctx.fillRect(0, 0, SPLIT, H);

    drawPhoto(ctx, side, imgs, { img: state.photo, zoom: state.zoom, panX: state.panX, panY: state.panY, logo: logoKey });
    if (t.rainbow) {
      if (ready(imgs.ring)) {
        var d = RING.r * 1024 / 501.5;
        ctx.drawImage(imgs.ring, RING.x - d / 2, RING.y - d / 2, d, d);
      }
    } else {
      // 左右兩側的環色互換
      [[0, SPLIT, side.bg], [SPLIT, W - SPLIT, t.left]].forEach(function (half) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(half[0], 0, half[1], H);
        ctx.clip();
        drawRing(ctx, half[2]);
        ctx.restore();
      });
    }

    ctx.fillStyle = t.onLeft;
    setFont(ctx, 92, 900, 10);
    ctx.fillText("社員證", 88, 178);
    setFont(ctx, 34, 700, 4);
    ctx.fillText("MEMBER CARD", 88, H - 76);

    if (ready(imgs[logoKey])) {
      var lw = 640;
      ctx.drawImage(imgs[logoKey], LOCKUP_BOX.x, LOCKUP_BOX.y, LOCKUP_BOX.w, LOCKUP_BOX.h,
        COL.x, 98, lw, lw * LOCKUP_BOX.h / LOCKUP_BOX.w);
    }

    var half = (COL.w - 40) / 2;
    drawField(ctx, side, "社員", "MEMBER", state.name || state.sampleName, COL.x, 320, COL.w, 132, !!state.name);
    ctx.fillStyle = side.line;
    ctx.fillRect(COL.x, 530, COL.w, 4);
    drawField(ctx, side, "身分", "STATUS", "Discord 社員", COL.x, 612, COL.w, 60, true);
    drawField(ctx, side, "編號", "NO.", state.no || "—", COL.x, 780, half, 60, !!state.no);
    drawField(ctx, side, "入社日", "JOINED", state.date || "—", COL.x + half + 40, 780, half, 60, !!state.date);

    ctx.fillStyle = side.muted;
    setFont(ctx, 34, 700, 2);
    ctx.fillText("asdtw.org", COL.x, H - 76);

    if (t.rainbow) {
      STRIPES.forEach(function (c, i) {
        ctx.fillStyle = c;
        ctx.fillRect(Math.round(i * W / 6), H - 28, Math.ceil(W / 6) + 1, 28);
      });
    }
    ctx.restore();
  }

  document.addEventListener("DOMContentLoaded", function () {
    var box = document.querySelector("[data-member-card]");
    if (!box) return;
    var fallback = document.querySelector("[data-member-card-fallback]");
    if (fallback) fallback.hidden = true;
    box.hidden = false;

    function el(name) { return box.querySelector("[data-card-" + name + "]"); }
    var canvas = el("canvas"), dropzone = el("dropzone"), statusEl = el("status");
    var nameInput = el("name"), noInput = el("no"), dateInput = el("date");
    var fileInput = el("photo"), fileNote = el("photo-note"), photoPanel = el("photo-panel");
    var downloadBtn = el("download"), downloadHint = el("download-hint");
    var sliders = {
      zoom: { input: el("zoom"), out: el("zoom-out"), min: 50, max: 300, start: 100 },
      panX: { input: el("x"), out: el("x-out"), min: -100, max: 100, start: 0 },
      panY: { input: el("y"), out: el("y-out"), min: -100, max: 100, start: 0 }
    };

    function msg(key) { return box.getAttribute("data-msg-" + key) || ""; }

    var state = { theme: "coral", name: "", no: "", date: "", photo: null, zoom: 100, panX: 0, panY: 0, sampleName: msg("sample-name") };
    var photoUrl = null;
    var imgs = {};

    function announce(text) {
      if (!text) return;
      statusEl.textContent = "";
      window.setTimeout(function () { statusEl.textContent = text; }, 50);
    }
    function themeLabel() {
      return box.querySelector('button[data-card-theme="' + state.theme + '"]').getAttribute("data-label");
    }
    /* 用函式當取代值，名字裡的 $ 才不會被當成特殊符號 */
    function fill(tpl, values) {
      return tpl.replace(/\{(\w+)\}/g, function (m, k) { return k in values ? values[k] : m; });
    }

    var queued = false;
    function render() {
      if (queued) return;
      queued = true;
      window.requestAnimationFrame(function () {
        queued = false;
        drawCard(canvas, imgs, state);
        var none = msg("empty");
        canvas.setAttribute("aria-label", fill(msg("canvas"), {
          theme: themeLabel(), name: state.name || none, no: state.no || none, date: state.date || none,
          photo: msg(state.photo ? "photo-own" : "photo-logo")
        }));
      });
    }

    Object.keys(ASSETS).forEach(function (key) {
      var img = new Image();
      img.onload = render;
      img.src = ASSETS[key];
      imgs[key] = img;
    });

    /* ---------- 文字欄位 ---------- */
    /* 超過上限時只擋下剛輸入的字，游標後面原有的字不動（和 maxlength 相同）；
       不用 maxlength，是因為它把部分表情符號算成好幾個字，也會切斷注音、拼音還沒選字的內容 */
    function limit(input, max) {
      var v = input.value;
      if (chars(v).length <= max) return;
      var pos = input.selectionStart === null ? v.length : input.selectionStart;
      var after = chars(v.slice(pos)).slice(0, max);
      var before = chars(v.slice(0, pos)).slice(0, max - after.length).join("");
      input.value = before + after.join("");
      input.setSelectionRange(before.length, before.length);
    }
    function bindText(input, key, max) {
      var composing = false;
      function update() {
        if (!composing) limit(input, max);
        state[key] = clean(chars(input.value).slice(0, max).join(""));
        if (key === "name") {
          downloadBtn.disabled = !state.name;
          downloadHint.hidden = !!state.name;
        }
        render();
      }
      input.addEventListener("compositionstart", function () { composing = true; });
      input.addEventListener("compositionend", function () { composing = false; update(); });
      input.addEventListener("input", update);
      update();                         // 重新整理後瀏覽器可能保留欄位內容
    }
    function updateDate() {
      state.date = /^\d{4}-\d{2}-\d{2}$/.test(dateInput.value) ? dateInput.value.replace(/-/g, ".") : "";
      render();
    }
    dateInput.addEventListener("input", updateDate);
    dateInput.addEventListener("change", updateDate);

    /* ---------- 卡片配色 ---------- */
    box.addEventListener("click", function (e) {
      var btn = e.target.closest("button[data-card-theme]");
      if (!btn) return;
      state.theme = btn.getAttribute("data-card-theme");
      box.querySelectorAll("button[data-card-theme]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      render();
      announce(fill(msg("theme-updated"), { v: themeLabel() }));
    });

    /* ---------- 照片 ---------- */
    function setSlider(key, value) {
      var s = sliders[key];
      state[key] = Math.max(s.min, Math.min(s.max, Math.round(value)));
      var text = (key !== "zoom" && state[key] > 0 ? "+" : "") + state[key] + "%";
      s.input.value = String(state[key]);
      // <output> 的即時播報已在 HTML 關掉（aria-live="off"），數值由滑桿的 aria-valuetext 帶出，避免念兩次
      s.input.setAttribute("aria-valuetext", text);
      s.out.textContent = text;
    }
    function resetPhoto() {
      Object.keys(sliders).forEach(function (k) { setSlider(k, sliders[k].start); });
      render();
    }
    Object.keys(sliders).forEach(function (key) {
      sliders[key].input.addEventListener("input", function () {
        setSlider(key, Number(sliders[key].input.value));
        render();
      });
    });

    function setPhoto(img, url, note) {
      if (photoUrl) URL.revokeObjectURL(photoUrl);
      photoUrl = url;
      state.photo = img;
      photoPanel.hidden = !img;
      canvas.classList.toggle("has-photo", !!img);
      fileNote.textContent = note;
      fileInput.removeAttribute("aria-invalid");
      resetPhoto();
      announce(note);
    }
    function loadFile(file) {
      if (!file) return;
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () { setPhoto(img, url, fill(msg("file-chosen"), { name: file.name })); };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        fileNote.textContent = msg("file-error");
        fileInput.setAttribute("aria-invalid", "true");  // 錯誤訊息在 aria-describedby 指向的段落裡
        announce(msg("file-error"));
      };
      img.src = url;
    }
    fileInput.addEventListener("change", function () { loadFile(fileInput.files && fileInput.files[0]); });
    ["dragenter", "dragover", "dragleave", "dragend", "drop"].forEach(function (type) {
      dropzone.addEventListener(type, function (e) {
        e.preventDefault();
        dropzone.classList.toggle("is-dragover", type === "dragenter" || type === "dragover");
        if (type === "drop" && e.dataTransfer) loadFile(e.dataTransfer.files[0]);
      });
    });
    el("photo-reset").addEventListener("click", function () {
      resetPhoto();
      announce(msg("photo-reset"));
    });
    el("photo-remove").addEventListener("click", function () {
      fileInput.value = "";
      setPhoto(null, null, msg("no-file"));
      fileInput.focus();                // 按鈕隨照片設定一起隱藏，焦點交還給選擇照片
    });

    /* 只有從照片圓圈裡開始拖曳才移動照片；手機上在卡片其他地方滑動仍可捲動頁面 */
    function onPhoto(x, y) {
      var rect = canvas.getBoundingClientRect();
      if (!state.photo || !rect.width) return false;
      var k = W / rect.width;
      return Math.hypot((x - rect.left) * k - RING.x, (y - rect.top) * k - RING.y) <= RING.r;
    }
    var drag = null;
    canvas.addEventListener("touchstart", function (e) {
      if (e.touches.length === 1 && onPhoto(e.touches[0].clientX, e.touches[0].clientY)) e.preventDefault();
    }, { passive: false });
    canvas.addEventListener("pointerdown", function (e) {
      if (e.button || !onPhoto(e.clientX, e.clientY)) return;
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY, panX: state.panX, panY: state.panY };
      canvas.classList.add("is-dragging");
      try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* 忽略 */ }
    });
    canvas.addEventListener("pointermove", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      var k = 100 * W / canvas.getBoundingClientRect().width / (RING.r * 440 / 501.5);
      setSlider("panX", drag.panX + (e.clientX - drag.x) * k);
      setSlider("panY", drag.panY + (e.clientY - drag.y) * k);
      render();
    });
    ["pointerup", "pointercancel"].forEach(function (type) {
      canvas.addEventListener(type, function (e) {
        if (!drag || e.pointerId !== drag.id) return;
        drag = null;
        canvas.classList.remove("is-dragging");
      });
    });

    /* ---------- 下載 ---------- */
    downloadBtn.addEventListener("click", function () {
      if (!state.name) return;
      var out = document.createElement("canvas");
      out.width = W;
      out.height = H;
      drawCard(out, imgs, state);
      out.toBlob(function (blob) {
        if (!blob) return;
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "asdtw-member-card-" + state.theme + ".png";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
        announce(fill(msg("downloaded"), { s: W + " × " + H }));
      }, "image/png");
    });

    bindText(nameInput, "name", NAME_MAX);
    bindText(noInput, "no", NO_MAX);
    updateDate();
    resetPhoto();
  });
})();

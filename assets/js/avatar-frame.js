/* 頭像框本機圖片合成器（只在含 [data-avatar-frame] 的文章頁以 defer 載入）。
 * 全程在使用者瀏覽器本機的 <canvas> 合成並匯出 PNG，不傳送圖片、不發出外部請求、不儲存任何資料。
 * 沒有 JavaScript 時，合成器維持 hidden，頁面顯示 [data-avatar-frame-fallback] 提示框。
 */
(function () {
  "use strict";

  var STYLES = ["ring", "band", "strip"];
  var COLORS = ["sky", "cream", "charcoal", "coral", "ivory", "pink", "mint", "lavender"];
  var FRAMES = {};
  STYLES.forEach(function (st) {
    FRAMES[st + "-rainbow"] = "/assets/img/frames/" + st + ".svg";
    COLORS.forEach(function (c) { FRAMES[st + "-" + c] = "/assets/img/frames/solid/" + st + "-" + c + ".svg"; });
  });

  var BG_COLORS = {
    transparent: "",
    paper: "#f8f6ec",
    charcoal: "#3a3a3c",
    white: "#ffffff",
    black: "#000000"
  };

  document.addEventListener("DOMContentLoaded", function () {
    var box = document.querySelector("[data-avatar-frame]");
    if (!box) return;
    var fallback = document.querySelector("[data-avatar-frame-fallback]");
    if (fallback) fallback.hidden = true;
    box.hidden = false;

    var canvas = box.querySelector("[data-avatar-canvas]");
    var dropzone = box.querySelector("[data-avatar-dropzone]");
    var fileInput = box.querySelector("[data-avatar-input]");
    var fileNameEl = box.querySelector("[data-avatar-filename]");
    var zoomInput = box.querySelector("[data-avatar-zoom]");
    var panXInput = box.querySelector("[data-avatar-x]");
    var panYInput = box.querySelector("[data-avatar-y]");
    var zoomOut = box.querySelector("[data-avatar-zoom-out]");
    var panXOut = box.querySelector("[data-avatar-x-out]");
    var panYOut = box.querySelector("[data-avatar-y-out]");
    var resetBtn = box.querySelector("[data-avatar-reset]");
    var downloadBtn = box.querySelector("[data-avatar-download]");
    var downloadHint = box.querySelector("[data-avatar-download-hint]");
    var statusEl = box.querySelector("[data-avatar-status]");

    var state = {
      style: "ring",
      color: "rainbow",
      crop: "outer",
      bg: "transparent",
      size: 1024,
      zoom: 100,
      panX: 0,
      panY: 0
    };

    var frameImgs = {};
    var userImg = null;
    var currentObjectUrl = null;

    function msg(attr) {
      return box.getAttribute("data-msg-" + attr) || "";
    }

    function announce(text) {
      if (!statusEl || !text) return;
      statusEl.textContent = "";
      window.setTimeout(function () { statusEl.textContent = text; }, 50);
    }

    function clamp(v, min, max) {
      return Math.max(min, Math.min(max, v));
    }

    function fmtSigned(v) {
      return (v > 0 ? "+" : "") + String(v) + "%";
    }

    function activeLabel(attr, val) {
      var btn = box.querySelector("button[" + attr + '="' + val + '"]');
      return btn ? (btn.getAttribute("data-label") || btn.textContent.trim()) : "";
    }

    // 滑桿旁的數字（<output>）預設是即時訊息區，拖動時報讀器會把數值念兩次；HTML 已關掉它的即時播報（aria-live="off"），
    // 改由滑桿自己的 aria-valuetext 帶出同樣的文字（含百分比與正負號）
    function showValue(input, out, text) {
      out.textContent = text;
      input.setAttribute("aria-valuetext", text);
    }
    function syncSliders() {
      zoomInput.value = String(state.zoom);
      panXInput.value = String(state.panX);
      panYInput.value = String(state.panY);
      showValue(zoomInput, zoomOut, String(state.zoom) + "%");
      showValue(panXInput, panXOut, fmtSigned(state.panX));
      showValue(panYInput, panYOut, fmtSigned(state.panY));
    }

    function syncButtons() {
      box.querySelectorAll("button[data-frame-style]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-frame-style") === state.style));
      });
      box.querySelectorAll("button[data-frame-color]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-frame-color") === state.color));
      });
      box.querySelectorAll("button[data-frame-crop]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-frame-crop") === state.crop));
      });
      box.querySelectorAll("button[data-frame-bg]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-frame-bg") === state.bg));
      });
      box.querySelectorAll("button[data-frame-size]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(Number(b.getAttribute("data-frame-size")) === state.size));
      });
    }

    function updateCanvasLabel() {
      var tpl = msg(userImg ? "canvas-ready" : "canvas-sample");
      var sLabel = activeLabel("data-frame-style", state.style);
      var cLabel = activeLabel("data-frame-crop", state.crop);
      canvas.setAttribute("aria-label", tpl.replace("{style}", sLabel).replace("{crop}", cLabel));
    }

    function clipRadius(size) {
      if (state.crop === "outer") return size * (500 / 1024);
      if (state.crop === "inner") return size * ((state.style === "band" ? 400 : state.style === "strip" ? 400 : 433) / 1024);
      return 0;
    }

    function drawPlaceholder(ctx, size) {
      var fill = state.bg === "transparent" ? "#9fb7c9" : BG_COLORS[state.bg];
      ctx.fillStyle = fill;
      ctx.fillRect(0, 0, size, size);

      var scale = state.zoom / 100;
      var cx = size * 0.5 + (state.panX / 100) * (size * 0.5);
      var cy = size * 0.5 + (state.panY / 100) * (size * 0.5);
      var fg = (state.bg === "paper" || state.bg === "white") ? "#6f8799" : "#fff6ec";

      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(scale, scale);
      ctx.fillStyle = fg;
      ctx.globalAlpha = 0.85;
      ctx.beginPath();
      ctx.arc(0, -size * 0.09, size * 0.135, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(0, size * 0.34, size * 0.27, Math.PI * 1.12, Math.PI * 1.88);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    function drawTo(targetCanvas, size) {
      var ctx = targetCanvas.getContext("2d");
      if (!ctx) return;
      ctx.clearRect(0, 0, size, size);

      ctx.save();
      var r = clipRadius(size);
      if (r > 0) {
        ctx.beginPath();
        ctx.arc(size / 2, size / 2, r, 0, Math.PI * 2);
        ctx.closePath();
        ctx.clip();
      }

      if (userImg) {
        if (BG_COLORS[state.bg]) {
          ctx.fillStyle = BG_COLORS[state.bg];
          ctx.fillRect(0, 0, size, size);
        }
        var iw = userImg.naturalWidth || userImg.width;
        var ih = userImg.naturalHeight || userImg.height;
        if (iw > 0 && ih > 0) {
          var baseScale = Math.max(size / iw, size / ih);
          var s = baseScale * (state.zoom / 100);
          var dw = iw * s;
          var dh = ih * s;
          var dx = (size - dw) / 2 + (state.panX / 100) * (size * 0.5);
          var dy = (size - dh) / 2 + (state.panY / 100) * (size * 0.5);
          ctx.imageSmoothingEnabled = true;
          ctx.imageSmoothingQuality = "high";
          ctx.drawImage(userImg, dx, dy, dw, dh);
        }
      } else {
        drawPlaceholder(ctx, size);
      }
      ctx.restore();

      var frame = frameImgs[state.style + "-" + state.color];
      if (frame && frame.complete && (frame.naturalWidth || frame.width)) {
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.drawImage(frame, 0, 0, size, size);
      }
    }

    function render() {
      drawTo(canvas, 1024);
      updateCanvasLabel();
    }

    Object.keys(FRAMES).forEach(function (key) {
      var img = new Image();
      img.onload = function () {
        if (typeof img.decode === "function") {
          img.decode().then(render, render);
        } else {
          render();
        }
      };
      img.src = FRAMES[key];
      frameImgs[key] = img;
    });

    function loadFile(file) {
      if (!file) return;
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        if (currentObjectUrl) URL.revokeObjectURL(currentObjectUrl);
        currentObjectUrl = url;
        userImg = img;
        state.zoom = 100;
        state.panX = 0;
        state.panY = 0;
        syncSliders();
        downloadBtn.disabled = false;
        if (downloadHint) downloadHint.hidden = true;
        var loadedText = msg("file-chosen").replace("{name}", file.name);
        fileNameEl.textContent = loadedText;
        fileInput.removeAttribute("aria-invalid");
        render();
        announce(loadedText);
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        var errText = msg("file-error");
        fileNameEl.textContent = errText;
        fileInput.setAttribute("aria-invalid", "true");  // 錯誤訊息在 aria-describedby 指向的段落裡
        announce(errText);
      };
      img.src = url;
    }

    fileInput.addEventListener("change", function () {
      if (fileInput.files && fileInput.files[0]) {
        loadFile(fileInput.files[0]);
      }
    });

    if (dropzone) {
      ["dragenter", "dragover"].forEach(function (ev) {
        dropzone.addEventListener(ev, function (e) {
          e.preventDefault();
          dropzone.classList.add("is-dragover");
        });
      });
      ["dragleave", "dragend", "drop"].forEach(function (ev) {
        dropzone.addEventListener(ev, function (e) {
          e.preventDefault();
          dropzone.classList.remove("is-dragover");
          if (ev === "drop" && e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
            loadFile(e.dataTransfer.files[0]);
          }
        });
      });
    }

    box.addEventListener("click", function (e) {
      var btn = e.target.closest("button");
      if (!btn) return;
      var changedLabel = "";
      if (btn.hasAttribute("data-frame-style")) {
        state.style = btn.getAttribute("data-frame-style");
        changedLabel = activeLabel("data-frame-style", state.style);
      } else if (btn.hasAttribute("data-frame-color")) {
        state.color = btn.getAttribute("data-frame-color");
        changedLabel = activeLabel("data-frame-color", state.color);
      } else if (btn.hasAttribute("data-frame-crop")) {
        state.crop = btn.getAttribute("data-frame-crop");
        changedLabel = activeLabel("data-frame-crop", state.crop);
      } else if (btn.hasAttribute("data-frame-bg")) {
        state.bg = btn.getAttribute("data-frame-bg");
        changedLabel = activeLabel("data-frame-bg", state.bg);
      } else if (btn.hasAttribute("data-frame-size")) {
        state.size = Number(btn.getAttribute("data-frame-size")) || 1024;
        changedLabel = activeLabel("data-frame-size", String(state.size));
      } else {
        return;
      }
      syncButtons();
      render();
      if (changedLabel) {
        announce(msg("status-updated").replace("{v}", changedLabel));
      }
    });

    zoomInput.addEventListener("input", function () {
      state.zoom = clamp(Number(zoomInput.value) || 100, 50, 300);
      showValue(zoomInput, zoomOut, String(state.zoom) + "%");
      render();
    });
    panXInput.addEventListener("input", function () {
      state.panX = clamp(Number(panXInput.value) || 0, -100, 100);
      showValue(panXInput, panXOut, fmtSigned(state.panX));
      render();
    });
    panYInput.addEventListener("input", function () {
      state.panY = clamp(Number(panYInput.value) || 0, -100, 100);
      showValue(panYInput, panYOut, fmtSigned(state.panY));
      render();
    });

    resetBtn.addEventListener("click", function () {
      state.zoom = 100;
      state.panX = 0;
      state.panY = 0;
      syncSliders();
      render();
      announce(msg("status-reset"));
    });

    var drag = null;
    canvas.addEventListener("pointerdown", function (e) {
      if (e.button && e.button !== 0) return;
      drag = {
        id: e.pointerId,
        startX: e.clientX,
        startY: e.clientY,
        panX: state.panX,
        panY: state.panY
      };
      canvas.classList.add("is-dragging");
      if (canvas.setPointerCapture) {
        try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* 忽略 */ }
      }
    });

    canvas.addEventListener("pointermove", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      var rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      var dx = ((e.clientX - drag.startX) / rect.width) * 200;
      var dy = ((e.clientY - drag.startY) / rect.height) * 200;
      state.panX = clamp(Math.round(drag.panX + dx), -100, 100);
      state.panY = clamp(Math.round(drag.panY + dy), -100, 100);
      syncSliders();
      render();
    });

    function endDrag(e) {
      if (!drag || (e && e.pointerId !== drag.id)) return;
      canvas.classList.remove("is-dragging");
      drag = null;
    }
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", endDrag);

    downloadBtn.addEventListener("click", function () {
      if (!userImg) return;
      var outSize = state.size;
      var out = document.createElement("canvas");
      out.width = outSize;
      out.height = outSize;
      drawTo(out, outSize);

      var fname = "asdtw-avatar-" + state.style + (state.color === "rainbow" ? "" : "-" + state.color) + "-" + outSize + ".png";
      function triggerDownload(href, revoke) {
        var a = document.createElement("a");
        a.href = href;
        a.download = fname;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        if (revoke) {
          window.setTimeout(function () { URL.revokeObjectURL(href); }, 1000);
        }
        announce(msg("status-downloaded").replace("{s}", outSize + " × " + outSize));
      }

      if (typeof out.toBlob === "function") {
        out.toBlob(function (blob) {
          if (blob) {
            triggerDownload(URL.createObjectURL(blob), true);
          } else {
            triggerDownload(out.toDataURL("image/png"), false);
          }
        }, "image/png");
      } else {
        triggerDownload(out.toDataURL("image/png"), false);
      }
    });

    syncButtons();
    syncSliders();
    render();
  });
})();

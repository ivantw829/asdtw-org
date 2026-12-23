// 無障礙瀏覽器實測（只在 CI 與本機手動執行，不會上線到網站）。
// 以 axe-core 掃代表頁面 × 配色與字級，另外斷言：320px 寬不得出現水平捲軸（WCAG 1.4.10）、
// 頁面不得連到本站以外的主機（隱私聲明：唯一的例外是文章頁的留言區會連 giscus.app）。
//
// 用法：先起本機伺服器 python3 authoring/serve.py 8000，再執行
//   NODE_PATH=<裝了 playwright-core 與 @axe-core/playwright 的 node_modules> node .github/a11y/scan.cjs [http://localhost:8000]
// 版本釘在 .github/workflows/ci.yml 的安裝步驟。axe 只能找出一部分問題，不能取代人工與報讀器測試。
const { chromium } = require("playwright-core");
const axe = require("@axe-core/playwright");
const AxeBuilder = axe.AxeBuilder || axe.default || axe;

const BASE = (process.argv[2] || "http://localhost:8000").replace(/\/$/, "");
const PREFS_KEY = "asdtw-prefs"; // 與 assets/js/prefs.js 的 KEY 相同

// 十三個公開頁（中文）、404、四篇代表文章（圖表與表格、頭像框合成器表單、社員證產生器表單、一般文章），以及英、日文各數頁
const PAGES = [
  "/", "/about", "/positions", "/actions", "/articles", "/resources", "/accessibility",
  "/faq", "/directory", "/glossary", "/migrant-fact-check", "/collaborate", "/anti-fraud", "/sponsor", "/finances", "/sitemap", "/no-such-page",
  "/articles/election-2026-results", "/articles/pride-avatar-frame", "/articles/member-card", "/articles/kh-pride-2026",
  "/en/", "/ja/", "/en/articles", "/ja/articles", "/en/articles/election-2026-results", "/ja/finances", "/en/migrant-fact-check", "/fact-check/drug-shelter", "/ja/fact-check/welfare-unfair",
];
const SMALL = { width: 320, height: 640 };
const STATES = [
  { name: "淺色", prefs: { theme: "default" } },
  { name: "深色", prefs: { theme: "dark" } },
  { name: "高對比", prefs: { theme: "high" } },
  { name: "系統深色", context: { colorScheme: "dark" } },
  { name: "系統高對比", context: { contrast: "more" } },
  { name: "320px／字級大", prefs: { text: "2" }, context: { viewport: SMALL }, reflow: true },
  { name: "320px／字級最大", prefs: { text: "4" }, context: { viewport: SMALL }, reflow: true },
];
const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];
// 唯一允許的第三方：文章頁（原文與譯文）的 giscus 留言。請求一律攔下不放行，只記錄是否符合隱私聲明
const allowedExternal = (path, host) => host === "giscus.app" && /\/articles\/[^/]+$/.test(path);

(async () => {
  let browser;
  try {
    browser = await chromium.launch({ channel: "chrome" }); // GitHub 的 ubuntu runner 與一般開發機都有 Chrome
  } catch (e) {
    browser = await chromium.launch(); // 沒有 Chrome 時用 playwright 自己的 Chromium（需先 npx playwright-core install chromium）
  }
  const problems = new Map(); // 訊息 → 出現的「頁面（狀態）」清單
  const note = (msg, where) => problems.set(msg, [...(problems.get(msg) || []), where]);
  let runs = 0;

  for (const st of STATES) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: "reduce", ...(st.context || {}) });
    if (st.prefs) {
      await context.addInitScript(([k, v]) => { try { localStorage.setItem(k, v); } catch (e) { /* 忽略 */ } }, [PREFS_KEY, JSON.stringify(st.prefs)]);
    }
    const external = new Set();
    await context.route((url) => !url.href.startsWith(BASE), (route) => { external.add(new URL(route.request().url()).host); return route.abort(); });

    for (const path of PAGES) {
      const where = `${path}（${st.name}）`;
      const page = await context.newPage();
      external.clear();
      await page.goto(BASE + path, { waitUntil: "load" });
      // 收合的內容（閱讀設定、問答、帳目明細、圖片完整說明）展開後才掃得到
      await page.evaluate(() => document.querySelectorAll("details").forEach((d) => { d.open = true; }));
      const result = await new AxeBuilder({ page }).withTags(TAGS).exclude("[data-comments-mount]").analyze();
      runs += 1;
      for (const v of result.violations) {
        for (const n of v.nodes) note(`[axe ${v.id}／${v.impact}] ${v.help}：${n.target.join(" ")}`, where);
      }
      if (st.reflow) {
        const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
        if (over > 1) note(`[重排] 320px 寬出現水平捲軸（多出 ${over}px，WCAG 1.4.10）`, where);
      }
      for (const host of external) {
        if (!allowedExternal(path, host)) note(`[隱私] 頁面連到外部主機 ${host}（隱私聲明只允許文章頁連 giscus.app）`, where);
      }
      await page.close();
    }
    await context.close();
  }
  await browser.close();

  if (!problems.size) {
    console.log(`✓ 無障礙瀏覽器實測通過（${PAGES.length} 頁 × ${STATES.length} 種狀態，共 ${runs} 次掃描）`);
    return;
  }
  console.error(`✗ 無障礙瀏覽器實測發現 ${problems.size} 種問題（${PAGES.length} 頁 × ${STATES.length} 種狀態）：`);
  for (const [msg, wheres] of problems) {
    const shown = wheres.slice(0, 4).join("、") + (wheres.length > 4 ? ` 等 ${wheres.length} 處` : "");
    console.error(`  - ${msg}\n      ${shown}`);
  }
  process.exit(1);
})().catch((e) => { console.error(e); process.exit(2); });

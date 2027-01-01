# 福爾摩沙自閉大公社官方網站

[網站](https://asdtw.org/)

福爾摩沙自閉大公社是建立在 Discord 上的社群，創立於 2026 年 7 月 31 日，以身心障礙者與性別、性傾向少數為主體，在線上互相支持，也一起走上街頭參與社會運動。這個 repo 是社群官方網站的原始碼，你在網站上看到的每一頁都來自這裡。

## 網站內容

| 頁面 | 內容 |
|---|---|
| [首頁](https://asdtw.org/) | 社群簡介、最近的行動、最新文章與常用入口 |
| [關於與加入須知](https://asdtw.org/about) | 社群立場、歡迎對象、身分組說明、社群秩序與加入方式 |
| [常見問題](https://asdtw.org/faq) | 加入資格、無診斷自我認同、自由潛水、通知設定與投稿合作問答 |
| [我們的立場](https://asdtw.org/positions) | 延伸首頁四點主張，說明社群在具體議題上的立場 |
| [核心概念與詞彙表](https://asdtw.org/glossary) | 健全主義、障礙社會模式、神經多樣性典範、雙重同理問題、AAC 等核心詞彙 |
| [外籍移工事實查核專區](https://asdtw.org/migrant-fact-check) | 愛聯說與立委質詢查核中關於外籍移工的說法，逐條附判定、一句話結論與資料來源，可依主題與判定篩選；每條說法另有專屬頁（`/fact-check/<id>`），分享連結的預覽圖就是查核結果圖，也能下載直式分享圖 |
| [行動紀錄](https://asdtw.org/actions) | 社群參與過的遊行、聚會與技術支援，由新到舊排列 |
| [文章](https://asdtw.org/articles) | 行動記事、社群公告、議題觀點與技術教學 |
| [支持與求助資源](https://asdtw.org/resources) | 支援文字協談的危機專線、身心科與諮商就醫指南、CRPD 與法律扶助管道 |
| [倡議者名錄與友站](https://asdtw.org/directory) | 中文區神經多樣自我倡議者與盟友名錄（可依特質篩選）及技術支援專案 |
| [合作、採訪與研究須知](https://asdtw.org/collaborate) | 學術問卷與受訪招募事前審核、媒體採訪隱私原則、文章授權與標誌規範 |
| [防詐騙聲明](https://asdtw.org/anti-fraud) | 官方網址與帳號、付款要求的查證方式、Discord 盜帳號手法與遇到可疑情況的處理步驟 |
| [贊助我們](https://asdtw.org/sponsor) | 目前的贊助方式、款項的公開與確認官方募款管道 |
| [帳目公開](https://asdtw.org/finances) | 每月收入、花費與明細，月底的現金資產、其他資產與秘書處墊款 |
| [無障礙與聯絡](https://asdtw.org/accessibility) | 閱讀設定的用法、無障礙措施、聯絡方式與隱私說明 |

想追蹤新文章，可以用 RSS 閱讀器訂閱 <https://asdtw.org/feed.xml>。

## 加入社群

我們歡迎任何程度的身心障礙者，以及任何性別、任何性傾向的人。健全者與異性戀者也可以加入，但本社群以當事人的需求為優先，所以加入前請先讀完[關於與加入須知](https://asdtw.org/about)，再透過 [Discord 邀請連結](https://discord.gg/NV6Y4vcUNt)加入。管理員依本社群的綱領維持秩序，詳見關於頁的「社群秩序」。

## 無障礙與隱私

網站每一頁都有閱讀設定，可以調整字級（最大到 200%）並切換預設、深色與高對比三種配色，系統開啟深色模式或提高對比時也會自動套用。所有功能都能只用鍵盤操作，文字對比以 7:1 為目標，並由自動檢查驗證，並已通過數位發展部 Freego 的 AA 等級自動檢測，但尚未經過第三方的人工無障礙稽核，尚未做到的地方列在[無障礙與聯絡](https://asdtw.org/accessibility)頁。

本站不使用 Cookie，不使用分析或追蹤工具，不載入外部字體，也不列出社員名單，刊登的現場照片皆已模糊人臉，閱讀設定只存在你瀏覽器的本機儲存空間，不會送出。唯一的外部腳本是文章頁底部的留言區：由 giscus 提供，讀者捲動到留言區附近時瀏覽器才會連到 giscus 與 GitHub（只看文章不會連線），留言需以 GitHub 帳號登入，並公開存放在本 repo 的 GitHub Discussions。網站由 GitHub Pages 代管，GitHub 可能依其政策記錄連線資料。

## 聯絡我們

媒體採訪、團體合作、內容更正與無障礙問題回報，請來信 <info@asdtw.org>。回報網站錯誤或無障礙問題時，也可以在本 repo 開 issue，請附上是哪一頁，以及你使用的裝置、瀏覽器與輔助科技。

## 參與網站維護

網站是純靜態的 HTML、CSS 與少量 JavaScript，部署在 GitHub Pages，沒有 build 步驟。想投稿文章，請先讀網站上的〈[投稿指引](https://asdtw.org/articles/writing-guide)〉，再到 Discord 開工單。想協助修改網站，請先讀[網站維護手冊](MAINTENANCE.md)，各項工作的細節在 [CONTRIBUTING.md](CONTRIBUTING.md)，使用 AI coding agent 時，共用規範在 [AGENTS.md](AGENTS.md)，各類工作的細節在 [authoring/agents/](authoring/agents/)。

## 授權

本 repo 的內容分成三種授權：

| 範圍 | 授權 |
|---|---|
| 網站原始碼（HTML 結構、CSS、JavaScript 與 `authoring/` 的腳本） | [MIT 授權](LICENSE) |
| 文章（`articles/` 與 `data/articles.json`） | [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/deed.zh-hant)，著作權屬各篇作者，以社群名義發表的文章屬福爾摩沙自閉大公社 |
| 綱領、標誌與其他品牌素材、各頁文案 | 福爾摩沙自閉大公社保留所有權利；所有繪師皆不接受 AI 二次創作 |
| 另開新視窗圖示（`assets/img/icons/external-link.svg`） | 取自 [Feather Icons](https://github.com/feathericons/feather)，MIT 授權，Copyright (c) 2013-2017 Cole Bemis |

依 CC BY-NC-ND 4.0，你可以在非商業用途下完整轉載文章，但要標明作者、原文連結與授權方式，不得改寫或節錄後改作。商業使用或其他用途，請來信 <info@asdtw.org>。

"""多語系（i18n）共用定義。build-shared／build-lists／build-members／build-sitemap／check 都從這裡讀，
語系代碼、站名、分類譯名、日期與人數格式只有這一份。"""

import html

DEFAULT_LOCALE = "zh"
LOCALE_ORDER = ("zh", "en", "ja")
# 頁首主要導覽的頁面（每頁導覽有 aria-current="page" 指向自己）
NAV_PAGES = (
    "index.html",
    "about.html",
    "positions.html",
    "actions.html",
    "articles.html",
    "resources.html",
    "sponsor.html",
    "accessibility.html",
)
# 三語對應的公開頁：導覽頁面＋從頁尾與內頁連結的常設公開頁（常見問題、名錄與友站、詞彙表、外籍移工事實查核專區、合作須知、防詐騙聲明、帳目公開、網站導覽）
PUBLIC_PAGES = NAV_PAGES + (
    "faq.html",
    "directory.html",
    "glossary.html",
    "migrant-fact-check.html",
    "collaborate.html",
    "anti-fraud.html",
    "finances.html",
    "sitemap.html",
)

MONTHS_EN = (
    "",
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

LOCALES = {
    "zh": {
        "html_lang": "zh-Hant-TW",
        "og_locale": "zh_TW",
        "prefix": "",
        "name": "繁體中文",
        "site_name": "福爾摩沙自閉大公社",
        "lang_nav_label": "語言切換",
        # 文章沒有這個語系的版本時，語言切換連結會到該語系的文章列表：連結裡補這句只給報讀器讀的說明（以該語系書寫）
        "lang_switch_fallback": "（文章列表；這篇文章沒有中文版）",
        "external_marker": "另開新視窗",
        "og_image_alt": "珊瑚紅底，米白色的站名「福爾摩沙自閉大公社」與英文名 Formosa Autistic Commune，右側是半透明的無限符號標誌",
        "categories": {
            "社群公告": "社群公告",
            "議題觀點": "議題觀點",
            "技術教學": "技術教學",
            "行動記事": "行動記事",
        },
        "empty_latest": "還沒有文章，敬請期待。",
        # 帳目公開（finances_lib.py 產生 finances.html 的月份卡片）
        "finance": {
            "empty": "還沒有公開的帳目。", "as_of": "截至 {date}", "caption_of": "（{month}）",
            "published": "公布於 ", "details": "收支明細與資產負債", "colon": "：", "none": "本月沒有紀錄。",
            "month_income": "本月收入", "month_spending": "本月花費", "cash": "現金資產",
            "advance": "負債：籌備組墊款", "other_assets": "其他資產（取得成本）",
            "income": "收入", "expense": "支出", "repayments": "歸還籌備組墊款", "repay_item": "歸還墊款",
            "paid_advance": "籌備組墊付", "subtotal": "小計", "acquired": "取得於 {date}",
            "col_date": "日期", "col_item": "項目", "col_amount": "金額", "col_kind": "類別",
            "balance_sheet": "月底資產與負債", "bs_assets": "資產", "bs_liabilities": "負債",
            "year_title": "{year} 年全年結算", "year_income": "全年收入", "year_spending": "全年支出", "year_net": "結餘",
            "year_months": "各月收支", "col_month": "月份", "year_total": "全年合計", "year_caption_of": "（{year} 年）",
            "opening_line": "月初現金 {cash}；月初籌備組墊款 {advance}。",
            "categories": {
                "贊助": "贊助", "活動收入": "活動收入", "義賣與周邊": "義賣與周邊", "補助": "補助", "其他收入": "其他收入",
                "網站與工具": "網站與工具", "活動與行動": "活動與行動", "旗幟與設備": "旗幟與設備", "物資與印刷": "物資與印刷",
                "交通與住宿": "交通與住宿", "金流手續費": "金流手續費", "其他支出": "其他支出",
            },
        },
        # 文章列表頁的分類篩選（build-lists.py 寫進 data-* 屬性，assets/js/article-filter.js 讀取）
        "filter": {
            "legend": "依分類篩選", "all": "全部", "button": "{c}（{n}）",
            "status": "目前顯示「{c}」分類，共 {n} 篇。", "status_all": "目前顯示全部文章，共 {n} 篇。",
        },
        # 專題：文章列表最後的卡片，也是分類篩選的一個選項（build-lists.py）；page 是公開頁檔名，三語的項目要一致
        "topics_label": "專題",
        "topics": [
            {"page": "migrant-fact-check.html", "title": "外籍移工事實查核專區",
             "summary": "網路上關於移工的說法很多，同一則謠言常常換個數字再出現。我們把愛聯說各集與立委質詢查核裡關於外籍移工的說法，依主題逐條整理成判定、一句話結論與資料來源。",
             "tags": ["事實查核"]},
        ],
        "tags_label": "標籤：",
        "sr_sep": "，",  # 只給報讀器讀的分隔：資訊列的「·」是裝飾（aria-hidden），標籤之間沒有標點
        "skip_link": "跳到主要內容",
        "article": {
            "label": "文章", "toc": "本文目錄", "sources": "參考資料", "by": "作者：", "updated": "更新於 ",
            "category": "分類：", "tags": "；標籤：", "action": "相關行動：", "related": "相關文章", "nav": "上一篇與下一篇",
            "prev": "上一篇", "next": "下一篇", "all": "回到文章列表", "home": "首頁",
            "table": "表格", "scroll": "（可左右捲動）", "feed": "福爾摩沙自閉大公社｜文章",
            "draft": "這是草稿，尚未公開：不會出現在文章列表、網站地圖與訂閱源，也不會被搜尋引擎收錄。",
            "translation_note": "",
            "comments": "留言", "figure_desc": "圖片完整說明", "figure_desc_n": "（第 {n} 張圖）",
            "comments_note": '留言需以 GitHub 帳號登入，請先閱讀<a href="{privacy}">隱私說明</a>。',
            "comments_fallback": '留言區沒有出現時，也可以到 <a href="{discussions}" target="_blank" rel="noopener">GitHub Discussions{ext}</a> 閱讀與留言。',
            "comments_error": "留言區沒有載入成功，可能是網路問題，或瀏覽器的內容封鎖功能擋下了 giscus。",
            "share_copy": "分享", "share_copy_sr": "：複製本文連結", "share_done": "已複製本文連結",
            "share_fail": "無法自動複製，請改從瀏覽器的網址列複製。",
        },
        # 選舉視覺化區塊（md2article.py）的介面文字；政黨、狀態、縣市在原稿一律寫中文代號，這裡是顯示用的譯名（中文沒寫即原樣）
        "viz": {
            "seats": "{p} {c} 席", "seats_one": "{p} {c} 席", "votes": "{v} 票", "progress": "開票 {p}",
            "gap": "第一、二名相差 <strong>{n}</strong> 票", "sep": "．", "tile": "{county}：{who}", "who": "{p}{n}",
            "parties": {}, "statuses": {}, "counties": {},
        },
        "avatar_frame": {
            "title": "頭像框合成器",
            "fallback_title": "需要啟用 JavaScript 才能使用頭像框合成器",
            "fallback_body": '本頁的頭像框合成器會在你的瀏覽器本機合成圖片，不會上傳檔案。請在支援 JavaScript 的瀏覽器開啟<a href="{href}">本文網頁</a>使用。',
            "privacy_hint": "圖片全程在你的裝置本機合成，不會上傳至任何伺服器。可用滑鼠或手指拖曳預覽圖調整位置，或使用下方滑桿微調。",
            "upload_btn": "選擇大頭貼圖片",
            "no_file": "尚未選擇圖片（目前顯示示意預覽）",
            "file_chosen": "已載入：{name}",
            "file_error": "無法讀取這個檔案，請改選 PNG、JPG、WebP 或 GIF 圖片。",
            "style_legend": "頭像框款式",
            "style_ring": "開口環",
            "style_band": "環加字帶",
            "style_strip": "只有字帶",
            "color_legend": "框色",
            "color_rainbow": "彩虹",
            "color_sky": "天藍",
            "color_cream": "奶油黃",
            "color_charcoal": "炭灰",
            "color_coral": "珊瑚紅",
            "color_ivory": "米白",
            "color_pink": "粉紅",
            "color_mint": "薄荷綠",
            "color_lavender": "薰衣草紫",
            "crop_legend": "圓框外裁切",
            "crop_outer": "裁切外圈（透明四角）",
            "crop_inner": "裁切內圈（開口處透明）",
            "crop_none": "不裁切（保留方形）",
            "bg_legend": "透明處底色",
            "bg_transparent": "透明",
            "bg_paper": "奶白",
            "bg_charcoal": "炭灰",
            "bg_white": "純白",
            "bg_black": "純黑",
            "size_legend": "輸出尺寸",
            "size_1024": "1024 × 1024",
            "size_512": "512 × 512",
            "zoom_label": "縮放比例",
            "pan_x_label": "水平位置",
            "pan_y_label": "垂直位置",
            "reset_btn": "重設縮放與位置",
            "download_btn": "下載合成頭貼（PNG）",
            "download_need_img": "請先選擇一張大頭貼圖片，即可下載合成後的檔案。",
            "canvas_sample": "頭像框合成預覽：{style}，{crop}（示意預覽，尚未選擇圖片）",
            "canvas_ready": "頭像框合成預覽：{style}，{crop}（已套用你選擇的圖片）",
            "status_updated": "已切換為「{v}」。",
            "status_reset": "已重設縮放比例與位置。",
            "status_downloaded": "已開始下載合成後的 PNG 頭貼（{s} 像素）。",
        },
        "member_card": {  # 社員證產生器；卡片配色的名稱沿用 avatar_frame 的 color_*
            "title": "社員證產生器",
            "fallback_title": "需要啟用 JavaScript 才能使用社員證產生器",
            "fallback_body": '本頁的社員證產生器會在你的瀏覽器本機繪製卡片，不會上傳照片與你填寫的內容。請在支援 JavaScript 的瀏覽器開啟<a href="{href}">本文網頁</a>使用。',
            "privacy_hint": "照片與填寫的內容全程留在你的裝置，不會上傳至任何伺服器，本站也不會儲存。",
            "name_label": "社員名字",
            "sample_name": "你的名字",
            "no_label": "編號",
            "date_label": "入社日",
            "fixed_note": "身分固定為「Discord 社員」。編號、入社日可以留白，卡片上會顯示「—」。",
            "photo_btn": "選擇照片",
            "no_file": "尚未選擇照片，卡片上會放社群標誌",
            "file_chosen": "已載入：{name}",
            "file_error": "無法讀取這個檔案，請改選 PNG、JPG、WebP 或 GIF 圖片。",
            "photo_legend": "調整照片",
            "photo_hint": "可以直接拖曳卡片上的照片，或使用下方滑桿。",
            "zoom_label": "縮放比例",
            "pan_x_label": "水平位置",
            "pan_y_label": "垂直位置",
            "reset_btn": "重設縮放與位置",
            "remove_btn": "移除照片",
            "photo_reset": "已重設縮放比例與位置。",
            "theme_legend": "卡片配色",
            "theme_updated": "已切換為「{v}」。",
            "download_btn": "下載社員證（PNG）",
            "download_need_name": "請先填寫社員名字，即可下載。",
            "downloaded": "已開始下載社員證 PNG（{s} 像素）。",
            "canvas": "社員證預覽，{theme}。社員：{name}；身分：Discord 社員；編號：{no}；入社日：{date}；照片：{photo}",
            "empty": "未填寫",
            "photo_own": "你選擇的照片",
            "photo_logo": "社群標誌",
        },
    },
    "en": {
        "html_lang": "en",
        "og_locale": "en_US",
        "prefix": "/en",
        "name": "English",
        "site_name": "Formosa Autistic Commune",
        "lang_nav_label": "Language",
        # 文章沒有這個語系的版本時，語言切換連結會到該語系的文章列表：連結裡補這句只給報讀器讀的說明（以該語系書寫）
        "lang_switch_fallback": " (article list; this article is not available in English)",
        "external_marker": "opens in a new tab",
        "og_image_alt": "Coral-red background with off-white title '福爾摩沙自閉大公社' and 'Formosa Autistic Commune', and a translucent infinity symbol mark on the right",
        "categories": {
            "社群公告": "Announcements",
            "議題觀點": "Perspectives",
            "技術教學": "Tutorials",
            "行動記事": "Action Reports",
        },
        "empty_latest": "No articles yet. Stay tuned.",
        "finance": {
            "empty": "No financial reports have been published yet.", "as_of": "As of {date}", "caption_of": " ({month})",
            "published": "Published ", "details": "Transactions, assets and liabilities", "colon": ": ", "none": "None this month.",
            "month_income": "Income this month", "month_spending": "Spending this month", "cash": "Cash",
            "advance": "Liabilities: advances from the organizing team", "other_assets": "Other assets (at cost)",
            "income": "Income", "expense": "Expenses", "repayments": "Repayments to the organizing team", "repay_item": "Repayment of advances",
            "paid_advance": "Advanced by the organizing team", "subtotal": "Subtotal", "acquired": "Acquired {date}",
            "col_date": "Date", "col_item": "Item", "col_amount": "Amount", "col_kind": "Type",
            "balance_sheet": "Assets and liabilities at month end", "bs_assets": "Asset", "bs_liabilities": "Liability",
            "year_title": "{year} Annual Summary", "year_income": "Income for the year", "year_spending": "Expenses for the year", "year_net": "Balance",
            "year_months": "Income and expenses by month", "col_month": "Month", "year_total": "Year total", "year_caption_of": " ({year})",
            "opening_line": "Opening cash: {cash}. Opening advances from the organizing team: {advance}.",
            "categories": {
                "贊助": "Sponsorship", "活動收入": "Event income", "義賣與周邊": "Merchandise sales", "補助": "Grants", "其他收入": "Other income",
                "網站與工具": "Website and tools", "活動與行動": "Events and actions", "旗幟與設備": "Flags and equipment", "物資與印刷": "Supplies and printing",
                "交通與住宿": "Travel and lodging", "金流手續費": "Payment fees", "其他支出": "Other expenses",
            },
        },
        "filter": {
            "legend": "Filter by category", "all": "All", "button": "{c} ({n})",
            "status": "Articles shown: {n} ({c}).", "status_all": "Articles shown: {n} (all).",
        },
        "topics_label": "Topics",
        "topics": [
            {"page": "migrant-fact-check.html", "title": "Migrant Worker Fact-Check Hub",
             "summary": "The same rumors about migrant workers keep coming back with new numbers. We have gathered the claims from the Ai Lian Shuo episodes and our check of a legislator’s interpellation, sorted by topic, each with a rating, a one-sentence answer and sources.",
             "tags": ["Fact check"]},
        ],
        "tags_label": "Tags: ",
        "sr_sep": ", ",
        "skip_link": "Skip to main content",
        "article": {
            "label": "Article", "toc": "Contents", "sources": "References", "by": "By ", "updated": "Updated ",
            "category": "Category: ", "tags": "; tags: ", "action": "Related action: ", "related": "Related articles", "nav": "Previous and next articles",
            "prev": "Previous", "next": "Next", "all": "Back to all articles", "home": "Home",
            "table": "Table", "scroll": " (scrolls horizontally)", "feed": "Formosa Autistic Commune | Articles",
            "draft": "This is an unpublished draft: it is not listed, not in the sitemap or feed, and not indexed by search engines.",
            "translation_note": 'This is a translation of an article originally written in Traditional Chinese. If the two differ, the <a href="{href}" lang="zh-Hant-TW" hreflang="zh-Hant-TW">中文原文</a> (Chinese original) prevails.',
            "comments": "Comments", "figure_desc": "Full image description", "figure_desc_n": " (image {n})",
            "comments_note": 'Commenting requires a GitHub account. Please read the <a href="{privacy}">privacy notice</a> first.',
            "comments_fallback": ' If the comment section does not appear, you can also read and post comments on '
                                 '<a href="{discussions}" target="_blank" rel="noopener">GitHub Discussions{ext}</a>.',
            "comments_error": "The comment section could not be loaded. This may be a network problem, or a content blocker in your browser may be blocking giscus.",
            "share_copy": "Share", "share_copy_sr": ": copy link to this article", "share_done": "Link to this article copied",
            "share_fail": "Could not copy automatically. Please copy the address from your browser's address bar.",
        },
        "viz": {
            "seats": "{p}: {c} seats", "seats_one": "{p}: {c} seat", "votes": "{v} votes", "progress": "Counted: {p}",
            "gap": "Margin between first and second: <strong>{n}</strong> votes", "sep": " · ", "tile": "{county}: {who}",
            "who": "{n} ({p})",
            "parties": {"國民黨": "KMT", "民進黨": "DPP", "無黨籍": "Independent", "時代力量": "NPP", "台灣基進": "TSP",
                        "台灣綠黨": "Green Party", "小歐盟": "OBA", "台灣前進": "Taiwan Go Go", "未定": "Undecided"},
            "statuses": {"當選": "Elected", "未定": "Undecided", "未當選": "Not elected"},
            "counties": {
                "臺北市": ("Taipei City", "Taipei"), "新北市": ("New Taipei City", "N. Taipei"), "基隆市": ("Keelung City", "Keelung"),
                "桃園市": ("Taoyuan City", "Taoyuan"), "新竹市": ("Hsinchu City", "HC City"), "新竹縣": ("Hsinchu County", "HC Cnty"),
                "苗栗縣": ("Miaoli County", "Miaoli"), "臺中市": ("Taichung City", "Taich."), "彰化縣": ("Changhua County", "Changh."),
                "南投縣": ("Nantou County", "Nantou"), "雲林縣": ("Yunlin County", "Yunlin"), "嘉義市": ("Chiayi City", "CY City"),
                "嘉義縣": ("Chiayi County", "CY Cnty"), "臺南市": ("Tainan City", "Tainan"), "高雄市": ("Kaohsiung City", "Kaohs."),
                "屏東縣": ("Pingtung County", "Pingt."), "宜蘭縣": ("Yilan County", "Yilan"), "花蓮縣": ("Hualien County", "Hualien"),
                "臺東縣": ("Taitung County", "Taitung"), "澎湖縣": ("Penghu County", "Penghu"), "金門縣": ("Kinmen County", "Kinmen"),
                "連江縣": ("Lienchiang County", "Matsu"),
            },
        },
        "avatar_frame": {
            "title": "Avatar Frame Composer",
            "fallback_title": "JavaScript is required to use the avatar frame composer",
            "fallback_body": 'This composer combines your image and the frame locally in your browser without uploading any files. Please open <a href="{href}">this article page</a> in a browser with JavaScript enabled.',
            "privacy_hint": "Your image is processed entirely on your device and never uploaded to any server. Drag the preview or use the sliders below to fine-tune position.",
            "upload_btn": "Choose avatar image",
            "no_file": "No image chosen (showing sample preview)",
            "file_chosen": "Loaded: {name}",
            "file_error": "Could not read this file. Please choose a PNG, JPG, WebP, or GIF image.",
            "style_legend": "Frame style",
            "style_ring": "Open ring",
            "style_band": "Ring with name band",
            "style_strip": "Name band only",
            "color_legend": "Frame color",
            "color_rainbow": "Rainbow",
            "color_sky": "Sky blue",
            "color_cream": "Cream yellow",
            "color_charcoal": "Charcoal",
            "color_coral": "Coral red",
            "color_ivory": "Ivory",
            "color_pink": "Pink",
            "color_mint": "Mint green",
            "color_lavender": "Lavender",
            "crop_legend": "Outer cropping",
            "crop_outer": "Crop outside outer ring (transparent corners)",
            "crop_inner": "Crop to inner circle (opening stays transparent)",
            "crop_none": "No crop (keep square)",
            "bg_legend": "Background for transparent areas",
            "bg_transparent": "Transparent",
            "bg_paper": "Cream",
            "bg_charcoal": "Charcoal",
            "bg_white": "White",
            "bg_black": "Black",
            "size_legend": "Export size",
            "size_1024": "1024 × 1024",
            "size_512": "512 × 512",
            "zoom_label": "Zoom",
            "pan_x_label": "Horizontal position",
            "pan_y_label": "Vertical position",
            "reset_btn": "Reset zoom & position",
            "download_btn": "Download avatar (PNG)",
            "download_need_img": "Choose an avatar image above to enable download.",
            "canvas_sample": "Avatar preview: {style}, {crop} (sample preview, no image selected)",
            "canvas_ready": "Avatar preview: {style}, {crop} (with your selected image)",
            "status_updated": "Selected: {v}.",
            "status_reset": "Reset zoom and position.",
            "status_downloaded": "Downloading composed PNG avatar ({s} px).",
        },
        "member_card": {
            "title": "Member Card Maker",
            "fallback_title": "JavaScript is required to use the member card maker",
            "fallback_body": 'This tool draws the card locally in your browser and never uploads your photo or anything you type. Please open <a href="{href}">this article page</a> in a browser with JavaScript enabled.',
            "privacy_hint": "Your photo and everything you type stay on your device. Nothing is uploaded to any server or stored by this site.",
            "name_label": "Member name",
            "sample_name": "Your name",
            "no_label": "Number",
            "date_label": "Date joined",
            "fixed_note": "Status is always “Discord 社員” (Discord member). Number and date joined may be left blank; the card will show “—”.",
            "photo_btn": "Choose photo",
            "no_file": "No photo chosen; the card shows the community logo",
            "file_chosen": "Loaded: {name}",
            "file_error": "Could not read this file. Please choose a PNG, JPG, WebP, or GIF image.",
            "photo_legend": "Adjust photo",
            "photo_hint": "Drag the photo on the card, or use the sliders below.",
            "zoom_label": "Zoom",
            "pan_x_label": "Horizontal position",
            "pan_y_label": "Vertical position",
            "reset_btn": "Reset zoom & position",
            "remove_btn": "Remove photo",
            "photo_reset": "Reset zoom and position.",
            "theme_legend": "Card color",
            "theme_updated": "Selected: {v}.",
            "download_btn": "Download member card (PNG)",
            "download_need_name": "Enter a member name to enable download.",
            "downloaded": "Downloading member card PNG ({s} px).",
            "canvas": "Member card preview, {theme}. Member: {name}; status: Discord member; number: {no}; joined: {date}; photo: {photo}",
            "empty": "not filled in",
            "photo_own": "your chosen photo",
            "photo_logo": "community logo",
        },
    },
    "ja": {
        "html_lang": "ja",
        "og_locale": "ja_JP",
        "prefix": "/ja",
        "name": "日本語",
        "site_name": "フォルモサ自閉大公社",
        "lang_nav_label": "言語切り替え",
        # 文章沒有這個語系的版本時，語言切換連結會到該語系的文章列表：連結裡補這句只給報讀器讀的說明（以該語系書寫）
        "lang_switch_fallback": "（記事一覧。この記事の日本語版はありません）",
        "external_marker": "新しいタブで開きます",
        "og_image_alt": "コーラルレッドの背景に、オフホワイトのサイト名「福爾摩沙自閉大公社」と英語名 Formosa Autistic Commune、右側に半透明の無限記号マーク",
        "categories": {
            "社群公告": "お知らせ",
            "議題觀點": "視点・論考",
            "技術教學": "技術ガイド",
            "行動記事": "活動レポート",
        },
        "empty_latest": "記事はまだありません。今後の公開をお待ちください。",
        "finance": {
            "empty": "公開済みの会計報告はまだありません。", "as_of": "{date}時点", "caption_of": "（{month}）",
            "published": "公開日：", "details": "収支明細と資産・負債", "colon": "：", "none": "今月の記録はありません。",
            "month_income": "今月の収入", "month_spending": "今月の支出", "cash": "現金資産",
            "advance": "負債：準備チームの立替金", "other_assets": "その他の資産（取得価額）",
            "income": "収入", "expense": "支出", "repayments": "準備チームへの立替金返済", "repay_item": "立替金の返済",
            "paid_advance": "準備チーム立替", "subtotal": "小計", "acquired": "取得日：{date}",
            "col_date": "日付", "col_item": "項目", "col_amount": "金額", "col_kind": "区分",
            "balance_sheet": "月末の資産と負債", "bs_assets": "資産", "bs_liabilities": "負債",
            "year_title": "{year}年 年間決算", "year_income": "年間収入", "year_spending": "年間支出", "year_net": "収支差額",
            "year_months": "月別の収支", "col_month": "月", "year_total": "年間合計", "year_caption_of": "（{year}年）",
            "opening_line": "月初の現金{cash}、月初の準備チーム立替金{advance}。",
            "categories": {
                "贊助": "支援金", "活動收入": "イベント収入", "義賣與周邊": "グッズ販売", "補助": "助成金", "其他收入": "その他の収入",
                "網站與工具": "ウェブサイト・ツール", "活動與行動": "イベント・行動", "旗幟與設備": "旗・備品", "物資與印刷": "物品・印刷",
                "交通與住宿": "交通・宿泊", "金流手續費": "決済手数料", "其他支出": "その他の支出",
            },
        },
        "filter": {
            "legend": "カテゴリで絞り込む", "all": "すべて", "button": "{c}（{n}）",
            "status": "「{c}」の記事を {n} 件表示しています。", "status_all": "すべての記事 {n} 件を表示しています。",
        },
        "topics_label": "特集",
        "topics": [
            {"page": "migrant-fact-check.html", "title": "外国人移住労働者ファクトチェック集",
             "summary": "移住労働者をめぐる同じデマが、数字を変えて何度も現れる。愛聯說の各集と立法委員の質疑の検証から、外国人移住労働者に関する主張をテーマごとに整理し、判定、一文の結論と出典を載せた。",
             "tags": ["ファクトチェック"]},
        ],
        "tags_label": "タグ：",
        "sr_sep": "、",
        "skip_link": "メインコンテンツへ移動",
        "article": {
            "label": "記事", "toc": "目次", "sources": "参考資料", "by": "著者：", "updated": "更新：",
            "category": "カテゴリ：", "tags": "；タグ：", "action": "関連する活動：", "related": "関連記事", "nav": "前後の記事",
            "prev": "前の記事", "next": "次の記事", "all": "記事一覧に戻る", "home": "ホーム",
            "table": "表", "scroll": "（横にスクロールできます）", "feed": "フォルモサ自閉大公社｜記事",
            "draft": "これは未公開の下書きです。記事一覧、サイトマップ、フィードには載らず、検索エンジンにも登録されません。",
            "translation_note": 'この記事は繁体字中国語の原文を翻訳したものです。内容に相違がある場合は<a href="{href}" lang="zh-Hant-TW" hreflang="zh-Hant-TW">中文原文</a>（原文）が優先されます。',
            "comments": "コメント", "figure_desc": "画像の詳しい説明", "figure_desc_n": "（{n}枚目の画像）",
            "comments_note": 'コメントには GitHub アカウントが必要です。先に<a href="{privacy}">プライバシーについて</a>をご確認ください。',
            "comments_fallback": 'コメント欄が表示されない場合は、<a href="{discussions}" target="_blank" rel="noopener">GitHub Discussions{ext}</a> でもコメントの閲覧・投稿ができます。',
            "comments_error": "コメント欄を読み込めませんでした。ネットワークの問題か、ブラウザーのコンテンツブロック機能が giscus を遮断している可能性があります。",
            "share_copy": "共有", "share_copy_sr": "：この記事のリンクをコピー", "share_done": "この記事のリンクをコピーしました",
            "share_fail": "自動でコピーできませんでした。ブラウザーのアドレスバーからコピーしてください。",
        },
        "viz": {
            "seats": "{p} {c}議席", "seats_one": "{p} {c}議席", "votes": "{v}票", "progress": "開票 {p}",
            "gap": "1位と2位の差 <strong>{n}</strong>票", "sep": "・", "tile": "{county}：{who}", "who": "{p}の{n}",
            "parties": {"國民黨": "国民党", "民進黨": "民進党", "無黨籍": "無所属", "時代力量": "時代力量", "台灣基進": "台湾基進",
                        "台灣綠黨": "台湾緑党", "小歐盟": "小欧盟", "台灣前進": "台湾前進", "未定": "未確定"},
            "statuses": {"當選": "当選", "未定": "未確定", "未當選": "落選"},
            "counties": {
                "臺北市": ("台北市", "台北"), "新北市": ("新北市", "新北"), "基隆市": ("基隆市", "基隆"), "桃園市": ("桃園市", "桃園"),
                "新竹市": ("新竹市", "竹市"), "新竹縣": ("新竹県", "竹県"), "苗栗縣": ("苗栗県", "苗栗"), "臺中市": ("台中市", "台中"),
                "彰化縣": ("彰化県", "彰化"), "南投縣": ("南投県", "南投"), "雲林縣": ("雲林県", "雲林"), "嘉義市": ("嘉義市", "嘉市"),
                "嘉義縣": ("嘉義県", "嘉県"), "臺南市": ("台南市", "台南"), "高雄市": ("高雄市", "高雄"), "屏東縣": ("屏東県", "屏東"),
                "宜蘭縣": ("宜蘭県", "宜蘭"), "花蓮縣": ("花蓮県", "花蓮"), "臺東縣": ("台東県", "台東"), "澎湖縣": ("澎湖県", "澎湖"),
                "金門縣": ("金門県", "金門"), "連江縣": ("連江県", "連江"),
            },
        },
        "avatar_frame": {
            "title": "アイコンフレーム合成ツール",
            "fallback_title": "アイコンフレーム合成ツールの利用には JavaScript が必要です",
            "fallback_body": 'この合成ツールはお使いのブラウザ内でのみ画像を処理し、外部へ送信しません。JavaScript が有効なブラウザで<a href="{href}">この記事のページ</a>を開いてご利用ください。',
            "privacy_hint": "画像はお使いの端末内でのみ合成され、サーバーへ送信されることはありません。プレビューをドラッグするか、下のスライダーで位置を微調整できます。",
            "upload_btn": "アイコン画像を選択",
            "no_file": "画像未選択（サンプルプレビューを表示中）",
            "file_chosen": "読み込み済み：{name}",
            "file_error": "このファイルを読み込めませんでした。PNG、JPG、WebP、または GIF 画像を選択してください。",
            "style_legend": "フレームの種類",
            "style_ring": "オープンリング",
            "style_band": "リング＋文字帯",
            "style_strip": "文字帯のみ",
            "color_legend": "フレームの色",
            "color_rainbow": "レインボー",
            "color_sky": "スカイブルー",
            "color_cream": "クリームイエロー",
            "color_charcoal": "チャコール",
            "color_coral": "コーラルレッド",
            "color_ivory": "アイボリー",
            "color_pink": "ピンク",
            "color_mint": "ミントグリーン",
            "color_lavender": "ラベンダー",
            "crop_legend": "枠外の切り抜き",
            "crop_outer": "外枠で切り抜く（四隅透過）",
            "crop_inner": "内枠で切り抜く（開口部も透過）",
            "crop_none": "切り抜かない（正方形を維持）",
            "bg_legend": "透過部分の背景色",
            "bg_transparent": "透過",
            "bg_paper": "生成り",
            "bg_charcoal": "チャコール",
            "bg_white": "白",
            "bg_black": "黒",
            "size_legend": "出力サイズ",
            "size_1024": "1024 × 1024",
            "size_512": "512 × 512",
            "zoom_label": "拡大・縮小",
            "pan_x_label": "水平位置",
            "pan_y_label": "垂直位置",
            "reset_btn": "拡大率と位置をリセット",
            "download_btn": "合成したアイコンをダウンロード（PNG）",
            "download_need_img": "上のボタンからアイコン画像を選択するとダウンロードできます。",
            "canvas_sample": "プレビュー：{style}、{crop}（サンプル表示、画像未選択）",
            "canvas_ready": "プレビュー：{style}、{crop}（選択した画像を適用中）",
            "status_updated": "「{v}」に切り替えました。",
            "status_reset": "拡大率と位置を初期状態に戻しました。",
            "status_downloaded": "合成した PNG アイコン（{s} ピクセル）のダウンロードを開始しました。",
        },
        "member_card": {
            "title": "社員証メーカー",
            "fallback_title": "社員証メーカーの利用には JavaScript が必要です",
            "fallback_body": 'このツールはお使いのブラウザ内でのみカードを描画し、写真や入力内容を外部へ送信しません。JavaScript が有効なブラウザで<a href="{href}">この記事のページ</a>を開いてご利用ください。',
            "privacy_hint": "写真と入力内容はお使いの端末内にとどまり、サーバーへ送信されることも、当サイトに保存されることもありません。",
            "name_label": "社員の名前",
            "sample_name": "あなたの名前",
            "no_label": "番号",
            "date_label": "入社日",
            "fixed_note": "身分は「Discord 社員」（Discord メンバー）で固定です。番号と入社日は空欄でもかまいません。カードには「—」と表示されます。",
            "photo_btn": "写真を選択",
            "no_file": "写真未選択（カードにはコミュニティのロゴが入ります）",
            "file_chosen": "読み込み済み：{name}",
            "file_error": "このファイルを読み込めませんでした。PNG、JPG、WebP、または GIF 画像を選択してください。",
            "photo_legend": "写真の調整",
            "photo_hint": "カード上の写真を直接ドラッグするか、下のスライダーで調整できます。",
            "zoom_label": "拡大・縮小",
            "pan_x_label": "水平位置",
            "pan_y_label": "垂直位置",
            "reset_btn": "拡大率と位置をリセット",
            "remove_btn": "写真を削除",
            "photo_reset": "拡大率と位置を初期状態に戻しました。",
            "theme_legend": "カードの配色",
            "theme_updated": "「{v}」に切り替えました。",
            "download_btn": "社員証をダウンロード（PNG）",
            "download_need_name": "社員の名前を入力するとダウンロードできます。",
            "downloaded": "社員証 PNG（{s} ピクセル）のダウンロードを開始しました。",
            "canvas": "社員証プレビュー、{theme}。社員：{name}、身分：Discord 社員、番号：{no}、入社日：{date}、写真：{photo}",
            "empty": "未入力",
            "photo_own": "選択した写真",
            "photo_logo": "コミュニティのロゴ",
        },
    },
}


def locale_of(rel: str) -> str:
    """依相對路徑（如 'index.html'、'en/about.html'、'articles/foo.html'）判斷語系代碼。"""
    for code in ("en", "ja"):
        if rel.startswith(f"{code}/"):
            return code
    return DEFAULT_LOCALE


def base_page(rel: str) -> str:
    """去掉語系前綴的檔名（'en/about.html' → 'about.html'）。"""
    for code in ("en", "ja"):
        if rel.startswith(f"{code}/"):
            return rel[len(code) + 1:]
    return rel


def article_locales(slug: str) -> tuple[str, ...]:
    """這篇文章有哪些語系版本（依 data/articles.json：原文＋translations；依 LOCALE_ORDER 排序）。"""
    import articles_lib as L  # 延後匯入，避免與 articles_lib 互相匯入
    a = next((x for x in L.load_articles() if x.get("slug") == slug), None)
    if a is None or L.is_external(a):
        return ()
    have = {DEFAULT_LOCALE, *L.translations(a)}
    return tuple(c for c in LOCALE_ORDER if c in have)


def is_localized_public(rel: str) -> bool:
    """是否為三語對應的公開頁面。"""
    if rel.startswith("articles/"):
        return False
    return base_page(rel) in PUBLIC_PAGES


def url_path(rel: str) -> str:
    """檔案相對路徑 → 網址路徑（不帶 .html）：'index.html' → '/'、'en/index.html' → '/en/'、
    'en/about.html' → '/en/about'、'articles/foo.html' → '/articles/foo'。
    GitHub Pages 與 authoring/serve.py 都會把 /about 對應到 about.html。"""
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[:-len("index.html")]
    return "/" + rel.removesuffix(".html")


def page_href(locale: str, page: str) -> str:
    return LOCALES[locale]["prefix"] + url_path(page)


def manifest_href(locale: str) -> str:
    """該語系的 Web App Manifest（可安裝到手機主畫面）；每頁 <head> 的 <link rel="manifest"> 指向它。"""
    return LOCALES[locale]["prefix"] + "/manifest.webmanifest"


def page_url(base: str, locale: str, page: str) -> str:
    return f"{base}{page_href(locale, page)}"


def canonical_url(base: str, rel: str) -> str:
    return f"{base}{url_path(rel)}"


def lang_switch_target(rel: str, target_locale: str) -> str:
    """計算從 rel 切換到 target_locale 時的目標連結。"""
    if rel == "404.html":
        return page_href(target_locale, "index.html")
    bp = base_page(rel)
    if bp.startswith("articles/"):
        # 文章頁：目標語系有這篇（原文或譯文）就連過去，否則到該語系的文章列表
        slug = bp[len("articles/"):-len(".html")]
        if target_locale in article_locales(slug):
            return page_href(target_locale, bp)
        return page_href(target_locale, "articles.html")
    return page_href(target_locale, base_page(rel))


def lang_switch_is_fallback(rel: str, target_locale: str) -> bool:
    """文章頁切到沒有這篇文章的語系時，連結其實是到該語系的文章列表。"""
    bp = base_page(rel)
    return bp.startswith("articles/") and target_locale not in article_locales(bp[len("articles/"):-len(".html")])


def render_lang_switch(rel: str) -> str:
    """產生頂部工具列右側的語言切換 <nav>（無 JS 可用）。"""
    cur = locale_of(rel)
    label = LOCALES[cur]["lang_nav_label"]
    items = []
    for code in LOCALE_ORDER:
        info = LOCALES[code]
        href = lang_switch_target(rel, code)
        # 目前語言的連結不標 lang：與 <html lang> 相同的宣告會被 Freego 判為不合規（HM2310200C）
        lang = "" if code == cur else f' lang="{info["html_lang"]}"'
        attr = ' aria-current="true"' if code == cur else ""
        # 連結文字要說明真正的目的地（WCAG 2.4.4）：這篇沒有該語系版本時，補上「到文章列表」的說明
        note = (f'<span class="visually-hidden">{info["lang_switch_fallback"]}</span>'
                if lang_switch_is_fallback(rel, code) else "")
        items.append(
            f'        <li><a href="{href}"{lang} hreflang="{info["html_lang"]}"{attr}>{info["name"]}{note}</a></li>'
        )
    return (
        f'    <nav class="lang-switch" aria-label="{label}">\n'
        f'      <ul>\n'
        + "\n".join(items)
        + "\n      </ul>\n"
        f'    </nav>'
    )


def fmt_date(iso: str, locale: str = DEFAULT_LOCALE) -> str:
    y, m, d = iso.split("-")
    mi, di = int(m), int(d)
    if locale == "en":
        return f"{MONTHS_EN[mi]} {di}, {y}"
    if locale == "ja":  # 日文排版慣例：數字與漢字之間不加空格
        return f"{y}年{mi}月{di}日"
    return f"{y} 年 {mi} 月 {di} 日"


def fmt_reading_time(minutes: int, locale: str = DEFAULT_LOCALE) -> str:
    if locale == "en":
        return f"~{minutes} min read"
    if locale == "ja":
        return f"約{minutes}分で読めます"
    return f"閱讀約 {minutes} 分鐘"


def fmt_external_suffix(locale: str = DEFAULT_LOCALE) -> str:
    marker = LOCALES[locale]["external_marker"]
    if locale == "en":
        return f"\u00a0({marker})"  # 不換行空格，原因見 fmt_external_html()
    return f"（{marker}）"


# 留言存放的地方（giscus 對應的 GitHub Discussions）：留言區載入不了時的後備連結
DISCUSSIONS_URL = "https://github.com/ivantw829/asdtw-org/discussions"


def share_html(locale: str = DEFAULT_LOCALE) -> str:
    """文章頁頂端的「分享」按鈕（assets/js/share.js 啟用，沒有 JS 時維持 hidden）；md2article.py 與 check.py 共用。
    按下即複製本文連結：畫面只顯示「分享」，visually-hidden 補上動作給報讀器（可及名稱以可見文字開頭，WCAG 2.5.3）。
    複製的是 <link rel="canonical"> 的網址；結果寫進 role="status" 告知報讀器，畫面上以小提示泡顯示。"""
    a = LOCALES[locale]["article"]
    q = lambda k: html.escape(a[k], quote=True)
    return ('        <div class="article-share" data-share hidden>\n'
            f'          <button type="button" class="share-btn" data-share-copy>{html.escape(a["share_copy"])}<span class="visually-hidden">{html.escape(a["share_copy_sr"])}</span></button>\n'
            f'          <p class="share-status" role="status" data-share-status data-done="{q("share_done")}" data-fail="{q("share_fail")}"></p>\n'
            '        </div>')


def comments_note_html(locale: str = DEFAULT_LOCALE) -> str:
    """文章頁留言區標題下的提醒（連到隱私說明）與後備連結；md2article.py 與 check.py 共用。"""
    a = LOCALES[locale]["article"]
    return (a["comments_note"].format(privacy=page_href(locale, "accessibility.html") + "#privacy")
            + a["comments_fallback"].format(discussions=DISCUSSIONS_URL, ext=fmt_external_html(locale)))


def fmt_external_html(locale: str = DEFAULT_LOCALE) -> str:
    """連結文字裡的另開提示：畫面上由 CSS 換成圖示（a[target="_blank"]::after），文字留給輔助科技讀。
    英文的前導空格放在 span 外，螢幕閱讀器才不會把連結文字與提示黏在一起。
    這個空格要用不換行空格（&nbsp;）：普通空格可以斷行，參考資料裡連結後面的引號、逗號會單獨掉到下一行；
    連結後面接空格時，前後兩個普通空格還會併成一個，圖示就和下一個字黏在一起。"""
    suffix = fmt_external_suffix(locale)
    lead = "&nbsp;" if suffix.startswith("\u00a0") else ""
    return f'{lead}<span class="visually-hidden">{suffix.strip()}</span>'


def sr_sep_html(locale: str = DEFAULT_LOCALE) -> str:
    """只給報讀器讀的分隔標點（並排的標籤之間）。沒有它，報讀器會把相鄰的項目連成一個詞念。"""
    return f'<span class="visually-hidden">{LOCALES[locale]["sr_sep"]}</span>'


def fmt_sep_html(locale: str = DEFAULT_LOCALE) -> str:
    """資訊列（日期 · 作者 · 閱讀時間）的分隔：畫面上是裝飾用的「·」，報讀器讀到的是標點。"""
    return '<span aria-hidden="true"> · </span>' + sr_sep_html(locale)


def fmt_member_count(n: int, locale: str = DEFAULT_LOCALE) -> str:
    if locale == "en":
        return f"over {n}"
    if locale == "ja":
        return f"{n}名以上"
    return f"逾 {n} 位"


def fmt_member_date(year: int, month: int, locale: str = DEFAULT_LOCALE) -> str:
    if locale == "en":
        return f"{MONTHS_EN[month]} {year}"
    if locale == "ja":
        return f"{year}年{month}月"
    return f"{year} 年 {month} 月"

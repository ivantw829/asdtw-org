# GitHub Copilot 指引

本專案的共用規範在 repo 根目錄的 [AGENTS.md](../AGENTS.md)。修改任何檔案前先讀完，再依其中的〈任務導引〉讀 [authoring/agents/](../authoring/agents/) 對應的分冊。

沒有讀到上述檔案時，至少遵守以下幾點：

- 推上 `main` 就是上線。沒有被要求就不要 commit、push、開 PR 或 merge。
- 不要手改 `<!--shared:…-->`、`<!--lists:…-->` 等標記之間的內容，也不要手改 `feed.xml`、`sitemap.xml`、`fact-check/`。
- 公開頁有中、英、日三語，要一起改。
- 不加入第三方資源、行內樣式或行內程式，不編造事實。
- 完成後執行 `python3 authoring/check.py`。

規範需要更新時修改 `AGENTS.md` 或分冊，不要在這裡增加規則。

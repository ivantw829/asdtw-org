#!/usr/bin/env python3
"""從「中文區神經多樣自我倡議者名錄登錄表」回應檔與 followers.csv 產生名錄文章 Markdown。

用法：
  1. 建立或更新 followers.csv（自動查詢 Bluesky、YouTube 公開追蹤數，其餘留空待手動填寫）：
     python3 scripts/build_directory.py --init-followers 回應檔.ods --followers followers.csv

  2. 產生名錄文章 Markdown（送給 authoring/md2article.py 轉成網頁）：
     python3 scripts/build_directory.py 回應檔.ods --followers followers.csv -o neurodiverse-advocates-list.md

支援 .ods、.csv、.xlsx，僅使用 Python 標準函式庫。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

CONSENT_PUBLIC = "同意公開展示於網站名單"
ALLY_IDENTITY = "神經多樣性盟友"
WEEKDAYS_ZH = ("一", "二", "三", "四", "五", "六", "日")
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

FOLLOWERS_FIELDS = ["倡議者名稱", "平台", "帳號網址", "追蹤人數", "資料來源", "取得日期"]

# ---------------------------------------------------------------- 讀取試算表


def read_ods(path: Path) -> list[list[str]]:
    ns = {
        "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
        "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    }
    rep_attr = f"{{{ns['table']}}}number-columns-repeated"
    rows: list[list[str]] = []
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("content.xml"))
    sheet = root.find(".//table:table", ns)
    if sheet is None:
        return rows
    for tr in sheet.findall("table:table-row", ns):
        row: list[str] = []
        for tc in tr.findall("table:table-cell", ns):
            rep = int(tc.attrib.get(rep_attr, "1"))
            val = "\n".join("".join(p.itertext()) for p in tc.findall("text:p", ns))
            if rep > 50 and not val:
                continue
            row.extend([val] * rep)
        while row and not row[-1]:
            row.pop()
        if row:
            rows.append(row)
    return rows


def read_csv_rows(path: Path) -> list[list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [row for row in csv.reader(f) if any(cell.strip() for cell in row)]


def _col_index(ref: str) -> int:
    col = "".join(ch for ch in ref if ch.isalpha()).upper()
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n - 1


def read_xlsx(path: Path) -> list[list[str]]:
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall("s:si", ns):
                shared.append("".join(t.text or "" for t in si.findall(".//s:t", ns)))
        sheet_name = next(
            (n for n in sorted(zf.namelist()) if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)),
            None,
        )
        if not sheet_name:
            return []
        root = ET.fromstring(zf.read(sheet_name))
    rows: list[list[str]] = []
    for tr in root.findall(".//s:sheetData/s:row", ns):
        row: list[str] = []
        for c in tr.findall("s:c", ns):
            idx = _col_index(c.attrib.get("r", ""))
            while len(row) <= idx:
                row.append("")
            ctype = c.attrib.get("t")
            if ctype == "s":
                v = c.find("s:v", ns)
                val = shared[int(v.text)] if v is not None and v.text is not None else ""
            elif ctype == "inlineStr":
                val = "".join(t.text or "" for t in c.findall(".//s:t", ns))
            else:
                v = c.find("s:v", ns)
                val = v.text if v is not None and v.text is not None else ""
            row[idx] = val
        while row and not row[-1]:
            row.pop()
        if any(cell.strip() for cell in row):
            rows.append(row)
    return rows


def load_table(path: Path) -> tuple[list[str], list[list[str]]]:
    ext = path.suffix.lower()
    if ext == ".ods":
        rows = read_ods(path)
    elif ext == ".csv":
        rows = read_csv_rows(path)
    elif ext == ".xlsx":
        rows = read_xlsx(path)
    else:
        raise SystemExit(f"不支援的檔案格式：{ext}（僅支援 .ods、.csv、.xlsx）")
    if not rows:
        raise SystemExit("表單檔案是空的")
    headers = [h.strip() for h in rows[0]]
    data = [r + [""] * (len(headers) - len(r)) for r in rows[1:]]
    return headers, data


def find_col(headers: list[str], *candidates: str, contains: str = "") -> int:
    for cand in candidates:
        for i, h in enumerate(headers):
            if h.strip().lower() == cand.lower():
                return i
    if contains:
        for i, h in enumerate(headers):
            if contains in h:
                return i
    raise SystemExit(f"找不到欄位：{candidates or (contains,)}；實際欄位：{headers}")


def parse_timestamp(raw: str) -> dt.datetime:
    s = raw.strip()
    if not s:
        return dt.datetime.max
    # 處理中文上下午（如 2026/12/6 下午 3:31:53）
    m = re.match(r"(\d{4})/(\d{1,2})/(\d{1,2})\s+(上午|下午)\s+(\d{1,2}):(\d{2}):(\d{2})", s)
    if m:
        y, mo, d, ampm, h, mi, sec = m.groups()
        hour = int(h) % 12 + (12 if ampm == "下午" else 0)
        return dt.datetime(int(y), int(mo), int(d), hour, int(mi), int(sec))
    for fmt in (
        "%m/%d/%Y %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%Y/%m/%d %H:%M",
    ):
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            continue
    return dt.datetime.max


# ---------------------------------------------------------------- 連結正規化


def strip_tracking(url: str, drop_params: set[str]) -> str:
    p = urllib.parse.urlsplit(url)
    qs = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    kept = [(k, v) for k, v in qs if k.lower() not in drop_params and not k.lower().startswith("utm_")]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(kept), p.fragment))


def split_entries(raw: str) -> list[str]:
    text = raw.strip()
    if not text:
        return []
    # 如果包含多行且像「名稱\nhttps://...」，保持整體交給呼叫端處理
    if "https://" in text or "http://" in text:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if len(lines) == 2 and not lines[0].startswith(("http://", "https://")) and lines[1].startswith(("http://", "https://")):
            return [text]
        parts: list[str] = []
        for ln in lines:
            for item in re.split(r"[、,]\s*(?=https?://)", ln):
                if item.strip():
                    parts.append(item.strip())
        return parts
    return [x.strip() for x in re.split(r"[、,\n]+", text) if x.strip()]


def normalize_link(platform: str, raw: str, owner: str) -> tuple[str, str, str, bool] | None:
    """回傳 (顯示文字, https 網址, WCAG 補充說明, 是否可計追蹤數)。

    不接受 http:// 網址（回傳 None）。
    """
    s = raw.strip()
    if not s:
        return None
    if s.lower().startswith("http://"):
        return None

    if platform == "個人網站":
        url = s if s.startswith("https://") else f"https://{s.lstrip('/')}"
        return ("個人網站", url, owner, False)

    if platform == "Instagram":
        if s.startswith("https://"):
            clean = strip_tracking(s, {"cnvx", "igsh", "igshid"})
            path = urllib.parse.urlsplit(clean).path.strip("/")
            handle = path.split("/")[0].lstrip("@") if path else ""
            if handle:
                return (f"Instagram（@{handle}）", f"https://www.instagram.com/{handle}/", "", True)
            return ("Instagram", clean, owner, True)
        handle = s.lstrip("@").strip("/")
        return (f"Instagram（@{handle}）", f"https://www.instagram.com/{handle}/", "", True)

    if platform == "Threads":
        if s.startswith("https://"):
            clean = strip_tracking(s, {"igshid", "xmt"})
            path = urllib.parse.urlsplit(clean).path.strip("/")
            handle = path.split("/")[0].lstrip("@") if path else ""
            if handle:
                return (f"Threads（@{handle}）", f"https://www.threads.com/@{handle}", "", True)
            return ("Threads", clean, owner, True)
        handle = s.lstrip("@").strip("/")
        return (f"Threads（@{handle}）", f"https://www.threads.com/@{handle}", "", True)

    if platform == "X":
        if s.startswith("https://"):
            clean = strip_tracking(s, {"s", "t"})
            path = urllib.parse.urlsplit(clean).path.strip("/")
            handle = path.split("/")[0].lstrip("@") if path else ""
            if handle:
                return (f"X（@{handle}）", f"https://x.com/{handle}", "", True)
            return ("X", clean, owner, True)
        handle = s.lstrip("@").strip("/")
        return (f"X（@{handle}）", f"https://x.com/{handle}", "", True)

    if platform == "Bluesky":
        if s.startswith("https://"):
            clean = strip_tracking(s, set())
            m = re.match(r"^/profile/([^/]+)", urllib.parse.urlsplit(clean).path)
            if m:
                handle = m.group(1).lstrip("@")
                return (f"Bluesky（@{handle}）", f"https://bsky.app/profile/{handle}", "", True)
            return ("Bluesky", clean, owner, True)
        handle = s.lstrip("@").strip("/")
        return (f"Bluesky（@{handle}）", f"https://bsky.app/profile/{handle}", "", True)

    if platform == "YouTube":
        if s.startswith("https://"):
            clean = strip_tracking(s, {"si", "feature"})
            path = urllib.parse.urlsplit(clean).path.strip("/")
            if path.startswith("@"):
                handle = path.split("/")[0].lstrip("@")
                return (f"YouTube（@{handle}）", f"https://www.youtube.com/@{handle}", "", True)
            return ("YouTube", clean, owner, True)
        handle = s.lstrip("@").strip("/")
        return (f"YouTube（@{handle}）", f"https://www.youtube.com/@{handle}", "", True)

    if platform == "Facebook":
        if s.startswith("https://"):
            p = urllib.parse.urlsplit(s)
            path = p.path.strip("/")
            if path and not path.startswith(("share/", "profile.php", "people/")):
                handle = path.split("/")[0]
                return (f"Facebook（@{handle}）", f"https://www.facebook.com/{handle}", "", True)
            return ("Facebook", s, owner, True)
        handle = s.lstrip("@").strip("/")
        return (f"Facebook（@{handle}）", f"https://www.facebook.com/{handle}", "", True)

    if platform == "其他":
        m = re.search(r"(https://\S+)", s)
        if not m:
            return None
        url = m.group(1)
        label = (s[: m.start()] + s[m.end() :]).strip(" ：:-\n\t")
        label = re.sub(r"\s+", " ", label)
        if label.lower().startswith("discord "):
            label = "Discord：" + label[8:].strip()
        if not label:
            host = urllib.parse.urlsplit(url).netloc
            label = host or "其他連結"
            return (label, url, owner, False)
        return (label, url, "", False)

    return None


# ---------------------------------------------------------------- 公開追蹤數查詢


def _http_get(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def parse_human_count(text: str) -> int | None:
    m = re.search(r"([\d,.]+)\s*([KMB]|thousand|million)?", text, re.I)
    if not m:
        return None
    val = float(m.group(1).replace(",", ""))
    unit = (m.group(2) or "").lower()
    mult = {"": 1, "k": 1_000, "thousand": 1_000, "m": 1_000_000, "million": 1_000_000, "b": 1_000_000_000}.get(unit, 1)
    return int(round(val * mult))


def fetch_bluesky_followers(url: str) -> int | None:
    m = re.search(r"/profile/([^/?#]+)", url)
    if not m:
        return None
    actor = urllib.parse.quote(m.group(1))
    api_url = f"https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor={actor}"
    try:
        data = json.loads(_http_get(api_url))
        cnt = data.get("followersCount")
        return int(cnt) if cnt is not None else None
    except Exception:
        return None


def fetch_youtube_subscribers(url: str) -> int | None:
    try:
        body = _http_get(url)
    except Exception:
        return None
    # 從 ytInitialData 讀取頻道頁首本身的訂閱數，避免誤抓頁面其他頻道
    m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", body, re.S)
    if m:
        try:
            data = json.loads(m.group(1))
            header = data.get("header", {})
            # 新版 pageHeaderRenderer
            rows = (
                header.get("pageHeaderRenderer", {})
                .get("content", {})
                .get("pageHeaderViewModel", {})
                .get("metadata", {})
                .get("contentMetadataViewModel", {})
                .get("metadataRows", [])
            )
            for row in rows:
                for part in row.get("metadataParts", []):
                    txt = part.get("text", {}).get("content", "")
                    if "subscriber" in txt.lower():
                        cnt = parse_human_count(txt)
                        if cnt is not None:
                            return cnt
            # 舊版 c4TabbedHeaderRenderer
            sub = header.get("c4TabbedHeaderRenderer", {}).get("subscriberCountText", {})
            txt = sub.get("simpleText") or sub.get("accessibility", {}).get("accessibilityData", {}).get("label", "")
            if txt:
                cnt = parse_human_count(txt)
                if cnt is not None:
                    return cnt
        except Exception:
            pass
    m2 = re.search(r'"subscriberCountText":\{"simpleText":"([^"]*subscriber[^"]*)"', body, re.I)
    if not m2:
        m2 = re.search(r'"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"([^"]*subscriber[^"]*)"', body, re.I)
    if m2:
        return parse_human_count(m2.group(1))
    return None


def fetch_public_followers(platform: str, url: str) -> int | None:
    if platform == "Bluesky":
        return fetch_bluesky_followers(url)
    if platform == "YouTube":
        return fetch_youtube_subscribers(url)
    return None


# ---------------------------------------------------------------- 資料解析


def parse_responses(path: Path, exclude_urls: set[str] | None = None) -> tuple[list[dict], dict]:
    headers, rows = load_table(path)
    idx_ts = find_col(headers, "時間戳記")
    idx_email = find_col(headers, "電子郵件地址", "電子郵件", contains="電子郵件")
    idx_name = find_col(headers, "倡議者姓名或常用稱呼", contains="姓名")
    idx_bio = find_col(headers, "您個人的自我簡介", contains="自我簡介")
    idx_id = find_col(headers, "您的主要神經多樣性身份或特質", contains="身份或特質")
    idx_consent = find_col(
        headers,
        "您希望授權福爾摩沙自閉大公社將此表單填寫內容公開展示於官方網站嗎",
        contains="公開展示",
    )

    platform_cols = [
        ("個人網站", find_col(headers, "個人網站")),
        ("Facebook", find_col(headers, "Facebook")),
        ("Instagram", find_col(headers, "Instagram")),
        ("Threads", find_col(headers, "Threads")),
        ("X", find_col(headers, "X（前 Twitter）", "X", contains="Twitter")),
        ("Bluesky", find_col(headers, "Bluesky")),
        ("YouTube", find_col(headers, "Youtube", "YouTube")),
        ("其他", find_col(headers, "其他社群平台")),
    ]

    # 同電子郵件去重：保留最新的一筆
    latest_by_email: dict[str, tuple[dt.datetime, int, list[str]]] = {}
    dup_count = 0
    for row_i, row in enumerate(rows):
        email = row[idx_email].strip().lower()
        key = email if email else f"__row_{row_i}"
        ts = parse_timestamp(row[idx_ts])
        if key in latest_by_email:
            dup_count += 1
            prev_ts, prev_i, _ = latest_by_email[key]
            if (ts, row_i) >= (prev_ts, prev_i):
                latest_by_email[key] = (ts, row_i, row)
        else:
            latest_by_email[key] = (ts, row_i, row)

    excluded_non_public = 0
    entries: list[dict] = []
    skipped_links: list[tuple[str, str, str]] = []
    exclude_set = exclude_urls or set()

    for ts, row_i, row in sorted(latest_by_email.values(), key=lambda x: (x[0], x[1])):
        if row[idx_consent].strip() != CONSENT_PUBLIC:
            excluded_non_public += 1
            continue
        name = row[idx_name].strip()
        # 自我簡介照原文，只去掉前後空白與多餘空行
        bio_lines = [ln.strip() for ln in row[idx_bio].strip().splitlines() if ln.strip()]
        identities = [x.strip() for x in re.split(r"[,、]", row[idx_id]) if x.strip()]
        is_ally_only = identities == [ALLY_IDENTITY]

        links: list[dict] = []
        for plat, col_i in platform_cols:
            cell = row[col_i].strip()
            if not cell:
                continue
            for item in split_entries(cell):
                norm = normalize_link(plat, item, name)
                if norm is None:
                    skipped_links.append((name, plat, item))
                    continue
                label, url, hint, countable = norm
                if url in exclude_set:
                    continue
                links.append(
                    {
                        "platform": plat,
                        "label": label,
                        "url": url,
                        "hint": hint,
                        "countable": countable,
                    }
                )

        entries.append(
            {
                "name": name,
                "bio_lines": bio_lines,
                "identities": identities,
                "is_ally_only": is_ally_only,
                "links": links,
                "ts": ts,
                "row_i": row_i,
            }
        )

    stats = {
        "total_rows": len(rows),
        "duplicates": dup_count,
        "excluded_non_public": excluded_non_public,
        "included_total": len(entries),
        "included_advocates": sum(1 for e in entries if not e["is_ally_only"]),
        "included_allies": sum(1 for e in entries if e["is_ally_only"]),
        "skipped_links": skipped_links,
    }
    return entries, stats


# ---------------------------------------------------------------- followers.csv


def load_followers(path: Path) -> dict[tuple[str, str, str], dict]:
    existing: dict[tuple[str, str, str], dict] = {}
    if not path.exists():
        return existing
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["倡議者名稱"].strip(), row["平台"].strip(), row["帳號網址"].strip())
            existing[key] = {k: (v or "").strip() for k, v in row.items()}
    return existing


def init_followers_csv(entries: list[dict], out_path: Path, today: str, fetch_api: bool = True) -> list[dict]:
    existing = load_followers(out_path)
    out_rows: list[dict] = []
    for e in entries:
        for lk in e["links"]:
            if not lk["countable"]:
                continue
            key = (e["name"], lk["platform"], lk["url"])
            prev = existing.get(key)
            if prev and prev.get("追蹤人數"):
                out_rows.append(prev)
                continue
            count_str = ""
            source = "手動"
            fetched_date = ""
            if fetch_api:
                cnt = fetch_public_followers(lk["platform"], lk["url"])
                if cnt is not None:
                    count_str = str(cnt)
                    source = "api"
                    fetched_date = today
            out_rows.append(
                {
                    "倡議者名稱": e["name"],
                    "平台": lk["platform"],
                    "帳號網址": lk["url"],
                    "追蹤人數": count_str,
                    "資料來源": source,
                    "取得日期": fetched_date,
                }
            )
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FOLLOWERS_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(out_rows)
    return out_rows


def follower_totals(entries: list[dict], followers_path: Path) -> dict[str, int]:
    rows = load_followers(followers_path)
    totals: dict[str, int] = {e["name"]: 0 for e in entries}
    for (name, _plat, _url), row in rows.items():
        if name not in totals:
            continue
        raw = row.get("追蹤人數", "").replace(",", "").strip()
        if raw.isdigit():
            totals[name] += int(raw)
    return totals


# ---------------------------------------------------------------- 產生 Markdown


def fmt_zh_date(iso_date: str, with_weekday: bool = False) -> str:
    d = dt.date.fromisoformat(iso_date)
    base = f"{d.year} 年 {d.month} 月 {d.day} 日"
    if with_weekday:
        return f"{base}（{WEEKDAYS_ZH[d.weekday()]}）"
    return base


def format_person(entry: dict) -> str:
    lines: list[str] = [f"### {entry['name']}", ""]
    for p in entry["bio_lines"]:
        lines.append(p)
        lines.append("")
    if entry["identities"]:
        lines.append(f"身份與特質：{'、'.join(entry['identities'])}")
        lines.append("")
    for lk in entry["links"]:
        if lk["hint"]:
            lines.append(f'- [{lk["label"]}]({lk["url"]} "{lk["hint"]}")')
        else:
            lines.append(f'- [{lk["label"]}]({lk["url"]})')
    return "\n".join(lines).rstrip()


def render_markdown(
    entries: list[dict],
    totals: dict[str, int],
    *,
    slug: str,
    date_str: str,
    stats_date: str,
    updated_str: str = "",
) -> str:
    advocates = [e for e in entries if not e["is_ally_only"]]
    allies = [e for e in entries if e["is_ally_only"]]

    sort_key = lambda e: (-totals.get(e["name"], 0), e["ts"], e["row_i"])
    advocates.sort(key=sort_key)
    allies.sort(key=sort_key)

    summary = (
        f"收錄同意公開的中文區神經多樣自我倡議者共 {len(entries)} 位，"
        "整理各倡議者的自我簡介、神經多樣性身份或特質與公開社群平台連結，讓大眾認識並促進倡議者彼此交流。"
    )
    lead = "收錄同意公開的中文區神經多樣自我倡議者簡介與社群連結，資料由當事人自行填寫。"

    fm_lines = [
        "---",
        "title: 中文區神經多樣自我倡議者名錄",
        f"slug: {slug}",
        f"date: {date_str}",
        "category: 社群公告",
        "tags: 名錄, 神經多樣性",
        f"summary: {summary}",
        f"lead: {lead}",
    ]
    if updated_str:
        fm_lines.append(f"updated: {updated_str}")
    fm_lines.append("---")

    intro = (
        f"本名錄收錄同意公開的中文區神經多樣自我倡議者，資料皆由本人填寫。"
        f"名單依各社群平台追蹤人數總和排序，統計至 {fmt_zh_date(stats_date)}。"
        "想登錄這份名錄，請看[〈中文區神經多樣自我倡議者名錄開放登錄〉](/articles/neurodiverse-advocates-directory.html)；"
        "若想修改或移除自己的資料，請寫信至 [info@asdtw.org](mailto:info@asdtw.org)。"
    )

    parts = ["\n".join(fm_lines), "", intro, "", "## 自我倡議者"]
    for e in advocates:
        parts.extend(["", format_person(e)])

    if allies:
        parts.extend(["", "## 神經多樣性盟友"])
        for e in allies:
            parts.extend(["", format_person(e)])

    update_display = fmt_zh_date(updated_str or date_str, with_weekday=True)
    parts.extend(["", f"最後更新：{update_display}", ""])
    return "\n".join(parts)


# ---------------------------------------------------------------- CLI


def main() -> None:
    ap = argparse.ArgumentParser(description="產生中文區神經多樣自我倡議者名錄 Markdown 與 followers.csv")
    ap.add_argument("form_file", type=Path, help="Google 表單匯出檔（.ods、.csv 或 .xlsx，勿放入 repo）")
    ap.add_argument("--followers", type=Path, default=Path("followers.csv"), help="追蹤數 CSV 路徑（預設：followers.csv）")
    ap.add_argument("--init-followers", action="store_true", help="產生或更新 followers.csv 後結束")
    ap.add_argument("--no-fetch", action="store_true", help="搭配 --init-followers，不連網查詢公開 API")
    ap.add_argument("-o", "--output", type=Path, help="輸出的 Markdown 檔案路徑（省略則印到標準輸出）")
    ap.add_argument("--slug", default="neurodiverse-advocates-list", help="文章 slug")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="發布日期 YYYY-MM-DD")
    ap.add_argument("--stats-date", default="", help="追蹤數統計日期 YYYY-MM-DD（預設同 --date）")
    ap.add_argument("--updated", default="", help="更新日期 YYYY-MM-DD（選填）")
    ap.add_argument("--exclude-url", action="append", default=[], help="排除不刊登的特定網址（可重複指定）")
    args = ap.parse_args()

    entries, stats = parse_responses(args.form_file.expanduser(), set(args.exclude_url))
    today = args.stats_date or args.date

    if args.init_followers:
        rows = init_followers_csv(entries, args.followers, today, fetch_api=not args.no_fetch)
        blank = [r for r in rows if not r["追蹤人數"]]
        print(
            f"已寫入 {args.followers}：共 {len(rows)} 筆帳號（已自動取得 {len(rows) - len(blank)} 筆，待手動填寫 {len(blank)} 筆）",
            file=sys.stderr,
        )
        print(
            f"收錄：{stats['included_total']} 人（自我倡議者 {stats['included_advocates']} 人、盟友 {stats['included_allies']} 人）；"
            f"排除：未同意公開 {stats['excluded_non_public']} 人、重複 {stats['duplicates']} 筆",
            file=sys.stderr,
        )
        return

    if not args.followers.exists():
        raise SystemExit(f"找不到 {args.followers}，請先執行 --init-followers 建立並填寫追蹤數")

    totals = follower_totals(entries, args.followers)
    md = render_markdown(
        entries,
        totals,
        slug=args.slug,
        date_str=args.date,
        stats_date=today,
        updated_str=args.updated,
    )
    if args.output:
        args.output.write_text(md, encoding="utf-8")
        print(f"已產生 {args.output}", file=sys.stderr)
    else:
        print(md)


if __name__ == "__main__":
    main()

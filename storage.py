"""本地端 JSON 存檔、讀取與檢索模組。"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

# 預設資料檔路徑（與程式同一層目錄）
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "ideas.json"

CATEGORIES = ["靈感", "參考", "待辦", "筆記"]

# 內建示範資料，方便初次啟動或課堂演示時直接測試檢索與彙整
SAMPLE_IDEAS: list[dict[str, Any]] = [
    {
        "id": "demo-001",
        "text": "期末專題簡報可以先用一個真實的痛點開場，例如「手機裡存了一堆靈感截圖卻永遠找不到」，再直接現場 Demo 這個小幫手如何自動分類和搜尋。",
        "category": "靈感",
        "tags": ["期末專題", "簡報", "演示"],
        "summary": "期末簡報建議以日常痛點開場，並透過現場 Demo 呈現自動分類與檢索價值。",
        "created_at": "2026-12-15 14:20:00",
        "source": "demo",
    },
    {
        "id": "demo-002",
        "text": "Google 官方的 google-genai Python SDK 支援 Structured Outputs，只要把 Pydantic BaseModel 放進 response_schema，就能穩定回傳 JSON 格式的分類與標籤。",
        "category": "參考",
        "tags": ["Gemini", "Python", "技術文件"],
        "summary": "google-genai SDK 搭配 Pydantic response_schema 可穩定輸出結構化 JSON。",
        "created_at": "2026-12-16 10:05:00",
        "source": "demo",
    },
    {
        "id": "demo-003",
        "text": "這週五之前要完成 Streamlit 側邊欄的 API Key 輸入框，還要確認沒有填寫 Key 的時候也能切回關鍵字規則模式，避免課堂展示時發生錯誤。",
        "category": "待辦",
        "tags": ["Streamlit", "期末專題", "測試"],
        "summary": "週五前完成 API Key 側邊欄設定並驗證無 Key 規則備援模式。",
        "created_at": "2026-12-17 19:30:00",
        "source": "demo",
    },
    {
        "id": "demo-004",
        "text": "整理網頁介面的排版原則：每頁只放一個主要任務、留白要充足、分類標籤用柔和色塊區分，讓老師和同學一眼就看懂操作流程。",
        "category": "筆記",
        "tags": ["UI設計", "介面排版"],
        "summary": "介面設計應聚焦單一任務、保留留白，並以柔和色塊區分分類標籤。",
        "created_at": "2026-12-18 11:15:00",
        "source": "demo",
    },
    {
        "id": "demo-005",
        "text": "以後如果有多餘時間，可以幫這個小幫手加上語音輸入功能，或是在簡報前自動把同一標籤的素材匯出成 Markdown 大綱。",
        "category": "靈感",
        "tags": ["功能擴充", "Markdown", "期末專題"],
        "summary": "未來可擴充語音輸入與依標籤匯出 Markdown 簡報大綱功能。",
        "created_at": "2026-12-19 09:40:00",
        "source": "demo",
    },
]


def load_ideas(file_path: Path = DATA_FILE) -> list[dict[str, Any]]:
    """讀取本地 JSON 紀錄，若檔案不存在或格式損毀則安全回傳空串列。"""
    if not file_path.exists():
        return []
    try:
        raw = file_path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        if not isinstance(data, list):
            return []
        items = [item for item in data if isinstance(item, dict)]
        items.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return items
    except (OSError, json.JSONDecodeError):
        return []


def save_ideas(ideas: list[dict[str, Any]], file_path: Path = DATA_FILE) -> None:
    """將紀錄以易讀的 UTF-8 JSON 格式寫回本地檔案。"""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(ideas, ensure_ascii=False, indent=2)
    file_path.write_text(content, encoding="utf-8")


def add_idea(
    text: str,
    category: str,
    tags: list[str],
    summary: str,
    source: str = "rule",
    file_path: Path = DATA_FILE,
) -> dict[str, Any]:
    """新增一筆紀錄並儲存至本地端 JSON，回傳新建的紀錄字典。"""
    ideas = load_ideas(file_path)
    normalized_category = category if category in CATEGORIES else "筆記"
    cleaned_tags = [str(t).strip().lstrip("#") for t in tags if str(t).strip()][:3]
    if not cleaned_tags:
        cleaned_tags = ["未分類"]

    record: dict[str, Any] = {
        "id": uuid.uuid4().hex[:8],
        "text": text.strip(),
        "category": normalized_category,
        "tags": cleaned_tags,
        "summary": summary.strip() or text.strip()[:40],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": source,
    }
    # 新資料放在最前面，方便畫面直接顯示最新紀錄
    ideas.insert(0, record)
    save_ideas(ideas, file_path)
    return record


def delete_idea(idea_id: str, file_path: Path = DATA_FILE) -> bool:
    """依 ID 刪除單筆紀錄，成功刪除回傳 True。"""
    ideas = load_ideas(file_path)
    remaining = [item for item in ideas if item.get("id") != idea_id]
    if len(remaining) == len(ideas):
        return False
    save_ideas(remaining, file_path)
    return True


def restore_sample_ideas(file_path: Path = DATA_FILE) -> int:
    """將尚未存在的示範資料補入 JSON，回傳實際新增的筆數。"""
    ideas = load_ideas(file_path)
    existing_ids = {item.get("id") for item in ideas}
    added = 0
    for sample in reversed(SAMPLE_IDEAS):
        if sample["id"] not in existing_ids:
            ideas.insert(0, dict(sample))
            added += 1
    if added > 0:
        save_ideas(ideas, file_path)
    return added


def _extract_query_terms(query: str) -> tuple[list[str], list[str]]:
    """將中英文查詢拆解為完整關鍵字與中文雙字詞（bigrams），提升本地檢索命中率。"""
    cleaned = query.strip().lower()
    if not cleaned:
        return [], []

    # 常見無意義停用詞（簡化版）
    stopwords = {
        "的", "了", "是", "在", "有", "和", "跟", "與", "或", "嗎", "呢", "啊",
        "請", "幫我", "整理", "查詢", "搜尋", "一下", "關於", "哪些", "什麼",
        "如何", "怎麼", "這", "那", "我", "想", "要", "可以", "有沒有", "過去",
        "紀錄", "記錄", "素材", "內容", "重點", "建議", "相關", "主題",
    }

    # 英文與數字詞彙
    ascii_terms = re.findall(r"[a-z0-9_+#.-]+", cleaned)
    # 連續中文字片段
    zh_chunks = re.findall(r"[\u4e00-\u9fff]+", cleaned)

    strong_terms: list[str] = list(dict.fromkeys(ascii_terms))
    bigrams: list[str] = []

    for chunk in zh_chunks:
        stripped = chunk
        for sw in sorted(stopwords, key=len, reverse=True):
            stripped = stripped.replace(sw, " ")
        for piece in stripped.split():
            if len(piece) >= 2:
                strong_terms.append(piece)
                for i in range(len(piece) - 1):
                    bigrams.append(piece[i : i + 2])
            elif len(piece) == 1 and piece not in stopwords:
                strong_terms.append(piece)

    return list(dict.fromkeys(strong_terms)), list(dict.fromkeys(bigrams))


def search_ideas(
    query: str,
    ideas: list[dict[str, Any]] | None = None,
    limit: int = 8,
    file_path: Path = DATA_FILE,
) -> list[dict[str, Any]]:
    """依查詢文字計算相關度分數並回傳最相關的紀錄清單。"""
    records = ideas if ideas is not None else load_ideas(file_path)
    if not records:
        return []

    raw_query = query.strip().lower()
    if not raw_query:
        return records[:limit]

    strong_terms, bigrams = _extract_query_terms(raw_query)

    # 若查詢包含明確分類名稱，給予額外加權
    mentioned_categories = [cat for cat in CATEGORIES if cat in raw_query]

    scored: list[tuple[int, dict[str, Any]]] = []
    for item in records:
        text = str(item.get("text", "")).lower()
        summary = str(item.get("summary", "")).lower()
        category = str(item.get("category", "")).lower()
        tags = [str(t).lower() for t in item.get("tags", [])]
        tags_text = " ".join(tags)

        score = 0

        if raw_query in text or raw_query in summary:
            score += 10
        if raw_query in tags_text:
            score += 12

        if item.get("category") in mentioned_categories:
            score += 6

        for term in strong_terms:
            if not term:
                continue
            if any(term in tag for tag in tags):
                score += 5
            if term in category:
                score += 4
            if term in summary:
                score += 4
            if term in text:
                score += 3

        for bg in bigrams:
            if bg in tags_text:
                score += 3
            if bg in summary:
                score += 2
            if bg in text:
                score += 1

        if score > 0:
            scored.append((score, item))

    scored.sort(key=lambda pair: (pair[0], pair[1].get("created_at", "")), reverse=True)
    return [item for _, item in scored[:limit]]


def get_category_counts(ideas: list[dict[str, Any]]) -> dict[str, int]:
    """統計各分類筆數。"""
    counts = {cat: 0 for cat in CATEGORIES}
    for item in ideas:
        cat = item.get("category", "筆記")
        if cat in counts:
            counts[cat] += 1
        else:
            counts[cat] = 1
    return counts


def get_all_tags(ideas: list[dict[str, Any]], top_n: int = 12) -> list[tuple[str, int]]:
    """統計常用標籤並依出現次數排序。"""
    freq: dict[str, int] = {}
    for item in ideas:
        for tag in item.get("tags", []):
            clean = str(tag).strip()
            if clean:
                freq[clean] = freq.get(clean, 0) + 1
    return sorted(freq.items(), key=lambda x: (-x[1], x[0]))[:top_n]

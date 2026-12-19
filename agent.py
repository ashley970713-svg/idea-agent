"""隨手靈感與素材整理 AI Agent 核心模組（Gemini API + 關鍵字規則備援）。"""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from storage import CATEGORIES, search_ideas

# 預設使用的 Gemini 模型（可在側邊欄或 .env 調整）
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
MODEL_OPTIONS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
]


class ClassificationResult(BaseModel):
    """Gemini 結構化輸出：分類、標籤與重點摘要。"""

    category: Literal["靈感", "參考", "待辦", "筆記"] = Field(
        description="最適合的單一分類，只能是：靈感、參考、待辦、筆記。"
    )
    tags: list[str] = Field(
        description="1 到 3 個簡短的繁體中文或常見技術名詞標籤，不含 # 符號。",
        min_length=1,
        max_length=3,
    )
    summary: str = Field(
        description="以一句話濃縮原文重點（繁體中文，建議 15～45 字）。"
    )


class SynthesisResult(BaseModel):
    """Gemini 結構化輸出：主題彙整與下一步建議。"""

    overview: str = Field(
        description="針對使用者提問與檢索到的紀錄，用 2～3 句繁體中文整理核心重點。"
    )
    key_points: list[str] = Field(
        description="條列 1～4 個最重要的重點發現，每點一句話。",
        min_length=1,
        max_length=4,
    )
    next_steps: list[str] = Field(
        description="給出 1～2 個具體、簡短、立即可執行的下一步建議。",
        min_length=1,
        max_length=2,
    )


# ---------------------------------------------------------------------------
# 規則式備援邏輯（未填寫 Gemini API Key 或 API 異常時使用）
# ---------------------------------------------------------------------------

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "待辦": [
        "要記得", "記得", "待辦", "截止", "之前", "完成", "繳交", "確認", "寄信",
        "聯繫", "聯絡", "安排", "準備", "買", "預約", "todo", "fix", "明天", "週五",
        "下週", "報告要", "需要", "必須", "測試",
    ],
    "參考": [
        "http://", "https://", "www.", "連結", "文章", "教學", "文件", "論文",
        "書籍", "影片", "參考", "工具", "套件", "sdk", "api", "github", "官網",
        "支援", "資料來源", "範本",
    ],
    "靈感": [
        "靈感", "點子", "想法", "不如", "或許", "可以試", "如果", "構想", "企劃",
        "主題", "創意", "未來可以", "簡報可以", "開場", "概念", "腦洞", "發想",
        "擴充", "方向",
    ],
    "筆記": [
        "重點", "筆記", "整理", "總結", "心得", "學到", "觀察", "原則", "方法",
        "流程", "會議", "課堂", "紀錄", "發現", "步驟", "架構",
    ],
}

TOPIC_TAG_KEYWORDS: dict[str, list[str]] = {
    "期末專題": ["期末", "專題", "作業", "專題報告"],
    "簡報": ["簡報", "投影片", "ppt", "slides", "demo", "演示", "開場"],
    "Python": ["python", "pip", "venv", "函式", "程式"],
    "Gemini": ["gemini", "ai", "llm", "prompt", "api key", "模型"],
    "Streamlit": ["streamlit", "側邊欄", "網頁介面", "網頁"],
    "UI設計": ["ui", "ux", "介面", "排版", "配色", "設計", "留白"],
    "技術文件": ["sdk", "文件", "教學", "json", "github", "pydantic", "參考"],
    "測試": ["測試", "除錯", "bug", "錯誤", "驗證", "檢查"],
    "會議": ["會議", "討論", "老師", "組員", "回饋"],
    "功能擴充": ["未來", "擴充", "語音", "匯出", "markdown"],
    "閱讀": ["書", "文章", "論文", "影片", "podcast"],
    "行程": ["明天", "週五", "下週", "截止", "預約", "日期"],
}


def _make_rule_summary(text: str, max_len: int = 44) -> str:
    """使用標點斷句與長度裁切產生簡短重點摘要。"""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_len:
        return cleaned

    # 依常見中文句末符號切出最具資訊量的第一句
    parts = re.split(r"[。！？!?；;\n]+", cleaned)
    first = parts[0].strip() if parts else cleaned
    if 10 <= len(first) <= max_len:
        return first + "。"

    # 若第一句太長，再嘗試用逗號取前段
    clauses = [c.strip() for c in re.split(r"[，,]+", first) if c.strip()]
    summary = ""
    for clause in clauses:
        candidate = f"{summary}，{clause}" if summary else clause
        if len(candidate) <= max_len - 1:
            summary = candidate
        else:
            break

    if summary and len(summary) >= 10:
        return summary + "。"

    return cleaned[: max_len - 1].rstrip("，、 ") + "…"


def classify_with_rules(text: str) -> dict[str, Any]:
    """以關鍵字規則進行自動分類、貼標籤與重點摘要。"""
    lowered = text.lower()

    # 1. 判斷分類（依關鍵字命中分數，預設為「筆記」）
    scores = {cat: 0 for cat in CATEGORIES}
    for cat, words in CATEGORY_KEYWORDS.items():
        for word in words:
            if word in lowered:
                scores[cat] += 2 if len(word) >= 2 else 1

    # 若包含網址，強烈傾向「參考」
    if "http://" in lowered or "https://" in lowered:
        scores["參考"] += 4

    best_category = "筆記"
    best_score = 0
    for cat in ["待辦", "參考", "靈感", "筆記"]:
        if scores[cat] > best_score:
            best_score = scores[cat]
            best_category = cat

    # 2. 產生 1～3 個簡短標籤
    tags: list[str] = []
    for tag, words in TOPIC_TAG_KEYWORDS.items():
        if any(word in lowered for word in words):
            tags.append(tag)
        if len(tags) >= 3:
            break

    # 若未命中預設主題詞，嘗試抓取英文關鍵字或分類名作為標籤
    if not tags:
        english_words = re.findall(r"[A-Za-z][A-Za-z0-9+#-]{1,12}", text)
        for ew in english_words:
            if ew not in tags and len(tags) < 2:
                tags.append(ew)
    if not tags:
        tags.append(best_category)

    return {
        "category": best_category,
        "tags": tags[:3],
        "summary": _make_rule_summary(text),
        "source": "rule",
        "warning": None,
    }


def synthesize_with_rules(query: str, matches: list[dict[str, Any]]) -> dict[str, Any]:
    """在無 API Key 時，依據檢索結果整理重點與 1～2 個下一步建議。"""
    if not matches:
        return {
            "overview": f"目前紀錄中找不到與「{query}」直接相關的內容，建議試試看更簡短的關鍵字（例如：期末專題、Gemini、Streamlit）。",
            "key_points": ["尚未找到符合條件的既有素材。"],
            "next_steps": [
                "先到「隨手記一筆」分頁新增一則與此主題相關的想法或參考資料。",
                "或改用標籤名稱、分類（靈感／參考／待辦／筆記）重新搜尋。",
            ],
            "matches": [],
            "source": "rule",
            "warning": None,
        }

    # 統計命中紀錄的分類分布
    cat_counts: dict[str, int] = {}
    all_tags: list[str] = []
    for item in matches:
        cat = item.get("category", "筆記")
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
        for tag in item.get("tags", []):
            if tag not in all_tags:
                all_tags.append(tag)

    cat_summary = "、".join(f"{cat} {cnt} 筆" for cat, cnt in cat_counts.items())
    overview = (
        f"共找到 {len(matches)} 筆與「{query}」相關的紀錄（分布：{cat_summary}）。"
        f"主要圍繞在 {'、'.join(all_tags[:4])} 等主題。"
    )

    key_points = [
        f"【{item.get('category', '筆記')}】{item.get('summary', item.get('text', '')[:40])}"
        for item in matches[:4]
    ]

    next_steps: list[str] = []
    if cat_counts.get("待辦", 0) > 0:
        first_todo = next((m for m in matches if m.get("category") == "待辦"), None)
        if first_todo:
            next_steps.append(f"優先處理待辦：{first_todo.get('summary', '')}")
    if cat_counts.get("靈感", 0) > 0:
        next_steps.append("挑選 1 個最喜歡的靈感，拆解成 2～3 個今天就能開始的小步驟或簡報段落。")
    if len(next_steps) < 2 and cat_counts.get("參考", 0) > 0:
        next_steps.append("開啟相關的「參考」資料核對細節，並把關鍵結論補記成「筆記」。")
    if not next_steps:
        next_steps.append("檢查這幾則筆記之間的關聯，整合成一份簡短大綱方便後續報告使用。")

    return {
        "overview": overview,
        "key_points": key_points,
        "next_steps": next_steps[:2],
        "matches": matches,
        "source": "rule",
        "warning": None,
    }


# ---------------------------------------------------------------------------
# Gemini API 邏輯（使用官方 google-genai SDK 與 Pydantic Structured Outputs）
# ---------------------------------------------------------------------------

def _get_gemini_client(api_key: str):
    """延遲載入 google-genai，避免使用者未安裝套件時規則模式無法啟動。"""
    from google import genai  # type: ignore

    return genai.Client(api_key=api_key.strip())


def _extract_json_text(raw_text: str) -> str:
    """移除可能出現的 Markdown code fence，提升解析穩定度。"""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def analyze_idea(
    text: str,
    api_key: str = "",
    model_name: str = DEFAULT_GEMINI_MODEL,
) -> dict[str, Any]:
    """分析使用者輸入：有 API Key 時呼叫 Gemini，否則自動切換到關鍵字規則模式。"""
    cleaned_text = text.strip()
    if not api_key or not api_key.strip():
        return classify_with_rules(cleaned_text)

    try:
        client = _get_gemini_client(api_key)
        prompt = f"""你是一位親切且條理分明的「隨手靈感與素材整理小幫手」。
請閱讀使用者輸入的零碎文字，並完成以下三件事（全部使用繁體中文）：
1. 判斷最合適的單一分類，只能從「靈感、參考、待辦、筆記」四個中選一個。
   - 靈感：點子、創意發想、企劃構想、未來可以做的功能
   - 參考：網址、文章、工具、文件、影片、書籍、技術資料
   - 待辦：需要執行的任務、提醒事項、有時間期限的工作
   - 筆記：課堂/會議重點、觀察心得、方法與原則整理
2. 加上 1～3 個簡短好搜尋的標籤（不要加 #）。
3. 濃縮出一句重點摘要（約 15～45 字，忠實反映原文重點）。

使用者輸入：
\"\"\"{cleaned_text}\"\"\"
"""
        response = client.models.generate_content(
            model=model_name.strip() or DEFAULT_GEMINI_MODEL,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": ClassificationResult,
            },
        )
        parsed = ClassificationResult.model_validate_json(_extract_json_text(response.text or ""))
        tags = [t.strip().lstrip("#") for t in parsed.tags if t.strip()][:3]
        return {
            "category": parsed.category,
            "tags": tags or [parsed.category],
            "summary": parsed.summary.strip(),
            "source": "gemini",
            "warning": None,
        }
    except Exception as exc:
        fallback = classify_with_rules(cleaned_text)
        fallback["warning"] = f"Gemini API 呼叫失敗，已自動切換為關鍵字規則模式（{type(exc).__name__}: {exc}）"
        return fallback


def query_and_synthesize(
    query: str,
    ideas: list[dict[str, Any]],
    api_key: str = "",
    model_name: str = DEFAULT_GEMINI_MODEL,
    top_k: int = 8,
) -> dict[str, Any]:
    """從既有紀錄檢索相關內容，整理重點並提供 1～2 個簡短的下一步建議。"""
    cleaned_query = query.strip()
    matches = search_ideas(cleaned_query, ideas=ideas, limit=top_k)

    if not api_key or not api_key.strip():
        return synthesize_with_rules(cleaned_query, matches)

    # 若本地關鍵字沒撈到，且紀錄數量不大，提供最近幾筆給 Gemini 做語意判斷
    candidate_records = matches if matches else ideas[:10]
    if not candidate_records:
        return synthesize_with_rules(cleaned_query, [])

    try:
        client = _get_gemini_client(api_key)
        records_payload = [
            {
                "id": item.get("id", ""),
                "time": item.get("created_at", ""),
                "category": item.get("category", "筆記"),
                "tags": item.get("tags", []),
                "summary": item.get("summary", ""),
                "text": item.get("text", ""),
            }
            for item in candidate_records
        ]
        prompt = f"""你是一位「隨手靈感與素材整理小幫手」。
請根據下方本地端紀錄，回答使用者的提問或彙整該主題（全程使用繁體中文，語氣簡潔友善）。

使用者提問／關鍵字：
「{cleaned_query}」

檢索到的相關紀錄（JSON）：
{json.dumps(records_payload, ensure_ascii=False, indent=2)}

要求：
- 只根據提供的紀錄內容整理，不要憑空編造不存在的紀錄。
- 若紀錄中確實沒有相關資訊，請直接說明找不到相關紀錄，並建議可以補記什麼素材。
- 最後給出 1～2 個簡短、具體、可立刻執行的下一步建議。
"""
        response = client.models.generate_content(
            model=model_name.strip() or DEFAULT_GEMINI_MODEL,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": SynthesisResult,
            },
        )
        parsed = SynthesisResult.model_validate_json(_extract_json_text(response.text or ""))
        return {
            "overview": parsed.overview.strip(),
            "key_points": [kp.strip() for kp in parsed.key_points if kp.strip()][:4],
            "next_steps": [ns.strip() for ns in parsed.next_steps if ns.strip()][:2],
            "matches": matches if matches else candidate_records[:3],
            "source": "gemini",
            "warning": None,
        }
    except Exception as exc:
        fallback = synthesize_with_rules(cleaned_query, matches)
        fallback["warning"] = f"Gemini API 呼叫失敗，已自動切換為關鍵字規則模式（{type(exc).__name__}: {exc}）"
        return fallback

"""隨手靈感與素材整理小幫手 — Streamlit 繁體中文網頁介面。"""

from __future__ import annotations

import html
import json
import os
from typing import Any

import streamlit as st
from dotenv import load_dotenv

from agent import (
    DEFAULT_GEMINI_MODEL,
    MODEL_OPTIONS,
    analyze_idea,
    query_and_synthesize,
)
from storage import (
    CATEGORIES,
    DATA_FILE,
    add_idea,
    delete_idea,
    get_all_tags,
    get_category_counts,
    load_ideas,
    restore_sample_ideas,
)

# 載入 .env 檔案中的環境變數（例如 GEMINI_API_KEY）
load_dotenv()

# 分類視覺樣式設定
CATEGORY_STYLE: dict[str, dict[str, str]] = {
    "靈感": {"icon": "💡", "bg": "#FEF3C7", "fg": "#92400E", "border": "#FDE68A"},
    "參考": {"icon": "🔗", "bg": "#E0F2FE", "fg": "#075985", "border": "#BAE6FD"},
    "待辦": {"icon": "✅", "bg": "#FFE4E6", "fg": "#9F1239", "border": "#FECDD3"},
    "筆記": {"icon": "📝", "bg": "#DCFCE7", "fg": "#166534", "border": "#BBF7D0"},
}

SOURCE_LABEL: dict[str, str] = {
    "gemini": "🤖 Gemini AI",
    "rule": "🧩 關鍵字規則",
    "demo": "🧪 示範資料",
}

DEMO_INPUTS: list[tuple[str, str]] = [
    (
        "💡 靈感範例",
        "突然想到期末展示可以做一個「一週靈感回顧」的小區塊，讓使用者週末快速回看這週存下來的點子與筆記，未來還可以加上小圖表，畫面會更有互動感。",
    ),
    (
        "🔗 參考範例",
        "這篇 Streamlit 官方文件很實用：https://docs.streamlit.io/，裡面有側邊欄表單、標籤分頁和 session_state 的完整範例，寫期末 UI 可以直接參考。",
    ),
    (
        "✅ 待辦範例",
        "下週三報告前要記得把 .env.example 準備好、錄一段 1 分鐘操作示範影片，還要再檢查一次沒有 API Key 時規則模式能不能順跑。",
    ),
    (
        "📝 筆記範例",
        "今天老師課堂提醒：AI Agent 的設計重點不是把模型接得多複雜，而是要解決明確的痛點，並且把輸出格式整理成方便人閱讀與後續追蹤的結構。",
    ),
]


def inject_custom_css() -> None:
    """注入簡潔柔和的自訂樣式，提升繁體中文閱讀體驗。"""
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 960px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        .hero-box {
            padding: 1.25rem 1.5rem;
            border-radius: 16px;
            background: linear-gradient(135deg, #F8FAFC 0%, #EEF2FF 100%);
            border: 1px solid #E2E8F0;
            margin-bottom: 1.25rem;
        }
        .hero-title {
            font-size: 1.85rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0 0 0.35rem 0;
        }
        .hero-subtitle {
            font-size: 0.98rem;
            color: #475569;
            margin: 0;
            line-height: 1.6;
        }
        .badge {
            display: inline-block;
            padding: 0.2rem 0.65rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            margin-right: 0.4rem;
            margin-bottom: 0.25rem;
        }
        .tag-pill {
            display: inline-block;
            padding: 0.15rem 0.55rem;
            border-radius: 999px;
            font-size: 0.78rem;
            background-color: #F1F5F9;
            color: #334155;
            border: 1px solid #E2E8F0;
            margin-right: 0.35rem;
            margin-bottom: 0.25rem;
        }
        .meta-text {
            font-size: 0.8rem;
            color: #64748B;
        }
        .summary-line {
            font-size: 1rem;
            font-weight: 600;
            color: #1E293B;
            margin: 0.45rem 0 0.35rem 0;
            line-height: 1.55;
        }
        .original-text {
            font-size: 0.92rem;
            color: #475569;
            line-height: 1.6;
            margin: 0.25rem 0 0 0;
        }
        .mode-pill-ai {
            display: inline-block;
            padding: 0.3rem 0.75rem;
            border-radius: 10px;
            background-color: #DCFCE7;
            color: #166534;
            font-size: 0.85rem;
            font-weight: 600;
            border: 1px solid #BBF7D0;
            margin-bottom: 0.6rem;
        }
        .mode-pill-rule {
            display: inline-block;
            padding: 0.3rem 0.75rem;
            border-radius: 10px;
            background-color: #FEF3C7;
            color: #92400E;
            font-size: 0.85rem;
            font-weight: 600;
            border: 1px solid #FDE68A;
            margin-bottom: 0.6rem;
        }
        .step-box {
            padding: 0.65rem 0.9rem;
            border-radius: 10px;
            background-color: #EFF6FF;
            border-left: 4px solid #3B82F6;
            color: #1E3A8A;
            margin-bottom: 0.5rem;
            font-size: 0.94rem;
            line-height: 1.5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_badges_html(category: str, tags: list[str]) -> str:
    """組裝分類徽章與標籤 HTML（已做 HTML 跳脫確保安全）。"""
    style = CATEGORY_STYLE.get(category, CATEGORY_STYLE["筆記"])
    safe_cat = html.escape(category)
    parts = [
        f'<span class="badge" style="background:{style["bg"]};color:{style["fg"]};'
        f'border:1px solid {style["border"]};">{style["icon"]} {safe_cat}</span>'
    ]
    for tag in tags:
        parts.append(f'<span class="tag-pill">#{html.escape(str(tag))}</span>')
    return "".join(parts)


def render_idea_card(
    item: dict[str, Any],
    show_delete: bool = False,
    key_prefix: str = "card",
) -> None:
    """渲染單筆靈感／素材紀錄卡片。"""
    category = item.get("category", "筆記")
    tags = item.get("tags", [])
    summary = html.escape(str(item.get("summary", "")))
    text = html.escape(str(item.get("text", "")))
    created_at = html.escape(str(item.get("created_at", "")))
    source_label = html.escape(SOURCE_LABEL.get(item.get("source", "rule"), "🧩 規則整理"))
    item_id = str(item.get("id", ""))

    with st.container(border=True):
        top_left, top_right = st.columns([5, 1]) if show_delete else (st.container(), None)
        with top_left:
            st.markdown(render_badges_html(category, tags), unsafe_allow_html=True)
            st.markdown(f'<div class="summary-line">{summary}</div>', unsafe_allow_html=True)
            if text and text != summary:
                st.markdown(f'<div class="original-text">{text}</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="meta-text" style="margin-top:0.5rem;">🕒 {created_at}　｜　{source_label}</div>',
                unsafe_allow_html=True,
            )
        if show_delete and top_right is not None:
            with top_right:
                if st.button("刪除", key=f"{key_prefix}_del_{item_id}", help="刪除此筆紀錄"):
                    if delete_idea(item_id):
                        st.toast("已刪除紀錄", icon="🗑️")
                        st.rerun()


def set_idea_input(text: str) -> None:
    """on_click callback：填入示範文字到輸入框。"""
    st.session_state["idea_input_box"] = text


def set_query_input(query: str) -> None:
    """on_click callback：填入快速查詢主題。"""
    st.session_state["query_input_box"] = query


def render_sidebar(ideas: list[dict[str, Any]]) -> tuple[str, str]:
    """繪製側邊欄：API Key 設定、模型選擇、資料統計與示範工具。"""
    with st.sidebar:
        st.header("⚙️ 設定與狀態")

        env_api_key = os.getenv("GEMINI_API_KEY", "").strip()
        env_model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL

        st.caption("可在此直接輸入 Gemini API Key，或寫在專案目錄的 `.env` 檔中。")
        sidebar_key = st.text_input(
            "Gemini API Key（選填）",
            value=st.session_state.get("sidebar_api_key", ""),
            type="password",
            placeholder="AIza...（留空即使用規則示範模式）",
            help="金鑰只保留於本次瀏覽器工作階段，不會寫入 ideas.json。",
        )
        st.session_state["sidebar_api_key"] = sidebar_key

        effective_api_key = sidebar_key.strip() or env_api_key

        # 模式指示燈
        if effective_api_key:
            key_origin = "側邊欄" if sidebar_key.strip() else ".env 檔"
            st.markdown(
                f'<div class="mode-pill-ai">🟢 Gemini AI 模式（來源：{key_origin}）</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="mode-pill-rule">🟡 離線規則示範模式（未設定 Key）</div>',
                unsafe_allow_html=True,
            )
            st.caption("未填寫 API Key 也能完整示範自動分類、標籤、摘要、存檔與檢索功能。")

        # 模型選擇
        model_choices = list(MODEL_OPTIONS)
        if env_model not in model_choices:
            model_choices.insert(0, env_model)
        model_choices.append("自訂模型名稱...")

        selected_choice = st.selectbox(
            "Gemini 模型",
            options=model_choices,
            index=model_choices.index(env_model),
            disabled=not bool(effective_api_key),
        )
        if selected_choice == "自訂模型名稱...":
            effective_model = st.text_input(
                "輸入自訂模型 ID",
                value=env_model,
                disabled=not bool(effective_api_key),
            ).strip() or DEFAULT_GEMINI_MODEL
        else:
            effective_model = selected_choice

        st.divider()

        # 統計摘要
        st.subheader("📊 素材統計")
        counts = get_category_counts(ideas)
        st.metric("累積紀錄總數", f"{len(ideas)} 筆")
        col_a, col_b = st.columns(2)
        with col_a:
            st.write(f"💡 靈感：**{counts['靈感']}**")
            st.write(f"✅ 待辦：**{counts['待辦']}**")
        with col_b:
            st.write(f"🔗 參考：**{counts['參考']}**")
            st.write(f"📝 筆記：**{counts['筆記']}**")

        st.divider()

        # 資料管理與課堂演示工具
        st.subheader("🧰 資料工具")
        json_export = json.dumps(ideas, ensure_ascii=False, indent=2)
        st.download_button(
            label="📥 匯出 ideas.json",
            data=json_export.encode("utf-8"),
            file_name="ideas.json",
            mime="application/json",
        )
        if st.button("🧪 補入示範資料"):
            added = restore_sample_ideas()
            if added > 0:
                st.toast(f"已補入 {added} 筆示範資料", icon="✨")
                st.rerun()
            else:
                st.toast("示範資料已經都在紀錄中囉！", icon="ℹ️")

        st.caption(f"本地存檔位置：`{DATA_FILE.name}`")

    return effective_api_key, effective_model


def main() -> None:
    st.set_page_config(
        page_title="隨手靈感與素材整理小幫手",
        page_icon="✨",
        layout="centered",
    )
    inject_custom_css()

    # 初始化必要的 session_state
    st.session_state.setdefault("idea_input_box", "")
    st.session_state.setdefault("query_input_box", "")
    st.session_state.setdefault("last_saved_record", None)
    st.session_state.setdefault("last_warning", None)
    st.session_state.setdefault("last_synthesis", None)
    st.session_state.setdefault("last_query_text", "")

    ideas = load_ideas()
    api_key, model_name = render_sidebar(ideas)

    # 頂部標題區塊
    st.markdown(
        """
        <div class="hero-box">
            <div class="hero-title">✨ 隨手靈感與素材整理小幫手</div>
            <p class="hero-subtitle">
                把腦中零碎的想法、網址、待辦或課堂筆記丟進來，自動幫你<strong>分類、貼標籤、濃縮摘要</strong>並存進本地端 JSON；需要時隨時輸入主題提問，幫你彙整重點並提出下一步建議。
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_add, tab_search, tab_all = st.tabs(
        ["✍️ 隨手記一筆", "🔎 主題檢索與彙整", f"📚 所有紀錄 ({len(ideas)})"]
    )

    # ------------------------------------------------------------------
    # Tab 1：輸入與自動分類、重點摘要與存檔
    # ------------------------------------------------------------------
    with tab_add:
        st.subheader("輸入一段零碎文字或想法")
        st.caption("不知道要輸入什麼？可以點下方範例按鈕快速填入，方便課堂演示：")

        demo_cols = st.columns(len(DEMO_INPUTS))
        for idx, (label, sample_text) in enumerate(DEMO_INPUTS):
            with demo_cols[idx]:
                st.button(
                    label,
                    key=f"demo_btn_{idx}",
                    on_click=set_idea_input,
                    args=(sample_text,),
                )

        user_text = st.text_area(
            "靈感／素材內容",
            key="idea_input_box",
            height=135,
            placeholder="例如：期末專題簡報想先從日常痛點開場，再現場 Demo 自動分類功能，這週五前要測試完沒有 API Key 的情況…",
        )

        submit_col, clear_col, _ = st.columns([2, 1, 3])
        with submit_col:
            submitted = st.button("🚀 自動整理並存檔", type="primary")
        with clear_col:
            st.button("清空文字", on_click=set_idea_input, args=("",))

        if submitted:
            if not user_text.strip():
                st.warning("請先輸入一段文字再送出喔！")
            else:
                spinner_msg = "Gemini AI 正在分類與摘要中…" if api_key else "正在以關鍵字規則自動整理中…"
                with st.spinner(spinner_msg):
                    analysis = analyze_idea(user_text, api_key=api_key, model_name=model_name)
                    record = add_idea(
                        text=user_text,
                        category=analysis["category"],
                        tags=analysis["tags"],
                        summary=analysis["summary"],
                        source=analysis["source"],
                    )
                st.session_state["last_saved_record"] = record
                st.session_state["last_warning"] = analysis.get("warning")
                st.rerun()

        # 顯示剛剛整理完成的結果
        if st.session_state.get("last_warning"):
            st.warning(st.session_state["last_warning"])

        last_record = st.session_state.get("last_saved_record")
        if last_record:
            st.success("🎉 整理完成！已自動存檔至 `ideas.json`")
            render_idea_card(last_record, show_delete=False, key_prefix="latest")

        st.divider()
        st.subheader("🕒 最近存下的紀錄")
        if not ideas:
            st.info("目前還沒有任何紀錄，試著在上方輸入第一筆想法，或從側邊欄「補入示範資料」。")
        else:
            for item in ideas[:3]:
                render_idea_card(item, show_delete=False, key_prefix="recent")

    # ------------------------------------------------------------------
    # Tab 2：主題檢索與彙整
    # ------------------------------------------------------------------
    with tab_search:
        st.subheader("輸入關鍵字或主題，讓小幫手幫你彙整")
        st.caption("可以輸入單一關鍵字（如 `Streamlit`、`簡報`），也可以直接用自然語言提問（如 `期末專題有哪些靈感和待辦？`）。")

        # 快速提問按鈕（按鈕文字精簡避免截斷，填入完整提問）
        quick_queries = [
            ("期末專題整理", "期末專題有哪些靈感和待辦？"),
            ("簡報與 Demo", "簡報與 Demo"),
            ("Streamlit", "Streamlit"),
            ("Gemini", "Gemini"),
        ]
        q_cols = st.columns(len(quick_queries))
        for idx, (q_label, q_text) in enumerate(quick_queries):
            with q_cols[idx]:
                st.button(
                    q_label,
                    key=f"quick_q_{idx}",
                    on_click=set_query_input,
                    args=(q_text,),
                )

        query_text = st.text_input(
            "搜尋／提問",
            key="query_input_box",
            placeholder="例如：幫我整理所有跟「期末專題」有關的重點和下一步建議",
        )
        run_search = st.button("🔍 檢索並彙整重點", type="primary")

        if run_search:
            if not query_text.strip():
                st.warning("請輸入想查詢的關鍵字或問題。")
            else:
                spinner_msg = "Gemini AI 正在檢索並彙整重點…" if api_key else "正在從本地紀錄檢索並整理重點…"
                with st.spinner(spinner_msg):
                    result = query_and_synthesize(
                        query=query_text,
                        ideas=ideas,
                        api_key=api_key,
                        model_name=model_name,
                    )
                st.session_state["last_synthesis"] = result
                st.session_state["last_query_text"] = query_text.strip()

        synthesis = st.session_state.get("last_synthesis")
        if synthesis:
            if synthesis.get("warning"):
                st.warning(synthesis["warning"])

            source_tag = "🤖 Gemini AI 彙整" if synthesis.get("source") == "gemini" else "🧩 關鍵字規則彙整"
            with st.container(border=True):
                st.markdown(
                    f"#### 📌 「{html.escape(st.session_state.get('last_query_text', ''))}」整理結果　"
                    f'<span class="tag-pill">{html.escape(source_tag)}</span>',
                    unsafe_allow_html=True,
                )
                st.write(synthesis.get("overview", ""))

                key_points = synthesis.get("key_points", [])
                if key_points:
                    st.markdown("**重點摘要**")
                    for point in key_points:
                        st.markdown(f"- {point}")

                next_steps = synthesis.get("next_steps", [])
                if next_steps:
                    st.markdown("**🚀 建議的下一步**")
                    for idx, step in enumerate(next_steps, start=1):
                        st.markdown(
                            f'<div class="step-box"><strong>{idx}.</strong> {html.escape(step)}</div>',
                            unsafe_allow_html=True,
                        )

            matches = synthesis.get("matches", [])
            st.markdown(f"##### 📎 參考到的原始紀錄（{len(matches)} 筆）")
            if not matches:
                st.info("這次查詢沒有命中本地端紀錄。")
            else:
                for item in matches:
                    render_idea_card(item, show_delete=False, key_prefix="match")

    # ------------------------------------------------------------------
    # Tab 3：所有素材紀錄瀏覽與篩選
    # ------------------------------------------------------------------
    with tab_all:
        st.subheader("瀏覽與管理所有已存檔素材")

        filter_col1, filter_col2 = st.columns([2, 1])
        with filter_col1:
            keyword_filter = st.text_input(
                "關鍵字過濾",
                placeholder="輸入文字、標籤或摘要關鍵字…",
            ).strip().lower()
        with filter_col2:
            category_filter = st.selectbox(
                "分類篩選",
                options=["全部"] + CATEGORIES,
            )

        # 顯示常用標籤供參考
        top_tags = get_all_tags(ideas, top_n=10)
        if top_tags:
            tags_html = " ".join(
                f'<span class="tag-pill">#{html.escape(tag)} ({count})</span>'
                for tag, count in top_tags
            )
            st.markdown(f'<div style="margin-bottom:0.8rem;">常用標籤：{tags_html}</div>', unsafe_allow_html=True)

        filtered = []
        for item in ideas:
            if category_filter != "全部" and item.get("category") != category_filter:
                continue
            if keyword_filter:
                haystack = " ".join(
                    [
                        str(item.get("text", "")),
                        str(item.get("summary", "")),
                        str(item.get("category", "")),
                        " ".join(str(t) for t in item.get("tags", [])),
                    ]
                ).lower()
                if keyword_filter not in haystack:
                    continue
            filtered.append(item)

        if not filtered:
            st.info("沒有符合篩選條件的紀錄。")
        else:
            st.caption(f"共顯示 {len(filtered)} 筆紀錄（依時間由新到舊排列）。")
            for item in filtered:
                render_idea_card(item, show_delete=True, key_prefix="all")


if __name__ == "__main__":
    main()

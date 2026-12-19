# ✨ 隨手靈感與素材整理小幫手（AI Agent）

使用 **Python + Streamlit + Google Gemini API** 製作的期末作業專案。  
將腦中零碎的想法、網址、待辦與課堂筆記統一丟進介面，Agent 會自動完成 **分類、貼標籤、濃縮摘要與本地存檔**，並支援 **主題檢索、重點彙整與下一步建議**。

## ✨ 核心功能

1. **輸入與自動分類**：自動判斷為 `靈感`、`參考`、`待辦`、`筆記` 四大類，並加上 1～3 個簡短標籤。
2. **重點摘要與本地存檔**：自動將較長文字濃縮成一句重點摘要，連同原文、分類、標籤與時間儲存至 `ideas.json`。
3. **主題檢索與彙整**：輸入關鍵字或自然語言提問（如「期末專題有哪些靈感和待辦？」），從既有紀錄中檢索相關素材，整理重點並給出 1～2 個簡短的下一步建議。
4. **雙模式支援（無 Key 也能順跑）**：
   - **🟢 Gemini AI 模式**：透過側邊欄或 `.env` 設定 API Key，使用官方 `google-genai` SDK 的 Structured Outputs（Pydantic）穩定回傳 JSON。
   - **🟡 離線規則示範模式**：未填寫 API Key（或 API 暫時無法連線）時，自動切換為關鍵字規則模式，確保課堂演示不中斷。

## 📁 專案結構

```text
idea-agent/
├── app.py              # Streamlit 繁體中文網頁介面（主程式）
├── agent.py            # AI Agent 核心邏輯（Gemini API + 關鍵字規則備援）
├── storage.py          # 本地端 ideas.json 讀寫、刪除、統計與中文檢索模組
├── ideas.json          # 本地資料檔（已內建 5 筆示範資料方便課堂演示）
├── requirements.txt    # Python 套件清單
├── .env.example        # API Key 與模型設定範本
├── .gitignore          # 避免誤傳 .env 與快取檔
└── README.md           # 專案說明文件
```

## 🚀 安裝與執行步驟（Windows PowerShell）

### 1. 確認已安裝 Python 3.10 以上版本
若電腦尚未安裝 Python，請先至 [Python 官網](https://www.python.org/downloads/) 下載安裝（安裝時記得勾選 **Add python.exe to PATH**）。

安裝完成後重新開啟終端機，確認版本：
```powershell
python --version
```

### 2. 進入專案資料夾並建立虛擬環境（建議）
```powershell
cd c:\Users\User\Desktop\idea-agent
python -m venv .venv
.venv\Scripts\Activate.ps1
```
> 若 PowerShell 提示無法執行腳本，可改執行 `.\.venv\Scripts\activate.bat`（使用 CMD），或直接跳過虛擬環境安裝套件。

### 3. 安裝所需套件
```powershell
pip install -r requirements.txt
```

### 4. 設定 Gemini API Key（選填）
你有兩種方式設定金鑰（可至 [Google AI Studio](https://aistudio.google.com/apikey) 申請免費 API Key）：

- **方式 A（推薦給課堂展示）：直接在網頁側邊欄貼上**  
  啟動網頁後，在左側「Gemini API Key（選填）」輸入框貼上即可立即切換為 `🟢 Gemini AI 模式`。金鑰只留在當次工作階段，不會寫進 `ideas.json`。
- **方式 B：使用 `.env` 檔案**  
  將 `.env.example` 複製一份並改名為 `.env`，填入你的金鑰：
  ```env
  GEMINI_API_KEY=你的金鑰
  GEMINI_MODEL=gemini-3.8-flash
  ```
- **不設定 API Key 也可以嗎？**  
  可以！留空就會自動進入 `🟡 離線規則示範模式`，仍可完整示範分類、標籤、摘要、存檔與檢索功能。

### 5. 啟動網頁介面
```powershell
streamlit run app.py
```
瀏覽器會自動開啟 `http://localhost:8501`，就能開始使用！

## 🎤 課堂演示建議流程

1. **展示離線規則模式**：先不填 API Key，在「✍️ 隨手記一筆」點擊上方範例按鈕並送出，展示即使沒有網路或金鑰也能自動分類、貼標籤、產生摘要並存進 `ideas.json`。
2. **切換 Gemini AI 模式**：在側邊欄貼上 API Key，再輸入一段比較口語或零碎的文字，對比 AI 語意分類與濃縮摘要的效果。
3. **展示主題檢索與彙整**：切到「🔎 主題檢索與彙整」，點選「期末專題有哪些靈感和待辦？」，展示 Agent 如何依據本地紀錄整理重點、給出下一步建議，並列出引用的原始素材卡片。
4. **管理與匯出紀錄**：切到「📚 所有紀錄」，示範關鍵字過濾、分類篩選、刪除與側邊欄匯出 `ideas.json`。

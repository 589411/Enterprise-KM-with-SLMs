# 🚀 快速開始指南

## 5 分鐘快速體驗

### 步驟 1: 克隆專案

```bash
git clone https://github.com/YOUR_USERNAME/enterprise_KM_public.git
cd enterprise_KM_public
```

### 步驟 2: 安裝依賴

```bash
# 建議使用虛擬環境
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# 安裝依賴
pip install -r requirements.txt
```

### 步驟 3: 配置 API

```bash
# 複製環境變數範例
cp .env.example .env

# 編輯 .env 並填入您的 Gemini API Key
# 可在此申請: https://makersuite.google.com/app/apikey
nano .env
```

### 步驟 4: 運行演示

```bash
# 方式 A: 使用 CLI（推薦）
python cli.py

# 方式 B: 直接處理 demo_project
cd doc_to_rag_pipeline
python main.py

# 方式 C: 啟動 Vault Viewer
cd vault_viewer
python server.py
# 瀏覽器訪問: http://localhost:5001
```

## 📁 Demo Project 結構

系統已包含一個完整的演示專案：

```
projects/demo_project/
├── input_docs/           # 📄 輸入文件
│   ├── 測試文件1.txt
│   ├── 企業流程管理.txt
│   ├── 知識管理系統測試文件.txt
│   └── 數位轉型指南.txt
└── (處理後會生成)
    ├── pending_review/   # ⏳ 待審核的QA
    ├── approved_qa/      # ✅ 已核准的QA
    └── obsidian_vault/   # 📚 生成的知識庫
        ├── 00-索引/
        ├── 01-概念/
        ├── 02-重點整理/
        └── 03-原始文件/
```

## 🎯 主要功能演示

### 1. 智慧文件處理

```bash
# 處理 demo_project 中的文件
cd doc_to_rag_pipeline
python main.py

# 系統會：
# 1. 讀取 input_docs 中的所有文件
# 2. 使用 Gemini API 進行智慧分析
# 3. 提取關鍵概念和重要內容
# 4. 生成結構化的知識庫
```

### 2. 知識庫檢視

```bash
# 啟動 Web 檢視器
cd vault_viewer
python server.py

# 開啟瀏覽器訪問 http://localhost:5001
# 可以：
# - 瀏覽生成的知識庫
# - 查看概念關係圖
# - 搜尋特定內容
```

### 3. RAG 查詢

```bash
# 建立索引
cd rag_query_system
python vault_indexer.py ../projects/demo_project/obsidian_vault/

# 執行查詢
python query_interface.py

# 輸入問題，系統會從知識庫中檢索相關資訊並回答
```

## 📝 自定義您的專案

### 創建新專案

```bash
# 1. 在 projects/ 下創建新資料夾
mkdir -p projects/my_project/input_docs

# 2. 放入您的文件
cp your_documents/* projects/my_project/input_docs/

# 3. 修改配置（可選）
cp doc_to_rag_pipeline/config.json doc_to_rag_pipeline/config_my_project.json

# 4. 處理文件
cd doc_to_rag_pipeline
python main.py --project my_project
```

### 調整 AI 分析參數

編輯 `doc_to_rag_pipeline/config.json`:

```json
{
  "gemini_model": "gemini-pro",
  "temperature": 0.7,
  "max_tokens": 2048,
  "importance_threshold": 7.0,
  "enable_review": true
}
```

## 🔧 常見問題

### Q1: API 請求速度較慢？

```bash
# 調整批次大小和請求延遲
# 在 config.json 中：
{
  "batch_size": 5,
  "request_delay": 1.0
}
```

### Q2: 想要處理 PDF 文件？

```bash
# 系統已支持 PDF，確保安裝：
pip install PyPDF2 python-docx
```

### Q3: 如何部署到生產環境？

```bash
# 使用 gunicorn 啟動 Web 服務
pip install gunicorn
gunicorn vault_viewer.server:app -w 4 -b 0.0.0.0:5001

# 或使用靜態部署
cd vault_viewer
./deploy_static.sh
# 將 deploy_static/ 資料夾部署到任何靜態主機
```

## 📚 進階學習

### 文件說明
- [完整 README](README.md) - 專案總覽
- [開發指南](DEVELOPMENT.md) - 深入技術細節
- [RAG 系統文件](rag_query_system/README.md)
- [Vault Viewer 文件](vault_viewer/README.md)

### 核心概念
1. **智慧文件分析** - 如何使用 SLM 理解文件
2. **概念提取** - 自動識別關鍵術語
3. **關係建立** - 建立知識圖譜
4. **RAG 查詢** - 檢索增強生成

## 🤝 獲取幫助

- 🐛 [提交 Issue](../../issues)
- 💬 [討論區](../../discussions)
- 📖 [Wiki](../../wiki)

## ⚡ 快速測試

想要快速測試系統是否正常運作？

```bash
# 運行系統測試
python -c "
from doc_to_rag_pipeline.intelligent_processor import IntelligentProcessor
processor = IntelligentProcessor()
print('✅ 系統運作正常！')
"

# 檢查 API 連接
python -c "
import google.generativeai as genai
import os
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-pro')
response = model.generate_content('Hello')
print('✅ Gemini API 連接成功！')
"
```

---

**開始探索**: 建議從 `demo_project` 開始，了解整個工作流程後再處理自己的文件。

**提示**: 第一次運行可能需要較長時間進行 API 請求，請耐心等待。

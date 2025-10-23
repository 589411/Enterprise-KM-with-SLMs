# 🧠 Enterprise Knowledge Management System

> 一個基於 AI 的企業知識管理系統，使用 SLM (Small Language Model) 進行智慧文件分析和知識萃取

## 📋 專案簡介

這個專案展示了如何使用現代 AI 技術（特別是小型語言模型）來：

1. **智慧文件處理** - 自動分析文件內容，提取關鍵概念
2. **知識圖譜建構** - 建立概念之間的關聯網路
3. **RAG 查詢系統** - 提供精準的知識檢索和問答
4. **視覺化知識庫** - 以 Obsidian 格式呈現結構化知識

## 🎯 核心功能

### 1. 文件智慧處理 (`doc_to_rag_pipeline`)

- **批次處理**: 支援多種文件格式（PDF, DOCX, TXT）
- **OCR 辨識**: 自動辨識圖片和掃描文件
- **智慧分析**: 使用 Gemini API 進行語義分析
- **品質控制**: 內建審核流程確保內容品質

### 2. RAG 查詢系統 (`rag_query_system`)

- **向量檢索**: 使用 ChromaDB 進行高效語義搜尋
- **增量索引**: 支援知識庫的動態更新
- **多策略查詢**: 提供多種查詢最佳化策略

### 3. 知識庫檢視器 (`vault_viewer`)

- **Web 介面**: 友善的知識庫瀏覽介面
- **關係圖譜**: 視覺化概念關聯
- **靜態部署**: 支援 GitHub Pages 部署

## 🚀 快速開始

### 前置需求

```bash
# Python 3.9+
# Node.js 14+
```

### 安裝

```bash
# 1. 克隆專案
git clone https://github.com/589411/enterprise_KM_public.git
cd enterprise_KM_public

# 2. 安裝 Python 依賴
pip install -r requirements.txt

# 3. 安裝 Node.js 依賴（可選）
npm install
```

### 配置

1. 複製環境變數範例檔案：
```bash
cp .env.example .env
```

2. 編輯 `.env` 並填入您的 API 金鑰：
```
GEMINI_API_KEY=your_api_key_here
```

### 使用範例

#### 處理文件並建立知識庫

```bash
# 使用 CLI 介面
python cli.py

# 或直接執行處理流程
cd doc_to_rag_pipeline
python main.py
```

#### 啟動 RAG 查詢系統

```bash
cd rag_query_system
python query_interface.py
```

#### 啟動知識庫檢視器

```bash
cd vault_viewer
python server.py
```

然後開啟瀏覽器訪問 http://localhost:5001

## 📁 專案結構

```
enterprise_KM_public/
├── doc_to_rag_pipeline/      # 文件處理管線
│   ├── main.py               # 主程式
│   ├── intelligent_processor.py  # 智慧處理器
│   ├── batch_processor.py    # 批次處理
│   └── review_tool.py        # 審核工具
├── rag_query_system/          # RAG 查詢系統
│   ├── query_interface.py    # 查詢介面
│   ├── vault_indexer.py      # 索引建立
│   └── rag_query_engine.py   # 查詢引擎
├── vault_viewer/              # 知識庫檢視器
│   ├── server.py             # Web 伺服器
│   ├── generate_vault_data.py  # 資料生成器
│   └── index.html            # 前端介面
├── vault_viewer_static/       # 靜態版本檢視器
└── projects/                  # 專案資料
    └── demo_project/          # 演示專案
```

## 🎨 核心特色

### 智慧文件分析

系統使用 SLM 進行多層次分析：

1. **內容分類** - 識別文件類型和章節結構
2. **概念提取** - 自動提取專業術語和關鍵概念
3. **重要性評分** - 評估內容的業務價值
4. **關係建立** - 發現概念之間的關聯

### 結構化知識輸出

生成的知識庫包含：

```
obsidian_vault/
├── 00-索引/           # 知識地圖和導航
├── 01-概念/           # 核心概念解釋
├── 02-重點整理/       # 結構化摘要
└── 03-原始文件/       # 按重要性分類的原文
```

## 🛠 技術棧

- **AI/ML**: Google Gemini API, ChromaDB
- **Backend**: Python 3.9+, FastAPI
- **Frontend**: Vanilla JavaScript, D3.js
- **文件處理**: python-docx, PyPDF2, pytesseract
- **知識管理**: Obsidian markdown format

## 📚 使用案例

這個系統可以應用於：

- ✅ 企業文件管理和知識萃取
- ✅ 技術文件的智慧整理
- ✅ 法規標準的結構化分析
- ✅ 培訓教材的自動生成
- ✅ 專業知識庫的建立

## 🔧 開發指南

### 添加新的文件處理器

在 `doc_to_rag_pipeline/` 中創建新的處理器：

```python
from intelligent_processor import IntelligentProcessor

class CustomProcessor(IntelligentProcessor):
    def process_document(self, file_path):
        # 自定義處理邏輯
        pass
```

### 擴展查詢策略

在 `rag_query_system/` 中添加新的查詢策略：

```python
def custom_query_strategy(vault_path, query):
    # 自定義查詢邏輯
    return results
```

## 📖 文件說明

詳細文件請參閱：

- [文件處理管線指南](doc_to_rag_pipeline/README.md)
- [RAG 查詢系統指南](rag_query_system/README.md)
- [知識庫檢視器指南](vault_viewer/README.md)

## 🤝 貢獻指南

歡迎提交 Pull Request！請確保：

1. 程式碼遵循專案風格
2. 包含適當的測試
3. 更新相關文件
4. 不包含敏感資訊或 API 金鑰

## 📄 授權

MIT License - 詳見 [LICENSE](LICENSE) 檔案

## 🙏 致謝

- Google Gemini API 提供強大的語言理解能力
- Obsidian 提供優秀的知識管理範式
- ChromaDB 提供高效的向量檢索

## 📧 聯絡方式

如有問題或建議，請開 Issue 或 Pull Request。

---

**注意**: 本專案為開發範例，展示 SLM 在企業知識管理中的應用。實際部署時請確保：
- 妥善保管 API 金鑰
- 遵守資料隱私規範
- 根據實際需求調整配置

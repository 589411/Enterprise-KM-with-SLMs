# 🚀 開發指南

## 專案概述

這是一個展示如何使用 Small Language Model (SLM) 進行企業知識管理的範例專案。系統設計理念是將傳統的文件切片方式提升為智慧化的知識萃取和結構化管理。

## 核心創新點

### 1. 智慧文件分析 vs 傳統切片

**傳統方式的問題**：
- 產生大量無意義的檔案片段
- 缺乏語義理解
- 無法建立知識關聯
- 難以評估內容重要性

**智慧分析方案**：
- 使用 SLM 理解文件語義
- 自動提取核心概念
- 建立概念關聯網路
- 評估內容業務價值

### 2. 多階段處理流程

```
原始文件 → SLM 分析 → 概念提取 → 關係建立 → 結構化輸出
```

每個階段都經過精心設計的 Prompt Engineering，確保輸出品質。

## 技術架構

### 文件處理管線 (doc_to_rag_pipeline)

```python
# 智慧處理流程
1. 文件讀取和預處理
2. SLM 語義分析
   - 內容分類
   - 重要性評分
   - 概念識別
3. 人工審核（可選）
4. 知識庫生成
```

### RAG 查詢系統 (rag_query_system)

```python
# 查詢流程
1. 問題理解和擴展
2. 向量相似度檢索
3. 上下文組裝
4. 答案生成
```

### 知識庫檢視器 (vault_viewer)

- 基於 Obsidian 格式的知識管理
- 支援概念圖譜視覺化
- 提供靜態部署選項

## 開發環境設置

### 1. 安裝依賴

```bash
# Python 環境
python -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

pip install -r requirements.txt
```

### 2. 配置 API

```bash
# 複製環境變數範例
cp .env.example .env

# 編輯 .env 填入您的 Gemini API Key
# 可在 https://makersuite.google.com/app/apikey 申請
```

### 3. 準備測試資料

系統已包含 `demo_project` 作為範例：

```
projects/demo_project/
├── input_docs/              # 放入要處理的文件
│   ├── 測試文件1.txt
│   ├── 企業流程管理.txt
│   └── ...
└── (系統會自動生成以下目錄)
    ├── pending_review/      # 待審核的 QA
    ├── approved_qa/         # 已核准的 QA
    └── obsidian_vault/      # 生成的知識庫
```

## 使用範例

### 方案 A：使用 CLI 介面（推薦新手）

```bash
python cli.py
```

會出現互動式選單，跟著指示操作即可。

### 方案 B：直接使用處理管線

```bash
cd doc_to_rag_pipeline
python main.py
```

### 方案 C：使用批次處理

```python
from doc_to_rag_pipeline.batch_processor import BatchProcessor

processor = BatchProcessor(project_name="demo_project")
processor.process_all_documents()
```

## 核心組件說明

### IntelligentProcessor

智慧文件處理器的核心邏輯：

```python
class IntelligentProcessor:
    def analyze_chunk(self, chunk, context):
        """
        分析文本片段
        
        返回:
        - importance_score: 重要性評分 (0-10)
        - content_type: 內容類型
        - key_concepts: 關鍵概念列表
        - relationships: 概念關係
        """
        pass
```

### VaultIndexer

向量索引建立器：

```python
class VaultIndexer:
    def index_vault(self, vault_path):
        """
        為知識庫建立向量索引
        
        支援:
        - 增量更新
        - 多策略索引
        - 效能最佳化
        """
        pass
```

### QueryEngine

RAG 查詢引擎：

```python
class QueryEngine:
    def query(self, question, top_k=5):
        """
        執行知識庫查詢
        
        參數:
        - question: 使用者問題
        - top_k: 返回最相關的 k 個結果
        
        返回:
        - answer: 生成的答案
        - sources: 引用來源
        - confidence: 信心度
        """
        pass
```

## Prompt Engineering 策略

系統使用精心設計的 Prompt 來確保輸出品質：

### 文件分析 Prompt

```
你是專業的文件分析師，專精於企業知識管理。

請分析以下文本片段，識別：
1. 內容類型 (概念/流程/政策/標準)
2. 重要性評分 (0-10分)
3. 關鍵概念列表
4. 概念之間的關係

請以 JSON 格式回答...
```

### 概念提取 Prompt

```
你是企業知識管理專家，擅長將複雜概念轉化為實用知識。

請為概念「{concept}」創建知識庫條目：
1. 清晰的定義
2. 實際應用場景
3. 相關概念連結
4. 實務注意事項
```

## 測試和驗證

### 單元測試

```bash
pytest tests/
```

### 整合測試

```bash
python test_system.py
```

### 手動測試流程

1. 處理 demo_project 文件
2. 檢查生成的 obsidian_vault
3. 啟動查詢系統測試問答
4. 使用 vault_viewer 檢視結果

## 效能最佳化

### 1. 批次處理

對於大量文件，使用批次處理模式：

```python
processor.batch_size = 10  # 每次處理10個文件
processor.parallel = True   # 啟用平行處理
```

### 2. 快取機制

系統會自動快取 SLM 的分析結果，避免重複處理。

### 3. 增量更新

知識庫支援增量更新，只處理新增或修改的內容。

## 常見問題

### Q: API 請求過多導致限流？

A: 在 `config.json` 中調整請求間隔：

```json
{
  "request_delay": 1.0,
  "max_retries": 3
}
```

### Q: 生成的知識庫品質不理想？

A: 調整 Prompt 或增加人工審核步驟：

```python
processor.enable_review = True
processor.quality_threshold = 0.8
```

### Q: 如何處理特定領域的文件？

A: 自定義領域 Context：

```python
processor.domain_context = {
    "industry": "製造業",
    "standards": ["ISO 9001"],
    "terminology": {...}
}
```

## 部署建議

### 開發環境

```bash
python server.py  # 啟動開發伺服器
```

### 生產環境

1. 使用 gunicorn 或 uwsgi
2. 配置 Nginx 反向代理
3. 啟用 HTTPS
4. 設置日誌監控

### 靜態部署（僅檢視器）

```bash
cd vault_viewer
./deploy_static.sh

# 生成的靜態檔案可部署到 GitHub Pages 或任何靜態主機
```

## 擴展開發

### 添加新的文件格式支援

1. 在 `doc_to_rag_pipeline` 中添加解析器
2. 註冊到 `BatchProcessor`
3. 測試和驗證

### 整合其他 LLM

系統設計為 LLM 無關，可輕鬆切換：

```python
from your_llm_client import YourLLMClient

processor.llm_client = YourLLMClient()
```

### 自定義知識庫格式

除了 Obsidian，也支援輸出為：
- Notion
- Markdown with Frontmatter
- 自定義 JSON 格式

## 貢獻指南

歡迎貢獻！請：

1. Fork 專案
2. 創建 feature 分支
3. 提交 Pull Request
4. 確保測試通過
5. 更新文件

## 授權

MIT License - 歡迎自由使用和修改

---

**提示**: 本專案重點在於展示 SLM 在知識管理中的應用方法，適合作為學習和參考範例。

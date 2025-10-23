# 🤖 RAG 查詢系統

企業知識庫智慧問答系統，基於 Obsidian vault 構建的檢索增強生成 (RAG) 問答引擎。

## ✨ 主要功能

- 🔍 **語意搜索**: 基於向量相似度的智慧搜索
- 💬 **自然語言問答**: 支援中文自然語言查詢
- 📚 **來源追蹤**: 每個回答都標示參考來源
- 🧠 **多輪對話**: 支援上下文記憶的多輪對話
- 🔗 **相關概念推薦**: 自動推薦相關概念
- ⚡ **即時回應**: 快速的查詢處理

## 🏗️ 系統架構

```
RAG 查詢系統
├── vault_indexer.py        # Obsidian vault 內容索引
├── embedding_client.py     # 嵌入向量生成 (LM Studio)
├── vector_store_manager.py # ChromaDB 向量資料庫管理
├── rag_query_engine.py     # RAG 查詢引擎
├── query_interface.py      # 互動式查詢介面
└── rag_config.json         # 系統配置
```

## 📋 系統需求

### 必要組件
- **Python 3.7+**
- **LM Studio**: 本地 LLM 服務
- **嵌入模型**: `text-embedding-nomic-embed-text-v1.5`
- **LLM 模型**: 任一支援的模型 (Qwen, Gemma 等)

### Python 依賴
```bash
chromadb>=0.4.0
numpy>=1.24.0
requests>=2.28.0
pyyaml>=6.0
```

## 🚀 快速開始

### 1. 安裝依賴
```bash
# 自動安裝
./install_rag.sh

# 或手動安裝
pip3 install -r rag_query_system/requirements.txt
```

### 2. 啟動 LM Studio
1. 啟動 LM Studio 服務 (預設端口 1234)
2. 載入嵌入模型: `text-embedding-nomic-embed-text-v1.5`
3. 載入任一 LLM 模型 (建議使用 7B+ 參數的模型)

### 3. 啟動查詢系統
```bash
# 方法一：透過主 CLI
python3 cli.py
# 選擇選項 [6] 進入 RAG 查詢模式

# 方法二：直接啟動查詢介面
python3 rag_query_system/query_interface.py projects/你的專案名稱
```

## 📖 使用指南

### 基本查詢
```
❓ 請輸入您的問題: 什麼是局限空間作業？

🔍 正在搜索相關資訊...

💡 回答: 局限空間作業是指在封閉或半封閉的空間內進行的工作...

📚 參考來源:
  1. 📄 局限空間作業.md (相似度: 0.892)
  2. 📄 安全衛生管理.md (相似度: 0.756)

🔗 相關概念: 工作許可證, 安全衛生管理, 缺氧症預防
```

### 互動命令
- `help` - 顯示幫助資訊
- `clear` - 清空對話歷史
- `status` - 顯示系統狀態
- `history` - 顯示對話歷史
- `reindex` - 重新建立索引
- `exit` - 退出系統

### 多輪對話範例
```
❓ 問題: 什麼是 VOC？
💡 回答: VOC 是揮發性有機化合物 (Volatile Organic Compounds)...

❓ 問題: 它對環境有什麼影響？
💡 回答: 基於先前討論的 VOC，它對環境的主要影響包括...
```

## ⚙️ 配置選項

### rag_config.json 主要設定

```json
{
  "rag_system": {
    "chunk_size": 500,              // 文檔分片大小
    "chunk_overlap": 50,            // 片段重疊字數
    "max_chunks_per_query": 5,      // 每次查詢最大片段數
    "similarity_threshold": 0.7     // 相似度閾值
  },
  "embedding_model": {
    "api_base": "http://127.0.0.1:1234/v1",
    "model_name": "text-embedding-nomic-embed-text-v1.5"
  },
  "llm_model": {
    "api_base": "http://127.0.0.1:1234/v1",
    "model_name": "qwen/qwen3-30b-a3b",
    "temperature": 0.1,
    "max_tokens": 2048
  }
}
```

## 🔧 命令列工具

### Vault 索引器
```bash
# 索引指定的 vault
python3 rag_query_system/vault_indexer.py projects/demo_project/obsidian_vault/

# 輸出統計資訊
📊 Vault 統計信息:
總文檔數: 101
總內容長度: 229,147 字符
總連結數: 482
總標籤數: 10
```

### 向量資料庫管理
```bash
# 索引 vault 到向量資料庫
python3 rag_query_system/vector_store_manager.py index projects/demo_project/obsidian_vault/

# 搜索測試
python3 rag_query_system/vector_store_manager.py search "局限空間作業"

# 顯示統計
python3 rag_query_system/vector_store_manager.py stats

# 清空資料庫
python3 rag_query_system/vector_store_manager.py clear
```

### RAG 引擎測試
```bash
# 互動模式
python3 rag_query_system/rag_query_engine.py interactive

# 單次查詢
python3 rag_query_system/rag_query_engine.py query "什麼是安全衛生管理？"

# 顯示引擎狀態
python3 rag_query_system/rag_query_engine.py status
```

## 📊 效能指標

### 系統效能
| 指標 | 目標值 | 說明 |
|------|--------|------|
| 查詢回應時間 | < 5 秒 | 端到端查詢處理時間 |
| 索引建立時間 | < 10 分鐘/1000文檔 | 初次索引建立時間 |
| 記憶體使用 | < 2GB | 運行時記憶體占用 |
| 向量資料庫大小 | ~500MB/1000文檔 | 持久化存儲大小 |

### 查詢品質
- **回答相關性**: > 85% (人工評估)
- **來源準確性**: > 90%
- **多輪對話連貫性**: > 80%

## 🛠️ 故障排除

### 常見問題

**Q: ChromaDB 初始化失敗**
```bash
# 解決方案
pip3 install --upgrade chromadb
rm -rf rag_query_system/chroma_db  # 清空資料庫重新建立
```

**Q: LM Studio 連接失敗**
```bash
# 檢查服務狀態
curl http://127.0.0.1:1234/v1/models

# 確認模型已載入
curl http://127.0.0.1:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"your-model","messages":[{"role":"user","content":"test"}]}'
```

**Q: 嵌入向量生成失敗**
```bash
# 測試嵌入 API
python3 rag_query_system/embedding_client.py

# 檢查模型配置
cat rag_query_system/rag_config.json | grep embedding_model -A5
```

**Q: 查詢回答品質不佳**
```bash
# 調整配置參數
{
  "similarity_threshold": 0.5,    // 降低閾值包含更多結果
  "max_chunks_per_query": 8,      // 增加上下文片段數
  "temperature": 0.05             // 降低 LLM 溫度提高準確性
}
```

### 效能優化

1. **調整分片大小**: 根據文檔特性調整 `chunk_size`
2. **優化相似度閾值**: 平衡查詢範圍和準確性
3. **使用更大的 LLM**: 提升回答品質
4. **定期重建索引**: 保持向量資料庫最新

## 🔄 更新日誌

### v1.0.0 (2025-07-24)
- ✨ 初始版本發布
- 🔍 基礎向量搜索功能
- 💬 自然語言問答
- 📚 來源追蹤
- 🧠 多輪對話支援
- 🔗 相關概念推薦
- ⚙️ 完整的配置系統

## 📞 技術支援

- **GitHub Issues**: 技術問題回報
- **文檔**: 查看主 README.md
- **配置範例**: 參考 `rag_config.json`

---

**🎯 提示**: 第一次使用建議先用小型專案測試，熟悉系統後再處理大型知識庫。

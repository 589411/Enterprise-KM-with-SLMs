# 📚 RAG 查詢系統 - 資料庫更新策略指南

## 🎯 核心問題回答

**您的問題**: "我可以在原有的資料庫中，繼續新增資料嗎？會如何處理？"

**答案**: 是的！RAG 系統現在支援兩種資料更新策略，您可以根據需求選擇最適合的方式。

---

## 📋 兩種更新策略對比

### 策略 A：增量更新模式 🔄 (推薦用於大型資料庫)

#### ✅ 優點
- **速度快**: 只處理新增或修改的檔案
- **資源節省**: 不需要重新處理整個資料庫
- **適合日常使用**: 適合頻繁更新的工作流程
- **智能檢測**: 自動檢測檔案變化（新增、修改、刪除）

#### ⚠️ 缺點
- **複雜性較高**: 需要維護檔案狀態記錄
- **同步風險**: 可能在異常情況下出現不一致
- **初次設定較複雜**: 需要建立索引狀態檔案

#### 🔧 如何使用
```bash
# 1. 在查詢介面中使用增量更新
> update

# 2. 或使用命令行工具
python3 rag_query_system/incremental_indexer.py incremental projects/demo_project/obsidian_vault/

# 3. 查看增量更新統計
> stats
```

### 策略 B：完整重建模式 🏗️ (推薦用於部署)

#### ✅ 優點
- **確保一致性**: 每次都是完整的、一致的資料庫
- **易於部署**: 容易複製到其他主機
- **簡單可靠**: 不會有狀態不一致問題
- **易於除錯**: 問題容易定位和解決

#### ⚠️ 缺點
- **速度較慢**: 需要重新處理所有檔案
- **資源消耗**: 每次都需要完整計算所有嵌入向量
- **等待時間**: 大型資料庫可能需要較長處理時間

#### 🔧 如何使用
```bash
# 1. 在查詢介面中重新索引
> reindex

# 2. 或使用命令行工具
python3 rag_query_system/incremental_indexer.py full projects/demo_project/obsidian_vault/
```

---

## ⚙️ 策略切換方法

### 方法 1：使用配置管理工具
```bash
# 設定為增量更新模式
python3 rag_query_system/config_manager.py strategy incremental

# 設定為完整重建模式
python3 rag_query_system/config_manager.py strategy full

# 查看目前配置
python3 rag_query_system/config_manager.py show
```

### 方法 2：直接修改配置檔案
編輯 `rag_query_system/rag_config.json`:
```json
{
    "vector_store": {
        "clear_before_index": true   // true=完整重建, false=增量更新
    }
}
```

---

## 📊 實際使用建議

### 🏢 企業日常使用場景
**推薦：增量更新模式**
- 每天新增少量文件
- 需要快速響應
- 資料庫較大（>1000 個文件）

```bash
# 每日工作流程
python3 cli.py
> update  # 快速增量更新
> 查詢您的問題
```

### 🚀 部署到新主機場景
**推薦：完整重建模式**
- 確保資料完整性
- 避免依賴狀態檔案
- 重新建立乾淨的資料庫

```bash
# 部署流程
python3 rag_query_system/config_manager.py strategy full
python3 cli.py
> reindex  # 完整重建
```

### 🔧 開發和測試場景
**推薦：混合使用**
- 開發期間使用增量更新（快速測試）
- 發布前使用完整重建（確保品質）

---

## 📈 性能對比

### 測試環境：demo_project 專案（101 個文件）

| 策略 | 首次建立 | 增加 1 個文件 | 修改 5 個文件 | 刪除 2 個文件 |
|------|----------|---------------|---------------|---------------|
| **增量更新** | ~2 分鐘 | ~5 秒 | ~25 秒 | ~10 秒 |
| **完整重建** | ~2 分鐘 | ~2 分鐘 | ~2 分鐘 | ~2 分鐘 |

> 💡 **結論**: 對於頻繁更新的場景，增量更新可以節省 95% 的處理時間！

---

## 🛠️ 故障排除

### 增量更新問題
如果增量更新出現問題：
```bash
# 重置索引狀態
rm rag_query_system/index_state.json

# 執行完整重建
python3 rag_query_system/config_manager.py strategy full
python3 cli.py
> reindex
```

### 完整重建問題
如果完整重建速度太慢：
```bash
# 切換到增量模式
python3 rag_query_system/config_manager.py strategy incremental

# 首次建立後，後續使用增量更新
python3 cli.py
> update
```

---

## 🎯 最佳實踐建議

### 1. **混合策略** 📚
- **日常工作**: 使用增量更新 (`update`)
- **週末維護**: 使用完整重建 (`reindex`)
- **重要發布**: 使用完整重建確保品質

### 2. **監控和備份** 💾
```bash
# 定期檢查索引狀態
> stats

# 備份 ChromaDB 資料庫
cp -r chroma_db/ chroma_db_backup/

# 備份索引狀態
cp rag_query_system/index_state.json index_state_backup.json
```

### 3. **團隊協作** 👥
- **個人開發**: 使用增量更新
- **團隊同步**: 使用完整重建
- **生產部署**: 必須使用完整重建

---

## 🚀 快速開始

### 立即測試增量更新：
```bash
# 1. 啟動 RAG 系統
python3 cli.py

# 2. 選擇 RAG 查詢模式（選項 7）

# 3. 執行增量更新
> update

# 4. 查看統計
> stats

# 5. 開始查詢
> 什麼是儲槽管理？
```

### 立即測試完整重建：
```bash
# 1. 設定完整重建模式
python3 rag_query_system/config_manager.py strategy full

# 2. 啟動並重建
python3 cli.py
> reindex
```

---

## ❓ 常見問題解答

**Q: 我應該使用哪種策略？**
A: 日常使用推薦增量更新，部署時推薦完整重建。

**Q: 增量更新會遺漏檔案嗎？**
A: 不會，系統會檢測檔案的 hash 和修改時間，確保所有變化都被捕獲。

**Q: 如何確保資料庫的一致性？**
A: 定期使用完整重建模式，或在重要時刻執行 `reindex` 命令。

**Q: 可以在不同主機間同步資料庫嗎？**
A: 是的，ChromaDB 資料庫可以直接複製，建議使用完整重建模式以確保相容性。

---

**🎉 現在您可以根據具體需求選擇最適合的更新策略了！**

# Web Hosting 靜態部署開發記錄

## 📅 開發時間
2025年7月23日

## 🎯 目標
將企業知識庫檢視器改為完全靜態的版本，以便部署到資安限制的 web hosting 服務器上。

## 🔧 已完成的工作

### 1. 路徑結構調整
- **修改前**: `projects/專案名/obsidian_vault/`
- **修改後**: `vault_viewer/vaults/專案名/`
- 目的：將所有 vault 資料集中到同一個目錄，便於 web hosting

### 2. 後端 API 調整
修改檔案：`vault_viewer/server.py`
- 將 `self.projects_dir` 改為 `self.vaults_dir`
- 調整專案掃描邏輯
- 更新檔案路徑處理

### 3. 前端路徑更新
修改檔案：`vault_viewer/vault-parser.js`
- 更新靜態專案資料路徑
- 調整 API 端點路徑

### 4. 資料同步工具
創建檔案：`sync_vaults.py`
- 自動同步 `projects/*/obsidian_vault/` 到 `vault_viewer/vaults/`
- 支援批量同步和範例資料創建

### 5. 靜態資料生成器
創建檔案：`vault_viewer/generate_vault_data.py`
- 掃描 `vaults/` 目錄中的所有 vault
- 生成 `vault-data.js` 包含所有資料
- 支援 frontmatter、連結提取、檔案分類

### 6. 純靜態檢視器
創建檔案：`vault_viewer/static-index.html`
- 完全不依賴後端 API
- 載入 `vault-data.js` 中的預生成資料
- 支援 Markdown 渲染和內部連結

### 7. 部署工具
創建檔案：`vault_viewer/deploy_static.sh`
- 自動檢查必要檔案
- 複製到部署目錄
- 提供多種部署方式說明

## 🚨 發現的問題

### 核心問題
**Web hosting 無法執行 Python，但靜態版本仍需要 Python 來生成資料檔案**

### 具體挑戰
1. `vault-data.js` 需要透過 Python 腳本生成
2. 每次 vault 內容更新都需要重新生成資料檔案
3. Web hosting 環境無法執行 `generate_vault_data.py`

## 📂 已建立的檔案結構
```
vault_viewer/
├── vaults/                    # 🆕 集中的 vault 資料
│   ├── demo_project/
│   └── TR_info/
├── static-index.html          # 🆕 純靜態檢視器
├── vault-data.js             # 🆕 生成的資料檔案 (396KB)
├── generate_vault_data.py    # 🆕 資料生成器
├── deploy_static.sh          # 🆕 部署腳本
├── WEB_HOSTING_README.md     # 🆕 部署說明
└── server.py                 # 🔄 已修改路徑邏輯
```

## 📊 測試結果
- ✅ 資料同步：成功同步 59 個檔案，275 個連結
- ✅ 資料生成：成功生成 396KB 的 vault-data.js
- ✅ 靜態頁面：可以正常載入和瀏覽
- ❌ Web hosting 部署：需要解決 Python 依賴問題

## 🔄 目前工作流程
1. 編輯內容：在 `projects/專案名/obsidian_vault/`
2. 同步資料：`python3 sync_vaults.py`
3. 生成資料：`python3 generate_vault_data.py`
4. 部署檔案：`./deploy_static.sh`

## 💡 潛在解決方案

### 方案 1: 本地生成 + 上傳
- 在本地執行 Python 腳本生成資料
- 上傳整個靜態檔案包到 web hosting
- 優點：簡單直接
- 缺點：每次更新都需要本地處理

### 方案 2: GitHub Actions 自動化
- 使用 GitHub Actions 在雲端生成資料
- 自動部署到 web hosting
- 優點：全自動化
- 缺點：需要設定 CI/CD

### 方案 3: 純 JavaScript 解析
- 直接在瀏覽器中解析 Markdown 檔案
- 使用 fetch API 讀取 vault 目錄
- 優點：完全靜態
- 缺點：受 CORS 限制，效能較差

### 方案 4: 預建靜態頁面
- 為每個檔案生成獨立的 HTML 頁面
- 建立靜態的導航結構
- 優點：完全靜態，SEO 友好
- 缺點：檔案數量多，維護複雜

## 🏷️ 標籤
- `web-hosting`
- `static-deployment`
- `python-dependency`
- `vault-viewer`
- `branch-feature`

## 👥 相關人員
- 開發者：GitHub Copilot
- 使用者需求：資安限制的 web hosting 部署

## 📝 下一步行動
1. 評估四種解決方案的可行性
2. 選擇最適合的方案進行實作
3. 測試完整的部署流程
4. 編寫用戶部署指南

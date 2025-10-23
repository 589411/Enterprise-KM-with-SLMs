# 🌐 Web Hosting 部署指南

此專案已經修改為適合 web hosting 部署的結構。所有 vault 資料現在集中在 `vault_viewer/vaults/` 目錄下。

## 📁 新的目錄結構

```
vault_viewer/
├── vaults/                    # 🆕 集中的 vault 資料目錄
│   ├── demo_project/         # 專案 vault
│   │   ├── 00-索引/
│   │   ├── 01-概念/
│   │   ├── 02-重點整理/
│   │   └── 03-原始文件/
│   └── TR_info/              # 另一個專案 vault
├── index.html
├── app.js
├── vault-parser.js
├── server.py
└── start.sh
```

## 🚀 部署步驟

### 1. 同步 Vault 資料

```bash
# 將現有專案的 vault 同步到 web hosting 目錄
python3 sync_vaults.py

# 或創建範例資料用於測試
python3 sync_vaults.py --create-sample
```

### 2. 本地測試

```bash
# 啟動本地服務器
cd vault_viewer
./start.sh

# 或使用 Python 直接啟動
python3 server.py
```

### 3. 部署到 Web Hosting

將整個 `vault_viewer/` 目錄上傳到您的 web hosting 服務：

```bash
# 範例：使用 rsync 部署
rsync -av vault_viewer/ user@yourserver.com:/path/to/webroot/

# 範例：使用 FTP/SFTP
# 將 vault_viewer/ 目錄內容上傳到網站根目錄
```

### 4. 靜態部署（推薦）

如果您使用靜態 hosting（如 GitHub Pages、Netlify 等）：

```bash
# 1. 生成靜態資料
python3 generate_static_data.py vault_viewer/vaults/demo_project

# 2. 部署 vault_viewer_static/ 目錄
# 這個目錄包含所有需要的靜態檔案
```

## 🔧 配置說明

### 路徑變更
- **之前**: `projects/專案名/obsidian_vault/`
- **現在**: `vault_viewer/vaults/專案名/`

### API 端點
- `GET /api/projects` - 取得專案列表
- `GET /api/vault/{project_name}` - 取得專案 vault 結構
- `GET /api/file/{project_name}/{file_path}` - 取得檔案內容

## 📋 注意事項

1. **資料同步**: 每次更新專案 vault 後，需要執行 `python3 sync_vaults.py` 來同步資料

2. **權限設定**: 確保 web server 有讀取 `vaults/` 目錄的權限

3. **檔案大小**: 注意 vault 中的檔案大小，過大的檔案可能影響載入速度

4. **瀏覽器相容性**: 支援現代瀏覽器（Chrome、Firefox、Safari、Edge）

## 🔄 開發工作流程

1. **編輯內容**: 在 `projects/專案名/obsidian_vault/` 中編輯
2. **同步資料**: 執行 `python3 sync_vaults.py`
3. **測試**: 在本地測試 vault viewer
4. **部署**: 上傳到 web hosting

## 🆘 故障排除

### 專案不顯示
- 檢查 `vault_viewer/vaults/` 目錄是否存在
- 確認專案目錄包含 `.md` 檔案
- 執行 `python3 sync_vaults.py` 重新同步

### 檔案載入失敗
- 檢查檔案路徑是否正確
- 確認檔案編碼為 UTF-8
- 檢查檔案權限

### API 錯誤
- 確認 server.py 正常運行
- 檢查瀏覽器開發者工具中的錯誤訊息
- 確認 CORS 設定（如果需要）

## 📞 技術支援

如果遇到問題，請檢查：
1. 瀏覽器開發者工具的 Console
2. server.py 的錯誤輸出
3. 檔案和目錄權限
4. 網路連接和 CORS 政策（跨域部署時）

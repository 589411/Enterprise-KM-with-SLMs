# 企業知識庫檢視器 - 靜態版本

這是一個完全靜態的企業知識庫檢視器，**無需 Python 或任何後端服務**，可以直接部署到任何 web hosting 服務上。

## ✨ 主要特色

- 🚀 **完全靜態**：無需 Python、Node.js 或任何伺服器
- 📱 **響應式設計**：支援手機、平板、桌面
- 🔍 **快速搜尋**：即時搜尋所有內容
- 📊 **知識圖譜**：D3.js 力導向圖展示關聯
- 🌙 **主題切換**：明暗主題自動適應
- ⌨️ **快捷鍵**：鍵盤快速操作

## 📁 檔案結構

```
vault_viewer_static/
├── index.html              # 主要網頁檔案
├── styles.css              # 完整樣式系統
├── data.js                 # 數據檔案 (您需要修改這個)
├── static-app.js           # 主應用程式
├── static-vault-parser.js  # 靜態數據解析器
├── graph-renderer.js       # D3.js 圖形渲染
└── README.md              # 本說明文件
```

## 🚀 快速開始

### 1. 準備部署檔案
將整個 `vault_viewer_static` 資料夾上傳到您的 web hosting 服務。

### 2. 更新數據內容
編輯 `data.js` 檔案，替換範例數據為您的實際內容：

```javascript
window.VAULT_DATA = {
    project: {
        name: "您的專案名稱",
        description: "專案描述",
        lastUpdated: "2025-07-23"
    },
    files: [
        {
            id: "file1",
            name: "檔案名稱.md",
            path: "目錄/檔案名稱.md",
            type: "markdown",
            content: "檔案內容...",
            // ...
        }
        // 更多檔案...
    ],
    links: [
        { source: "file1", target: "file2", type: "reference" }
        // ...
    ]
};
```

### 3. 測試本地
```bash
# 方法 1：使用 Python (如果可用)
python3 -m http.server 8080

# 方法 2：使用 Node.js (如果可用)
npx serve .

# 方法 3：直接用瀏覽器開啟 index.html
open index.html
```

## 🌐 部署選項

### GitHub Pages (免費)
1. 將檔案提交到 GitHub repository
2. 在 Settings > Pages 啟用 GitHub Pages
3. 選擇 source branch (通常是 main)
4. 訪問 `https://username.github.io/repository-name`

### Netlify (免費)
1. 將資料夾拖拽到 [Netlify Drop](https://app.netlify.com/drop)
2. 或連接 GitHub repository 自動部署
3. 獲得自動生成的 URL

### Vercel (免費)
1. 安裝 Vercel CLI: `npm i -g vercel`
2. 在專案目錄執行: `vercel`
3. 跟隨指示完成部署

### 企業內網
1. 將檔案複製到內網 web 伺服器
2. 確保伺服器支援靜態檔案
3. 透過內網 URL 存取

## 🛠️ 自定義指南

### 更新內容
1. **修改數據**：編輯 `data.js` 中的 `VAULT_DATA` 物件
2. **新增檔案**：在 `files` 陣列中加入新項目
3. **建立連結**：在 `links` 陣列中定義關聯
4. **更新搜尋**：在 `SEARCH_INDEX` 中加入關鍵字

### 自定義樣式
編輯 `styles.css` 檔案：
```css
:root {
    --primary-color: #your-color;
    --background-color: #your-bg;
    /* 更多 CSS 變數... */
}
```

### 擴展功能
- 修改 `static-app.js` 新增功能
- 在 `static-vault-parser.js` 中自定義數據處理
- 調整 `graph-renderer.js` 改變圖形顯示

## 📊 範例數據結構

`data.js` 檔案包含完整的範例數據，包括：
- 歡迎頁面
- 知識管理概念
- 企業學習內容
- 資訊管理說明
- 數位轉型指南
- 實施指南

您可以：
1. 直接修改這些範例內容
2. 替換為您自己的數據
3. 保持相同的數據結構

## 🔧 進階配置

### 自動生成數據
如果您有大量 Markdown 檔案，可以編寫腳本自動生成 `data.js`：

```python
# 範例 Python 腳本生成 data.js
import json
import os
from pathlib import Path

def generate_static_data(vault_path):
    # 掃描檔案並生成 VAULT_DATA 結構
    # 輸出到 data.js
    pass
```

### 整合搜尋引擎
為了更好的 SEO，可以：
1. 在 `index.html` 中加入 meta tags
2. 使用結構化數據標記
3. 生成 sitemap.xml

### 效能優化
- 壓縮 CSS 和 JavaScript
- 使用 CDN 載入外部函式庫
- 啟用瀏覽器快取

## 🆘 常見問題

**Q: 如何更新內容？**
A: 編輯 `data.js` 檔案，重新部署即可。

**Q: 支援多少檔案？**
A: 理論上無限制，但建議單一檔案不超過 10MB，總數不超過 1000 個以確保效能。

**Q: 可以加入圖片嗎？**
A: 可以，將圖片放在同一目錄，在 Markdown 中使用相對路徑引用。

**Q: 如何備份？**
A: 整個資料夾就是完整備份，建議使用 Git 版本控制。

## 📝 授權

本專案為企業內部使用，請根據您組織的政策使用。

## 🤝 技術支援

如需協助，請聯繫 IT 部門或專案負責人。

---

**🎯 現在您可以在任何支援靜態檔案的環境中部署企業知識庫了！**

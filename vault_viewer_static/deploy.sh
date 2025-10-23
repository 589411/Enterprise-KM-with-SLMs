#!/bin/bash
# 企業知識庫檢視器 - 靜態版本部署腳本

echo "🚀 企業知識庫檢視器 - 靜態版本"
echo "=================================="

# 檢查目前目錄
if [ ! -f "index.html" ]; then
    echo "❌ 錯誤：請在 vault_viewer_static 目錄中執行此腳本"
    exit 1
fi

echo "✅ 檢測到靜態檔案"

# 檢查必要檔案
required_files=("index.html" "styles.css" "data.js" "static-app.js" "static-vault-parser.js" "graph-renderer.js")
missing_files=()

for file in "${required_files[@]}"; do
    if [ ! -f "$file" ]; then
        missing_files+=("$file")
    fi
done

if [ ${#missing_files[@]} -ne 0 ]; then
    echo "❌ 缺少必要檔案："
    printf '%s\n' "${missing_files[@]}"
    exit 1
fi

echo "✅ 所有必要檔案都存在"

# 檢查數據檔案
if grep -q "企業知識庫範例" data.js; then
    echo "⚠️  警告：您仍在使用範例數據"
    echo "   請編輯 data.js 更新為您的實際內容"
fi

# 顯示檔案大小
echo ""
echo "📊 檔案資訊："
for file in "${required_files[@]}"; do
    size=$(du -h "$file" | cut -f1)
    echo "   $file: $size"
done

# 計算總大小
total_size=$(du -hs . | cut -f1)
echo "   總大小: $total_size"

echo ""
echo "🌐 部署選項："
echo "1. GitHub Pages:"
echo "   - 提交到 GitHub repository"
echo "   - 在 Settings > Pages 啟用"
echo ""
echo "2. Netlify:"
echo "   - 拖拽整個資料夾到 netlify.com/drop"
echo "   - 或連接 GitHub 自動部署"
echo ""
echo "3. 企業內網:"
echo "   - 複製到內網 web 伺服器"
echo "   - 確保支援靜態檔案"

# 提供本地測試選項
echo ""
echo "🧪 本地測試："
echo "選擇測試方法："
echo "[1] Python HTTP Server (推薦)"
echo "[2] 直接開啟瀏覽器"
echo "[q] 退出"

read -p "> " choice

case $choice in
    1)
        echo "🚀 啟動 Python HTTP Server..."
        echo "📍 網址: http://localhost:8080"
        echo "🔄 瀏覽器將自動開啟"
        echo ""
        echo "按 Ctrl+C 停止服務器"
        echo "========================"
        
        # 嘗試開啟瀏覽器
        if command -v open &> /dev/null; then
            open http://localhost:8080 &
        elif command -v xdg-open &> /dev/null; then
            xdg-open http://localhost:8080 &
        fi
        
        # 啟動 Python 服務器
        if command -v python3 &> /dev/null; then
            python3 -m http.server 8080
        elif command -v python &> /dev/null; then
            python -m http.server 8080
        else
            echo "❌ 錯誤：未找到 Python"
            echo "請手動開啟 index.html 或安裝 Python"
        fi
        ;;
    2)
        echo "🌐 開啟瀏覽器..."
        if command -v open &> /dev/null; then
            open index.html
        elif command -v xdg-open &> /dev/null; then
            xdg-open index.html
        else
            echo "請手動開啟 index.html"
        fi
        ;;
    q)
        echo "再見！"
        ;;
    *)
        echo "無效選擇"
        ;;
esac

echo ""
echo "📚 更多說明請參考 README.md"
echo "✨ 部署腳本執行完成"

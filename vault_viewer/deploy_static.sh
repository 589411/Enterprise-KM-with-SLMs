#!/bin/bash

# 靜態 Vault 檢視器部署腳本
echo "🚀 企業知識庫檢視器 - 靜態部署"
echo "======================================"

# 檢查必要檔案
echo "📋 檢查必要檔案..."
required_files=("static-index.html" "vault-data.js" "vaults")
missing_files=()

for file in "${required_files[@]}"; do
    if [[ ! -e "$file" ]]; then
        missing_files+=("$file")
    fi
done

if [[ ${#missing_files[@]} -gt 0 ]]; then
    echo "❌ 缺少必要檔案/目錄:"
    printf '   - %s\n' "${missing_files[@]}"
    echo ""
    echo "解決方法:"
    echo "1. 執行 python3 sync_vaults.py 同步 vault 資料"
    echo "2. 執行 python3 generate_vault_data.py 生成靜態資料"
    exit 1
fi

echo "✅ 所有必要檔案都存在"

# 檢查資料是否最新
echo ""
echo "📊 檢查資料狀態..."

# 統計 vault 資料
vault_count=$(find vaults -name "*.md" | wc -l | tr -d ' ')
echo "   - Vault 中的 .md 檔案: $vault_count 個"

# 檢查 vault-data.js 是否存在且不為空
if [[ -s "vault-data.js" ]]; then
    js_size=$(wc -c < vault-data.js | tr -d ' ')
    echo "   - vault-data.js 大小: $js_size bytes"
else
    echo "❌ vault-data.js 檔案為空或不存在"
    echo "請執行: python3 generate_vault_data.py"
    exit 1
fi

# 創建部署目錄
echo ""
echo "📁 準備部署檔案..."
deploy_dir="deploy_static"
rm -rf "$deploy_dir"
mkdir -p "$deploy_dir"

# 複製必要檔案
cp static-index.html "$deploy_dir/index.html"
cp vault-data.js "$deploy_dir/"
cp -r vaults "$deploy_dir/"

echo "✅ 檔案已複製到 $deploy_dir/"

# 顯示部署資訊
echo ""
echo "🎉 靜態檔案準備完成！"
echo ""
echo "📋 部署目錄結構:"
echo "   $deploy_dir/"
echo "   ├── index.html      (主頁面)"
echo "   ├── vault-data.js   (資料檔案)"
echo "   └── vaults/         (vault 目錄)"

# 統計檔案
total_files=$(find "$deploy_dir" -type f | wc -l | tr -d ' ')
total_size=$(du -sh "$deploy_dir" | cut -f1)
echo "   總檔案數: $total_files"
echo "   總大小: $total_size"

echo ""
echo "🌐 部署方式:"
echo ""
echo "方式 1: 上傳到 Web Hosting"
echo "   將 $deploy_dir/ 目錄中的所有檔案上傳到您的網站根目錄"
echo ""
echo "方式 2: 本地測試"
echo "   cd $deploy_dir && python3 -m http.server 8080"
echo "   然後在瀏覽器中訪問: http://localhost:8080"
echo ""
echo "方式 3: 使用 rsync 部署"
echo "   rsync -av $deploy_dir/ user@yourserver.com:/path/to/webroot/"
echo ""

# 詢問是否啟動本地測試
read -p "是否現在啟動本地測試服務器? (y/N): " start_server

if [[ $start_server =~ ^[Yy]$ ]]; then
    echo ""
    echo "🚀 啟動本地測試服務器..."
    cd "$deploy_dir"
    echo "📍 訪問地址: http://localhost:8080"
    echo "按 Ctrl+C 停止服務器"
    echo "------------------------"
    python3 -m http.server 8080
fi

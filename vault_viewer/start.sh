#!/bin/bash

# Vault Viewer 啟動腳本

echo "🏢 企業知識庫 Vault 檢視器"
echo "==============================="

# 檢查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 需要安裝 Python 3"
    exit 1
fi

# 檢查必要檔案
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
REQUIRED_FILES=("index.html" "styles.css" "app.js" "vault-parser.js" "graph-renderer.js" "server.py")

for file in "${REQUIRED_FILES[@]}"; do
    if [[ ! -f "$SCRIPT_DIR/$file" ]]; then
        echo "❌ 缺少必要檔案: $file"
        exit 1
    fi
done

# 檢查 vaults 目錄
if [[ ! -d "$SCRIPT_DIR/vaults" ]]; then
    echo "⚠️  vaults 目錄不存在，將創建範例專案"
    mkdir -p "$SCRIPT_DIR/vaults/demo_project"
fi

echo "✅ 環境檢查完成"
echo ""

# 設置權限
chmod +x "$SCRIPT_DIR/server.py"

# 啟動服務器
cd "$SCRIPT_DIR"
python3 server.py "$@"

#!/bin/bash

# ====================================================================
#            企業知識庫 Obsidian 轉換系統 - 啟動腳本
#
# 使用方法:
# 1. 首次使用: 開啟終端機，執行 `chmod +x start.sh` 給予執行權限。
# 2. 啟動程式: 執行 `./start.sh`
# ====================================================================

# --- 彩色輸出設定 ---
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# --- 歡迎訊息 ---
clear
echo -e "${BLUE}=================================================${NC}"
echo -e "${GREEN}   歡迎使用企業知識庫 Obsidian 轉換系統！${NC}"
echo -e "${BLUE}=================================================${NC}"
echo ""

# --- 檢查 Python ---
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}錯誤：找不到 Python 3！${NC}"
    echo "請安裝 Python 3.9 或更新版本。"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo -e "${GREEN}✅ Python 版本: ${PYTHON_VERSION}${NC}"

# --- 檢查必要目錄 ---
if [ ! -d "../projects" ]; then
    echo "建立 projects 目錄..."
    mkdir -p ../projects
fi

# --- 檢查配置文件 ---
if [ ! -f "config.json" ]; then
    echo -e "${RED}錯誤：找不到 config.json！${NC}"
    echo "請確保配置文件存在。"
    exit 1
fi

echo -e "${GREEN}✅ 配置文件檢查完成${NC}"

# --- 檢查虛擬環境 ---
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}初次使用：正在建立虛擬環境...${NC}"
    python3 -m venv venv
    source venv/bin/activate
    
    if [ -f "requirements.txt" ]; then
        echo "安裝相依套件..."
        pip install -r requirements.txt
    else
        echo "安裝基本相依套件..."
        pip install requests python-docx PyMuPDF beautifulsoup4 openpyxl
    fi
    echo -e "${GREEN}✅ 虛擬環境建立完成${NC}"
else
    echo -e "${GREEN}✅ 虛擬環境已存在${NC}"
fi

# --- 啟動虛擬環境 ---
echo "正在啟動虛擬環境..."
source venv/bin/activate

# --- 檢查 LM Studio 連線 ---
echo "檢查 LM Studio 連線..."
if curl -s "http://127.0.0.1:1234/v1/models" > /dev/null 2>&1; then
    echo -e "${GREEN}✅ LM Studio 連線正常${NC}"
else
    echo -e "${YELLOW}⚠️  警告：無法連接到 LM Studio${NC}"
    echo "請確保："
    echo "1. LM Studio 已啟動"
    echo "2. 載入了適當的模型"
    echo "3. 服務運行在 http://127.0.0.1:1234"
    echo ""
    read -p "是否繼續？(y/N): " continue_choice
    if [[ ! $continue_choice =~ ^[Yy]$ ]]; then
        echo "程式已取消。"
        exit 1
    fi
fi

echo ""
echo -e "${BLUE}=================================================${NC}"
echo -e "${GREEN}   系統準備就緒！啟動主程式...${NC}"
echo -e "${BLUE}=================================================${NC}"
sleep 2

# --- 執行主 CLI 腳本 ---
python3 ../cli.py

# 停用虛擬環境
deactivate

echo ""
echo -e "${GREEN}感謝使用企業知識庫系統！${NC}"
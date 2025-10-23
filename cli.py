import os
from pathlib import Path
import sys

# Add the doc_to_rag_pipeline directory to the Python path
sys.path.append(str(Path(__file__).parent / "doc_to_rag_pipeline"))

from doc_to_rag_pipeline.main import (
    process_documents_for_obsidian,
    select_project,
    load_config,
    select_model
)

# Import review_tool with error handling
try:
    from doc_to_rag_pipeline.review_tool import main as review_tool_main
except ImportError:
    def review_tool_main():
        print("審核工具尚未實現。")
        return

# 輔助功能導入
def keyword_review_workflow():
    """關鍵字審核工作流程"""
    print("🔖 關鍵字審核功能開發中...")
    return

def refinery_keyword_evaluation_workflow(model_config):
    """工業設施關鍵字品質評估工作流程"""
    print("🏭 工業設施關鍵字評估功能開發中...")
    return

def enterprise_knowledge_refinery_workflow(model_config):
    """企業知識精煉器工作流程"""
    print("🧠 企業知識精煉功能開發中...")
    return

def run_knowledge_base_inspection(project_path):
    """知識庫內容檢查"""
    print("🔍 知識庫品質檢查功能開發中...")
    return

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_system_instruction():
    """Allows the user to input a custom system instruction."""
    clear_screen()
    print("--- 設定 System Instruction ---")
    print("請輸入您想使用的 System Instruction。")
    print("留白以使用各功能的預設值。")
    instruction = input("> ")
    return instruction if instruction.strip() else None

def display_main_menu():
    clear_screen()
    print("🏢 企業知識庫管理工具")
    print("=" * 50)
    print("請選擇功能模組：")
    print()
    print("📁 [1] 文檔處理中心")
    print("      一站式文檔轉知識庫解決方案")
    print("      • 基本模式：Obsidian 筆記轉換")
    print("      • 智慧模式：深度分析 + 向量化")
    print("      • QA 模式：自動問答對生成")
    print()
    print("🔍 [2] 知識庫管理中心") 
    print("      知識庫瀏覽、搜索和問答")
    print("      • 網頁瀏覽器：圖形化知識庫瀏覽")
    print("      • 智慧問答：RAG 語意搜索問答")
    print("      • 品質檢查：SLM 內容驗證")
    print()
    print("📋 [3] 品質審核中心")
    print("      全面的品質控制和審核")
    print("      • 文檔審核：人工內容審核")
    print("      • 關鍵字審核：卡片式品質控制")
    print("      • 專業評估：領域相關性評估")
    print()
    print("🧠 [4] 企業知識精煉器")
    print("      迭代式企業知識萃取和優化")
    print("      • 快速概念測試 • 知識庫自我強化")
    print()
    print("⚙️ [5] 系統管理中心")
    print("      專案、資料庫和配置管理")
    print()
    print("   [q] 退出程式")

# Placeholder functions for future development
def start_vault_viewer():
    """啟動 Vault 檢視器"""
    import subprocess
    import sys
    from pathlib import Path
    
    clear_screen()
    print("🌐 啟動 Vault 檢視器")
    print("="*40)
    
    # 檢查 vault_viewer 目錄是否存在
    vault_viewer_path = Path(__file__).parent / "vault_viewer"
    if not vault_viewer_path.exists():
        print("❌ Vault 檢視器未安裝")
        print("請確認 vault_viewer 目錄存在")
        return
    
    # 檢查必要文件
    required_files = ["server.py", "start.sh", "index.html"]
    missing_files = [f for f in required_files if not (vault_viewer_path / f).exists()]
    
    if missing_files:
        print(f"❌ 缺少必要文件: {', '.join(missing_files)}")
        return
    
    try:
        print("🚀 正在啟動 Vault 檢視器...")
        print("📍 默認地址: http://localhost:8080")
        print("🔄 瀏覽器將自動開啟")
        print("\n按 Ctrl+C 停止服務器")
        print("-" * 40)
        
        # 使用 start.sh 腳本啟動
        start_script = vault_viewer_path / "start.sh"
        subprocess.run([str(start_script)], cwd=str(vault_viewer_path))
        
    except KeyboardInterrupt:
        print("\n🛑 Vault 檢視器已停止")
    except Exception as e:
        print(f"❌ 啟動失敗: {e}")
        print("\n嘗試手動啟動:")
        print(f"cd {vault_viewer_path}")
        print("python3 server.py")

def process_documents_for_rag_ingestion(project_path):
    """Placeholder for RAG ingestion functionality."""
    print("RAG 直接嵌入功能開發中...")
    print("請使用 Obsidian 處理功能作為替代方案。")

def process_documents_for_qa_workflow(project_path):
    """Placeholder for QA workflow functionality."""
    print("QA 生成功能開發中...")
    print("請使用 Obsidian 處理功能作為替代方案。")

def run_rag_query_mode(project_path):
    """啟動 RAG 查詢模式"""
    try:
        # 檢查專案路徑
        if not os.path.exists(project_path):
            print(f"❌ 專案路徑不存在: {project_path}")
            return
        
        # 檢查 obsidian_vault 是否存在
        vault_path = os.path.join(project_path, "obsidian_vault")
        if not os.path.exists(vault_path):
            print(f"❌ 找不到 Obsidian vault: {vault_path}")
            print("請先使用選項 [1] 處理文件以生成 Obsidian 知識庫")
            return
        
        # 導入 RAG 查詢介面
        sys.path.append(str(Path(__file__).parent / "rag_query_system"))
        
        try:
            from rag_query_system.query_interface import RAGQueryInterface
            
            # 啟動查詢介面
            interface = RAGQueryInterface(project_path)
            interface.start_interactive_mode()
            
        except ImportError as e:
            print(f"❌ 無法導入 RAG 查詢模組: {e}")
            print("請確保已安裝所需的依賴套件:")
            print("  pip install -r rag_query_system/requirements.txt")
        except Exception as e:
            print(f"❌ RAG 查詢模式啟動失敗: {e}")
    
    except Exception as e:
        print(f"❌ RAG 查詢模式出錯: {e}")

def detailed_reading_workflow(project_path):
    """Placeholder for detailed reading functionality."""
    print("自動細讀功能開發中...")

def data_conversion_workflow():
    """資料轉換成微調格式工作流程"""
    try:
        # 直接執行資料轉換器模組
        import subprocess
        import sys
        result = subprocess.run([sys.executable, "data_converter.py"], 
                              cwd=str(Path(__file__).parent),
                              capture_output=False)
        if result.returncode != 0:
            print(f"❌ 資料轉換過程中出現錯誤 (返回碼: {result.returncode})")
    except Exception as e:
        print(f"❌ 資料轉換失敗: {e}")

# ===== 子選單系統實現 =====

def show_document_processing_menu(model_config, system_instruction):
    """📁 文檔處理中心"""
    while True:
        clear_screen()
        print("📁 文檔處理中心")
        print("=" * 50)
        print("請選擇處理模式：")
        print()
        print("[1] 基本模式：Obsidian 筆記轉換")
        print("    • 標準文檔轉 Obsidian 格式")
        print("    • 自動建立連結和索引")
        print()
        print("[2] 智慧模式：深度分析 + 向量化")
        print("    • RAG 直接嵌入處理")
        print("    • 向量資料庫建置")
        print()
        print("[3] QA 模式：自動問答對生成")
        print("    • 智慧問答對生成")
        print("    • 訓練資料準備")
        print()
        print("[4] 🤖 微調資料轉換")
        print("    • 將知識庫轉換為微調格式")
        print("    • 支援 Gemma3/通用對話格式")
        print("    • 適用於 Google Colab 微調")
        print()
        print("[b] 返回主選單")
        
        sub_choice = input("\n> ").lower()
        
        if sub_choice == '1':
            project_path = select_project()
            if project_path:
                process_documents_for_obsidian(project_path, model_config, system_instruction)
            input("\nObsidian 筆記生成流程已結束。按 Enter 鍵繼續...")
        elif sub_choice == '2':
            project_path = select_project()
            if project_path:
                process_documents_for_rag_ingestion(project_path)
            input("\nRAG 處理流程已結束。按 Enter 鍵繼續...")
        elif sub_choice == '3':
            project_path = select_project()
            if project_path:
                process_documents_for_qa_workflow(project_path)
            input("\nQA 生成流程已結束。按 Enter 鍵繼續...")
        elif sub_choice == '4':
            data_conversion_workflow()
            input("\n資料轉換已完成。按 Enter 鍵繼續...")
        elif sub_choice == 'b':
            break
        else:
            print("無效的選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

def show_knowledge_base_menu():
    """🔍 知識庫管理中心"""
    while True:
        clear_screen()
        print("🔍 知識庫管理中心")
        print("=" * 50)
        print("請選擇管理功能：")
        print()
        print("[1] 網頁瀏覽器：圖形化知識庫瀏覽")
        print("    • 互動式知識圖譜")
        print("    • 視覺化檔案關聯")
        print()
        print("[2] 智慧問答：RAG 語意搜索問答")
        print("    • 向量語意搜尋")
        print("    • 上下文感知回答")
        print()
        print("[3] 品質檢查：SLM 內容驗證")
        print("    • 自動內容品質評估")
        print("    • 知識庫健康檢查")
        print()
        print("[b] 返回主選單")
        
        sub_choice = input("\n> ").lower()
        
        if sub_choice == '1':
            start_vault_viewer()
            input("\nVault 檢視器已關閉。按 Enter 鍵繼續...")
        elif sub_choice == '2':
            project_path = select_project()
            if project_path:
                run_rag_query_mode(project_path)
            input("\nRAG 查詢模式已結束。按 Enter 鍵繼續...")
        elif sub_choice == '3':
            project_path = select_project()
            if project_path:
                run_knowledge_base_inspection(project_path)
            input("\n品質檢查已完成。按 Enter 鍵繼續...")
        elif sub_choice == 'b':
            break
        else:
            print("無效的選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

def show_quality_control_menu():
    """📋 品質審核中心"""
    while True:
        clear_screen()
        print("📋 品質審核中心")
        print("=" * 50)
        print("請選擇審核功能：")
        print()
        print("[1] 文檔審核：人工內容審核")
        print("    • 互動式審核介面")
        print("    • 批次審核作業")
        print()
        print("[2] 關鍵字審核：卡片式品質控制")
        print("    • 關鍵字品質評估")
        print("    • 快速審核工作流")
        print()
        print("[3] 專業評估：領域相關性評估")
        print("    • 工業設施知識評估")
        print("    • 專業準確性檢查")
        print()
        print("[b] 返回主選單")
        
        sub_choice = input("\n> ").lower()
        
        if sub_choice == '1':
            review_tool_main()
            input("\n文檔審核已完成。按 Enter 鍵繼續...")
        elif sub_choice == '2':
            keyword_review_workflow()
            input("\n關鍵字審核已完成。按 Enter 鍵繼續...")
        elif sub_choice == '3':
            # 讀取配置以傳遞model_config
            config = load_config()
            model_config = select_model(config)
            if model_config:
                refinery_keyword_evaluation_workflow(model_config)
            input("\n專業評估已完成。按 Enter 鍵繼續...")
        elif sub_choice == 'b':
            break
        else:
            print("無效的選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

def show_system_management_menu():
    """⚙️ 系統管理中心"""
    while True:
        clear_screen()
        print("⚙️ 系統管理中心")
        print("=" * 50)
        print("請選擇管理功能：")
        print()
        print("[1] 專案管理")
        print("    • 專案建立與配置")
        print("    • 專案結構管理")
        print()
        print("[2] 資料庫管理")
        print("    • 向量資料庫維護")
        print("    • 索引重建與優化")
        print()
        print("[3] 配置管理")
        print("    • 模型配置設定")
        print("    • 系統參數調整")
        print()
        print("[4] 系統診斷")
        print("    • 系統健康檢查")
        print("    • 相依性驗證")
        print()
        print("[b] 返回主選單")
        
        sub_choice = input("\n> ").lower()
        
        if sub_choice == '1':
            print("專案管理功能開發中...")
            input("按 Enter 鍵繼續...")
        elif sub_choice == '2':
            print("資料庫管理功能開發中...")
            input("按 Enter 鍵繼續...")
        elif sub_choice == '3':
            print("配置管理功能開發中...")
            input("按 Enter 鍵繼續...")
        elif sub_choice == '4':
            # 調用系統測試功能
            import subprocess
            try:
                subprocess.run([sys.executable, "test_system.py"], cwd=str(Path(__file__).parent))
            except Exception as e:
                print(f"系統診斷失敗: {e}")
            input("按 Enter 鍵繼續...")
        elif sub_choice == 'b':
            break
        else:
            print("無效的選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

def main():
    config = load_config()
    model_config = select_model(config)
    if not model_config:
        return

    system_instruction = get_system_instruction()

    while True:
        display_main_menu()
        choice = input("\n> ").lower()

        if choice == '1':
            # 📁 文檔處理中心
            show_document_processing_menu(model_config, system_instruction)
        elif choice == '2':
            # 🔍 知識庫管理中心
            show_knowledge_base_menu()
        elif choice == '3':
            # 📋 品質審核中心
            show_quality_control_menu()
        elif choice == '4':
            # 🧠 企業知識精煉器
            enterprise_knowledge_refinery_workflow(model_config)
            input("\n企業知識精煉流程已結束。按 Enter 鍵返回主選單...")
        elif choice == '5':
            # ⚙️ 系統管理中心
            show_system_management_menu()
        elif choice == 'q':
            print("程式已退出。")
            break
        else:
            print("無效的選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

if __name__ == "__main__":
    main()

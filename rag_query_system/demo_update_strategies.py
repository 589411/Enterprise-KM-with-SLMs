#!/usr/bin/env python3
"""
RAG 系統更新策略演示腳本
"""

import os
import sys
import time
from pathlib import Path

# 添加 rag_query_system 到 Python 路徑
sys.path.append(str(Path(__file__).parent))

from incremental_indexer import IncrementalIndexer
from config_manager import RAGConfigManager


def demo_incremental_vs_full():
    """演示增量更新 vs 完整重建的差異"""
    
    print("🚀 RAG 系統更新策略演示")
    print("=" * 50)
    
    # 初始化
    config_manager = RAGConfigManager()
    indexer = IncrementalIndexer()
    
    # 測試專案路徑
    test_vault = "projects/demo_project/obsidian_vault"
    
    if not os.path.exists(test_vault):
        print(f"❌ 測試 vault 不存在: {test_vault}")
        return
    
    print(f"📁 測試 Vault: {test_vault}")
    print()
    
    # 1. 演示完整重建模式
    print("🏗️  完整重建模式演示")
    print("-" * 30)
    
    # 設定為完整重建模式
    config_manager.set_index_strategy('full')
    
    print("⏱️  開始完整重建...")
    start_time = time.time()
    
    success = indexer.force_full_reindex(test_vault)
    
    full_rebuild_time = time.time() - start_time
    
    if success:
        print(f"✅ 完整重建完成！耗時: {full_rebuild_time:.2f} 秒")
        
        # 顯示統計
        stats = indexer.get_index_stats()
        print(f"📊 索引統計: {stats.get('total_files', 0)} 個檔案")
    else:
        print("❌ 完整重建失敗")
        return
    
    print()
    
    # 2. 演示增量更新模式
    print("🔄 增量更新模式演示")
    print("-" * 30)
    
    # 設定為增量更新模式
    config_manager.set_index_strategy('incremental')
    
    print("⏱️  執行第一次增量更新（應該沒有變化）...")
    start_time = time.time()
    
    success = indexer.incremental_index(test_vault)
    
    incremental_time_1 = time.time() - start_time
    
    if success:
        print(f"✅ 增量更新完成！耗時: {incremental_time_1:.2f} 秒")
    else:
        print("❌ 增量更新失敗")
        return
    
    print()
    
    # 初始化時間變數
    incremental_time_2 = 0
    
    # 3. 模擬檔案修改
    print("📝 模擬檔案修改...")
    
    # 找一個測試檔案進行修改
    test_files = list(Path(test_vault).rglob("*.md"))
    if test_files:
        test_file = test_files[0]
        print(f"🎯 修改測試檔案: {test_file.name}")
        
        # 記錄原始內容
        original_content = test_file.read_text(encoding='utf-8')
        
        # 添加一個時間戳記註解
        modified_content = original_content + f"\n\n<!-- 測試修改 - {time.strftime('%Y-%m-%d %H:%M:%S')} -->"
        
        # 寫入修改
        test_file.write_text(modified_content, encoding='utf-8')
        
        print("⏱️  執行增量更新（應該檢測到變化）...")
        start_time = time.time()
        
        success = indexer.incremental_index(test_vault)
        
        incremental_time_2 = time.time() - start_time
        
        if success:
            print(f"✅ 增量更新完成！耗時: {incremental_time_2:.2f} 秒")
        
        # 恢復原始內容
        test_file.write_text(original_content, encoding='utf-8')
        print("🔄 已恢復測試檔案原始內容")
    
    print()
    
    # 4. 性能對比總結
    print("📈 性能對比總結")
    print("=" * 50)
    print(f"🏗️  完整重建:     {full_rebuild_time:.2f} 秒")
    print(f"🔄 增量更新(無變化): {incremental_time_1:.2f} 秒")
    if incremental_time_2 > 0:
        print(f"🔄 增量更新(有變化): {incremental_time_2:.2f} 秒")
        speedup_factor = full_rebuild_time / max(incremental_time_2, 0.1)
        print(f"⚡ 增量更新速度提升: {speedup_factor:.1f}x")
    
    print()
    print("💡 建議:")
    print("   • 日常使用: 增量更新 (update 命令)")
    print("   • 部署時: 完整重建 (reindex 命令)")
    print("   • 確保一致性: 定期執行完整重建")


def show_usage_examples():
    """顯示使用範例"""
    print("\n🎯 實際使用範例")
    print("=" * 50)
    
    print("📚 日常工作流程:")
    print("1. python3 cli.py")
    print("2. 選擇選項 7 (RAG 查詢模式)")
    print("3. > update          # 快速增量更新")
    print("4. > 您的問題")
    print()
    
    print("🚀 部署到新主機:")
    print("1. python3 rag_query_system/config_manager.py strategy full")
    print("2. python3 cli.py")
    print("3. > reindex         # 完整重建")
    print()
    
    print("⚙️ 配置管理:")
    print("• 查看配置: python3 rag_query_system/config_manager.py show")
    print("• 切換策略: python3 rag_query_system/config_manager.py strategy <full|incremental>")
    print("• 查看統計: 在查詢介面中輸入 'stats'")


def main():
    """主函數"""
    if len(sys.argv) > 1 and sys.argv[1] == "--examples":
        show_usage_examples()
        return
    
    try:
        demo_incremental_vs_full()
        show_usage_examples()
    except KeyboardInterrupt:
        print("\n⚠️ 演示被中斷")
    except Exception as e:
        print(f"❌ 演示過程出錯: {e}")


if __name__ == "__main__":
    main()

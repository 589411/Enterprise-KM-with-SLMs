"""
RAG 查詢介面 - 提供用戶友好的查詢界面
"""

import os
import sys
from typing import Optional
from pathlib import Path

# 添加 rag_query_system 到 Python 路徑
sys.path.append(str(Path(__file__).parent))

from rag_query_engine import RAGQueryEngine, QueryResponse
from incremental_indexer import IncrementalIndexer


class RAGQueryInterface:
    """RAG 查詢界面"""
    
    def __init__(self, project_path: str):
        """初始化查詢界面"""
        self.project_path = Path(project_path)
        self.vault_path = self.project_path / "obsidian_vault"
        
        # 檢查 vault 是否存在
        if not self.vault_path.exists():
            raise FileNotFoundError(f"找不到 Obsidian vault: {self.vault_path}")
        
        # 初始化 RAG 引擎
        config_path = Path(__file__).parent / "rag_config.json"
        self.engine = RAGQueryEngine(str(config_path))
        self.incremental_indexer = IncrementalIndexer(str(config_path))
        self.engine = RAGQueryEngine(str(config_path))
        
        print(f"🗂️ 專案路徑: {self.project_path}")
        print(f"📖 Vault 路徑: {self.vault_path}")
    
    def start_interactive_mode(self):
        """啟動互動查詢模式"""
        self._clear_screen()
        self._display_header()
        
        # 檢查是否需要索引
        if not self._check_index_status():
            if self._prompt_index():
                success = self.engine.index_vault(str(self.vault_path))
                if not success:
                    print("❌ 索引失敗，無法繼續")
                    return
            else:
                print("❌ 沒有索引的向量資料庫，無法進行查詢")
                return
        
        self._display_instructions()
        
        # 主查詢循環
        while True:
            try:
                query = self._get_user_input()
                
                if query is None:  # 用戶選擇退出
                    break
                
                if query.strip() == "":
                    continue
                
                # 處理特殊命令
                if self._handle_special_commands(query):
                    continue
                
                # 執行查詢
                self._process_query(query)
                
            except KeyboardInterrupt:
                print("\n\n👋 感謝使用 RAG 查詢系統！")
                break
            except Exception as e:
                print(f"\n❌ 發生錯誤: {e}")
    
    def _clear_screen(self):
        """清空螢幕"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def _display_header(self):
        """顯示標題"""
        print("=" * 60)
        print("🤖 企業知識庫 RAG 查詢系統")
        print("=" * 60)
        print(f"專案: {self.project_path.name}")
        
        # 顯示引擎狀態
        status = self.engine.get_engine_status()
        total_docs = status['vector_database']['total_documents']
        print(f"向量資料庫: {total_docs} 個文檔片段")
        print()
    
    def _check_index_status(self) -> bool:
        """檢查索引狀態"""
        try:
            status = self.engine.get_engine_status()
            return status['vector_database']['total_documents'] > 0
        except:
            return False
    
    def _prompt_index(self) -> bool:
        """詢問是否要建立索引"""
        print("📋 向量資料庫為空，需要先建立索引。")
        print("這個過程可能需要幾分鐘時間。")
        
        while True:
            choice = input("是否要開始建立索引？(y/n): ").lower().strip()
            if choice in ['y', 'yes', '是', '好']:
                return True
            elif choice in ['n', 'no', '否', '不']:
                return False
            else:
                print("請輸入 y 或 n")
    
    def _display_instructions(self):
        """顯示使用說明"""
        print("💡 使用說明:")
        print("  • 直接輸入您的問題")
        print("  • 輸入 'help' 查看所有命令")
        print("  • 輸入 'exit' 或 Ctrl+C 退出")
        print("  • 輸入 'clear' 清空對話歷史")
        print("  • 輸入 'status' 查看系統狀態")
        print("-" * 60)
    
    def _get_user_input(self) -> Optional[str]:
        """獲取用戶輸入"""
        try:
            query = input("\n❓ 請輸入您的問題: ").strip()
            
            if query.lower() in ['exit', 'quit', '退出', 'bye']:
                print("\n👋 感謝使用 RAG 查詢系統！")
                return None
            
            return query
            
        except (EOFError, KeyboardInterrupt):
            return None
    
    def _handle_special_commands(self, query: str) -> bool:
        """處理特殊命令"""
        query_lower = query.lower()
        
        if query_lower == 'help':
            self._show_help()
            return True
        
        elif query_lower == 'clear':
            self.engine.clear_conversation_history()
            print("🗑️ 對話歷史已清空")
            return True
        
        elif query_lower == 'status':
            self._show_status()
            return True
        
        elif query_lower == 'history':
            self._show_conversation_history()
            return True
        
        elif query_lower.startswith('reindex'):
            self._reindex_vault()
            return True
        
        elif query_lower.startswith('update') or query_lower.startswith('incremental'):
            self._incremental_update()
            return True
        
        elif query_lower.startswith('stats'):
            self._show_index_stats()
            return True
        
        return False
    
    def _process_query(self, query: str):
        """處理查詢"""
        print(f"\n🔍 正在搜索相關資訊...")
        
        try:
            # 執行查詢
            response = self.engine.query(query)
            
            # 顯示回答
            self._display_response(response)
            
            # 顯示相關概念（如果有）
            self._show_related_concepts(query)
            
        except Exception as e:
            print(f"❌ 查詢處理失敗: {e}")
    
    def _display_response(self, response: QueryResponse):
        """顯示查詢回應"""
        print("\n" + "="*60)
        print("💡 回答:")
        print("-" * 60)
        print(response.answer)
        
        # 顯示來源資訊
        if response.sources:
            print(f"\n📚 參考來源 ({len(response.sources)} 個):")
            for i, source in enumerate(response.sources, 1):
                print(f"  {i}. 📄 {source.title}")
                print(f"     📂 {source.folder} | 相似度: {source.score:.3f}")
                
                # 顯示內容預覽
                preview = source.content[:100].replace('\n', ' ')
                if len(source.content) > 100:
                    preview += "..."
                print(f"     💬 {preview}")
                print()
        
        # 顯示統計資訊
        print(f"⚡ 處理時間: {response.processing_time:.2f}秒")
        print(f"📊 置信度: {response.confidence:.2f}")
        print("="*60)
    
    def _show_related_concepts(self, query: str):
        """顯示相關概念"""
        try:
            concepts = self.engine.get_related_concepts(query, max_concepts=5)
            
            if concepts:
                print(f"\n🔗 相關概念推薦:")
                for concept in concepts:
                    print(f"  • {concept}")
        except Exception as e:
            print(f"⚠️ 無法獲取相關概念: {e}")
    
    def _show_help(self):
        """顯示幫助資訊"""
        print("\n📖 命令列表:")
        print("  help     - 顯示此幫助資訊")
        print("  clear    - 清空對話歷史")
        print("  status   - 顯示系統狀態")
        print("  history  - 顯示對話歷史")
        print("  reindex  - 重新建立索引 (完整重建)")
        print("  update   - 增量更新索引 (只處理變更檔案)")
        print("  stats    - 顯示索引統計資訊")
        print("  exit     - 退出程式")
        print("\n💡 使用技巧:")
        print("  • 問題可以用自然語言表達")
        print("  • 支援多輪對話，系統會記住上下文")
        print("  • 嘗試用不同方式表達同一個問題")
        print("  • 查看參考來源了解答案的依據")
        print("  • 使用 'update' 進行快速增量更新")
        print("  • 使用 'reindex' 進行完整重建")
    
    def _show_status(self):
        """顯示系統狀態"""
        status = self.engine.get_engine_status()
        
        print("\n📊 系統狀態:")
        print(f"  向量資料庫: {status['vector_database']['total_documents']} 個文檔片段")
        print(f"  LLM 模型: {status['llm_model']['model_name']}")
        print(f"  對話歷史: {status['conversation']['history_length']} 回合")
        print(f"  記憶功能: {'已啟用' if status['conversation']['memory_enabled'] else '已停用'}")
        print(f"  相似度閾值: {status['settings']['similarity_threshold']}")
        print(f"  最大片段數: {status['settings']['max_chunks_per_query']}")
    
    def _show_conversation_history(self):
        """顯示對話歷史"""
        history = self.engine.get_conversation_history()
        
        if not history:
            print("\n📝 對話歷史是空的")
            return
        
        print(f"\n📝 對話歷史 ({len(history)} 回合):")
        print("-" * 60)
        
        for i, turn in enumerate(history, 1):
            print(f"回合 {i}:")
            print(f"  ❓ 問題: {turn.query}")
            print(f"  💡 回答: {turn.response[:100]}{'...' if len(turn.response) > 100 else ''}")
            print(f"  📚 來源數: {len(turn.sources)} 個")
            print(f"  ⏰ 時間: {turn.timestamp}")
            print()
    
    def _reindex_vault(self):
        """重新建立索引"""
        print("\n🔄 重新建立索引...")
        
        try:
            # 清空現有索引
            self.engine.vector_store.clear_collection()
            
            # 重新索引
            success = self.engine.index_vault(str(self.vault_path))
            
            if success:
                print("✅ 重新索引完成")
                # 顯示新的統計資訊
                self._show_status()
            else:
                print("❌ 重新索引失敗")
                
        except Exception as e:
            print(f"❌ 重新索引時出錯: {e}")
    
    def _incremental_update(self):
        """執行增量更新"""
        print("\n🔄 執行增量更新...")
        
        try:
            success = self.incremental_indexer.incremental_index(str(self.vault_path))
            
            if success:
                print("✅ 增量更新完成")
                # 顯示更新後的統計資訊
                self._show_index_stats()
            else:
                print("❌ 增量更新失敗")
                
        except Exception as e:
            print(f"❌ 增量更新時出錯: {e}")
    
    def _show_index_stats(self):
        """顯示索引統計資訊"""
        print("\n📊 索引統計資訊:")
        
        try:
            stats = self.incremental_indexer.get_index_stats()
            
            for key, value in stats.items():
                if key == 'last_update' and value:
                    print(f"   最後更新時間: {value}")
                elif key == 'total_files':
                    print(f"   已索引檔案數: {value}")
                elif key == 'vault_path':
                    print(f"   Vault 路徑: {value}")
                elif key == 'collection_name':
                    print(f"   集合名稱: {value}")
                elif key == 'document_count':
                    print(f"   文檔片段數: {value}")
                else:
                    print(f"   {key}: {value}")
                    
        except Exception as e:
            print(f"❌ 獲取統計資訊時出錯: {e}")


def main(project_path: str):
    """主函數"""
    try:
        interface = RAGQueryInterface(project_path)
        interface.start_interactive_mode()
    except FileNotFoundError as e:
        print(f"❌ 找不到指定的專案: {e}")
    except Exception as e:
        print(f"❌ 初始化失敗: {e}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("使用方法: python query_interface.py <project_path>")
        sys.exit(1)
    
    main(sys.argv[1])

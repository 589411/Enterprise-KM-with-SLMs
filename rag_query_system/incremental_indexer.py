"""
增量索引器 - 支援增量更新向量資料庫
"""

import os
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Set, Tuple, Optional, Any, Union
from pathlib import Path

from vault_indexer import VaultIndexer, VaultDocument
from vector_store_manager import VectorStoreManager


class IncrementalIndexer:
    """增量索引器 - 只處理新增或修改的文件"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化增量索引器"""
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), 'rag_config.json')
        
        self.config_path = config_path
        self.vault_indexer = VaultIndexer()
        self.vector_store = VectorStoreManager(config_path)
        
        # 索引狀態檔案
        self.index_state_file = os.path.join(
            os.path.dirname(config_path), 
            'index_state.json'
        )
        
        # 載入索引狀態
        self.index_state = self._load_index_state()
    
    def _load_index_state(self) -> Dict[str, Any]:
        """載入索引狀態"""
        if os.path.exists(self.index_state_file):
            try:
                with open(self.index_state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ 載入索引狀態失敗: {e}")
        
        return {
            'files': {},  # 檔案路徑 -> {hash, mtime, indexed_at}
            'last_update': None,
            'vault_path': None
        }
    
    def _save_index_state(self):
        """保存索引狀態"""
        try:
            with open(self.index_state_file, 'w', encoding='utf-8') as f:
                json.dump(self.index_state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ 保存索引狀態失敗: {e}")
    
    def _get_file_hash(self, file_path: str) -> str:
        """計算檔案 hash"""
        try:
            with open(file_path, 'rb') as f:
                file_hash = hashlib.md5(f.read()).hexdigest()
            return file_hash
        except Exception:
            return ""
    
    def _get_file_mtime(self, file_path: str) -> float:
        """獲取檔案修改時間"""
        try:
            return os.path.getmtime(file_path)
        except Exception:
            return 0.0
    
    def _detect_changes(self, vault_path: str) -> Tuple[List[str], List[str], List[str]]:
        """檢測檔案變化
        
        Returns:
            Tuple[新增檔案, 修改檔案, 刪除檔案]
        """
        print("🔍 檢測檔案變化...")
        
        # 獲取當前所有 .md 檔案
        current_files = set()
        vault_path_obj = Path(vault_path)
        
        for md_file in vault_path_obj.rglob("*.md"):
            if not any(part.startswith('.') for part in md_file.parts):
                current_files.add(str(md_file.absolute()))
        
        # 獲取之前索引的檔案
        previous_files = set(self.index_state['files'].keys())
        
        # 檢測新增和刪除
        new_files = list(current_files - previous_files)
        deleted_files = list(previous_files - current_files)
        
        # 檢測修改的檔案
        modified_files = []
        for file_path in current_files.intersection(previous_files):
            current_hash = self._get_file_hash(file_path)
            current_mtime = self._get_file_mtime(file_path)
            
            previous_info = self.index_state['files'][file_path]
            previous_hash = previous_info.get('hash', '')
            previous_mtime = previous_info.get('mtime', 0)
            
            if current_hash != previous_hash or current_mtime != previous_mtime:
                modified_files.append(file_path)
        
        print(f"📊 變化統計:")
        print(f"   新增檔案: {len(new_files)}")
        print(f"   修改檔案: {len(modified_files)}")
        print(f"   刪除檔案: {len(deleted_files)}")
        
        return new_files, modified_files, deleted_files
    
    def _remove_deleted_documents(self, deleted_files: List[str]) -> bool:
        """從向量資料庫中移除已刪除的文件"""
        if not deleted_files:
            return True
        
        print(f"🗑️ 移除 {len(deleted_files)} 個已刪除的文件...")
        
        try:
            # 獲取要刪除的文件 ID
            ids_to_delete = []
            for file_path in deleted_files:
                # 查找所有屬於此文件的 chunk ID
                results = self.vector_store.collection.get(
                    where={"path": file_path}
                )
                if results and 'ids' in results:
                    ids_to_delete.extend(results['ids'])
            
            # 批量刪除
            if ids_to_delete:
                self.vector_store.collection.delete(ids=ids_to_delete)
                print(f"✅ 已移除 {len(ids_to_delete)} 個文件片段")
            
            # 從索引狀態中移除
            for file_path in deleted_files:
                if file_path in self.index_state['files']:
                    del self.index_state['files'][file_path]
            
            return True
            
        except Exception as e:
            print(f"❌ 移除已刪除文件時出錯: {e}")
            return False
    
    def _update_file_state(self, file_path: str):
        """更新檔案狀態"""
        self.index_state['files'][file_path] = {
            'hash': self._get_file_hash(file_path),
            'mtime': self._get_file_mtime(file_path),
            'indexed_at': datetime.now().isoformat()
        }
    
    def incremental_index(self, vault_path: str) -> bool:
        """執行增量索引"""
        print("🔄 開始增量索引...")
        
        vault_path = os.path.abspath(vault_path)
        
        # 檢測變化
        new_files, modified_files, deleted_files = self._detect_changes(vault_path)
        
        # 如果沒有變化
        if not new_files and not modified_files and not deleted_files:
            print("✅ 沒有檔案變化，無需更新索引")
            return True
        
        success = True
        
        # 處理刪除的檔案
        if deleted_files:
            success &= self._remove_deleted_documents(deleted_files)
        
        # 處理新增和修改的檔案
        files_to_process = new_files + modified_files
        if files_to_process:
            print(f"📚 處理 {len(files_to_process)} 個檔案...")
            
            # 先從向量資料庫中移除修改文件的舊版本
            if modified_files:
                success &= self._remove_deleted_documents(modified_files)
            
            # 解析文件
            documents = []
            for file_path in files_to_process:
                try:
                    # 使用 vault_indexer 的私有方法解析單個文件
                    vault_path_obj = Path(vault_path)
                    file_path_obj = Path(file_path)
                    doc = self.vault_indexer._parse_markdown_file(file_path_obj, vault_path_obj)
                    if doc:
                        documents.append(doc)
                        self._update_file_state(file_path)
                except Exception as e:
                    print(f"❌ 解析文件失敗 {file_path}: {e}")
                    success = False
            
            # 索引新文件
            if documents:
                success &= self.vector_store.index_documents(documents)
        
        # 更新索引狀態
        if success:
            self.index_state['last_update'] = datetime.now().isoformat()
            self.index_state['vault_path'] = vault_path
            self._save_index_state()
            print("✅ 增量索引完成！")
        else:
            print("❌ 增量索引過程中出現錯誤")
        
        return success
    
    def get_index_stats(self) -> Dict:
        """獲取索引統計信息"""
        stats = {
            'total_files': len(self.index_state['files']),
            'last_update': self.index_state.get('last_update'),
            'vault_path': self.index_state.get('vault_path'),
            'state_file': self.index_state_file
        }
        
        # 獲取向量資料庫統計
        db_stats = self.vector_store.get_collection_stats()
        stats.update(db_stats)
        
        return stats
    
    def force_full_reindex(self, vault_path: str) -> bool:
        """強制完整重新索引"""
        print("🔄 執行完整重新索引...")
        
        # 清空資料庫
        success = self.vector_store.clear_collection()
        if not success:
            return False
        
        # 清空索引狀態
        self.index_state = {
            'files': {},
            'last_update': None,
            'vault_path': None
        }
        
        # 執行完整索引
        vault_path = os.path.abspath(vault_path)
        documents = self.vault_indexer.index_vault(vault_path)
        
        if documents:
            success = self.vector_store.index_documents(documents)
            
            if success:
                # 更新所有檔案狀態
                for doc in documents:
                    self._update_file_state(doc.path)
                
                self.index_state['last_update'] = datetime.now().isoformat()
                self.index_state['vault_path'] = vault_path
                self._save_index_state()
                
                print("✅ 完整重新索引完成！")
            
        return success


def main():
    """命令行介面"""
    import sys
    
    if len(sys.argv) < 2:
        print("用法:")
        print("  python incremental_indexer.py incremental <vault_path>")
        print("  python incremental_indexer.py full <vault_path>")
        print("  python incremental_indexer.py stats")
        return
    
    command = sys.argv[1]
    indexer = IncrementalIndexer()
    
    if command == "incremental" and len(sys.argv) >= 3:
        vault_path = sys.argv[2]
        success = indexer.incremental_index(vault_path)
        if success:
            print("✅ 增量索引成功")
        else:
            print("❌ 增量索引失敗")
    
    elif command == "full" and len(sys.argv) >= 3:
        vault_path = sys.argv[2]
        success = indexer.force_full_reindex(vault_path)
        if success:
            print("✅ 完整重新索引成功")
        else:
            print("❌ 完整重新索引失敗")
    
    elif command == "stats":
        stats = indexer.get_index_stats()
        print("📊 索引統計:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
    
    else:
        print("❌ 無效的命令")


if __name__ == "__main__":
    main()

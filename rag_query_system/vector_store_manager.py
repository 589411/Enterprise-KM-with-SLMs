"""
向量資料庫管理器 - 管理 ChromaDB 向量存儲
"""

import os
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict

try:
    import chromadb
    from chromadb.config import Settings
    from chromadb.types import Metadata
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    chromadb = None
    Settings = None
    Metadata = dict  # 備用類型
    print("⚠️ ChromaDB 未安裝，請運行: pip install chromadb")

from vault_indexer import VaultDocument
from embedding_client import EmbeddingClient, EmbeddingResult


@dataclass
class SearchResult:
    """搜索結果數據結構"""
    document_id: str
    content: str
    metadata: Dict[str, Any]
    score: float
    title: str
    path: str
    folder: str


class VectorStoreManager:
    """向量資料庫管理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化向量資料庫管理器"""
        if not CHROMADB_AVAILABLE:
            raise ImportError("ChromaDB 未安裝，請先安裝: pip install chromadb")
        
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), 'rag_config.json')
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.vector_config = self.config['vector_store']
        self.rag_config = self.config['rag_system']
        
        # 初始化 ChromaDB
        self.persist_directory = self.vector_config['persist_directory']
        self.collection_name = self.vector_config['collection_name']
        
        # 確保持久化目錄存在
        os.makedirs(self.persist_directory, exist_ok=True)
        
        # 初始化 ChromaDB 客戶端
        if chromadb is None:
            raise ImportError("ChromaDB 未安裝")
            
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(anonymized_telemetry=False) if Settings else None
        )
        
        # 獲取或創建集合
        self.collection = self._get_or_create_collection()
        
        # 初始化嵌入客戶端
        self.embedding_client = EmbeddingClient(config_path)
        
        # 索引策略設定（預設為完整重建）
        self.clear_before_index = self.vector_config.get('clear_before_index', True)
        
        print(f"🗄️ 向量資料庫管理器初始化完成")
        print(f"   持久化目錄: {self.persist_directory}")
        print(f"   集合名稱: {self.collection_name}")
        print(f"   索引策略: {'完整重建' if self.clear_before_index else '增量更新'}")
    
    def _get_or_create_collection(self):
        """獲取或創建 ChromaDB 集合"""
        try:
            # 嘗試獲取現有集合
            collection = self.client.get_collection(name=self.collection_name)
            print(f"✅ 找到現有集合: {self.collection_name}")
            return collection
        except:
            # 創建新集合
            collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "企業知識庫向量存儲"}
            )
            print(f"🆕 創建新集合: {self.collection_name}")
            return collection
    
    def index_documents(self, documents: List[VaultDocument], batch_size: int = 10) -> bool:
        """索引文檔到向量資料庫"""
        print(f"📚 開始索引 {len(documents)} 個文檔...")
        
        try:
            # 準備文檔數據
            chunks = []
            metadatas = []
            ids = []
            
            total_chunks = 0
            
            for doc in documents:
                # 將文檔分片
                doc_chunks = self._chunk_document(doc)
                
                for i, chunk in enumerate(doc_chunks):
                    chunk_id = f"{doc.path}_{i}"
                    
                    chunks.append(chunk['content'])
                    metadatas.append({
                        'title': doc.title,
                        'path': doc.path,
                        'folder': doc.folder,
                        'priority': doc.priority,
                        'chunk_index': i,
                        'total_chunks': len(doc_chunks),
                        'links': json.dumps(doc.links),
                        'tags': json.dumps(doc.tags),
                        'metadata': json.dumps(doc.metadata)
                    })
                    ids.append(chunk_id)
                    total_chunks += 1
            
            print(f"📄 總共產生 {total_chunks} 個文檔片段")
            
            # 批量生成嵌入向量
            print("🔄 生成嵌入向量...")
            embedding_results = self.embedding_client.get_embeddings_batch(
                chunks, batch_size=batch_size
            )
            
            if len(embedding_results) != len(chunks):
                print(f"⚠️ 嵌入向量數量不匹配: {len(embedding_results)} != {len(chunks)}")
                # 只處理成功的嵌入
                successful_indices = []
                embeddings = []
                for i, result in enumerate(embedding_results):
                    if result and i < len(chunks):
                        successful_indices.append(i)
                        embeddings.append(result.embedding)
                
                # 篩選對應的數據
                chunks = [chunks[i] for i in successful_indices]
                metadatas = [metadatas[i] for i in successful_indices]
                ids = [ids[i] for i in successful_indices]
            else:
                embeddings = [result.embedding for result in embedding_results]
            
            # 將向量存儲到 ChromaDB
            print("💾 存儲到向量資料庫...")
            
            # 清空現有集合（完整重建模式）
            if self.clear_before_index:
                print("🗑️ 清空現有索引...")
                self.collection.delete()
            
            # 批量添加到集合
            batch_size_db = 100  # ChromaDB 批量大小
            for i in range(0, len(chunks), batch_size_db):
                end_idx = min(i + batch_size_db, len(chunks))
                
                self.collection.add(
                    embeddings=embeddings[i:end_idx],  # type: ignore
                    documents=chunks[i:end_idx],
                    metadatas=metadatas[i:end_idx],
                    ids=ids[i:end_idx]
                )
                
                print(f"   已存儲 {end_idx}/{len(chunks)} 個片段")
            
            print(f"✅ 索引完成！總共索引了 {len(chunks)} 個文檔片段")
            return True
            
        except Exception as e:
            print(f"❌ 索引過程中出錯: {e}")
            return False
    
    def _chunk_document(self, document: VaultDocument) -> List[Dict[str, Any]]:
        """將文檔分片"""
        content = document.content
        chunk_size = self.rag_config['chunk_size']
        chunk_overlap = self.rag_config['chunk_overlap']
        
        # 簡單的文本分片（按字符數）
        chunks = []
        start = 0
        
        while start < len(content):
            end = min(start + chunk_size, len(content))
            
            # 尋找合適的分割點（避免在單詞中間分割）
            if end < len(content):
                # 向後尋找空格或換行
                for i in range(end, min(end + 100, len(content))):
                    if content[i] in [' ', '\n', '。', '！', '？', '；']:
                        end = i + 1
                        break
            
            chunk_content = content[start:end].strip()
            
            if chunk_content:
                chunks.append({
                    'content': chunk_content,
                    'start_pos': start,
                    'end_pos': end,
                    'length': len(chunk_content)
                })
            
            start = max(start + chunk_size - chunk_overlap, end)
        
        return chunks
    
    def search(self, query: str, top_k: int = 5) -> List[SearchResult]:
        """搜索相關文檔"""
        try:
            # 獲取查詢的嵌入向量
            query_embedding = self.embedding_client.get_query_embedding(query)
            
            if not query_embedding:
                print("❌ 無法獲取查詢嵌入向量")
                return []
            
            # 在向量資料庫中搜索
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # 轉換為 SearchResult 對象
            search_results = []
            
            if results['documents'] and len(results['documents']) > 0:
                documents = results['documents'][0]
                metadatas = results['metadatas'][0] if results['metadatas'] else []
                distances = results['distances'][0] if results['distances'] else []
                ids = results['ids'][0] if results['ids'] else []
                
                for i, (doc, metadata, distance, doc_id) in enumerate(zip(
                    documents, metadatas, distances, ids
                )):
                    # 將距離轉換為相似度分數 (1 - distance)
                    score = max(0, 1 - distance)
                    
                    search_result = SearchResult(
                        document_id=doc_id,
                        content=doc,
                        metadata=dict(metadata),  # 轉換為 dict
                        score=score,
                        title=str(metadata.get('title', '未知標題')),
                        path=str(metadata.get('path', '未知路徑')),
                        folder=str(metadata.get('folder', '未知文件夾'))
                    )
                    
                    search_results.append(search_result)
            
            # 按分數排序
            search_results.sort(key=lambda x: x.score, reverse=True)
            
            print(f"🔍 搜索完成，找到 {len(search_results)} 個相關結果")
            return search_results
            
        except Exception as e:
            print(f"❌ 搜索過程中出錯: {e}")
            return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """獲取集合統計信息"""
        try:
            count = self.collection.count()
            
            return {
                'total_documents': count,
                'collection_name': self.collection_name,
                'persist_directory': self.persist_directory,
                'distance_metric': self.vector_config['distance_metric']
            }
        except Exception as e:
            print(f"❌ 獲取統計信息時出錯: {e}")
            return {}
    
    def clear_collection(self) -> bool:
        """清空集合"""
        try:
            # 刪除現有集合
            self.client.delete_collection(name=self.collection_name)
            
            # 重新創建集合
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "企業知識庫向量存儲"}
            )
            
            print(f"🗑️ 集合 {self.collection_name} 已清空")
            return True
            
        except Exception as e:
            print(f"❌ 清空集合時出錯: {e}")
            return False


def main():
    """測試向量資料庫管理器"""
    import sys
    
    if len(sys.argv) < 2:
        print("使用方法:")
        print("  python vector_store_manager.py index <vault_path>  # 索引 vault")
        print("  python vector_store_manager.py search <query>     # 搜索")
        print("  python vector_store_manager.py stats              # 顯示統計")
        print("  python vector_store_manager.py clear              # 清空集合")
        return
    
    manager = VectorStoreManager()
    command = sys.argv[1]
    
    if command == "index" and len(sys.argv) == 3:
        vault_path = sys.argv[2]
        
        # 索引 vault
        from vault_indexer import VaultIndexer
        indexer = VaultIndexer()
        documents = indexer.index_vault(vault_path)
        
        success = manager.index_documents(documents)
        if success:
            print("✅ 索引完成")
        else:
            print("❌ 索引失敗")
    
    elif command == "search" and len(sys.argv) == 3:
        query = sys.argv[2]
        
        results = manager.search(query, top_k=3)
        
        print(f"\n🔍 查詢: {query}")
        print("─" * 50)
        
        for i, result in enumerate(results, 1):
            print(f"{i}. {result.title} (相似度: {result.score:.3f})")
            print(f"   路徑: {result.path}")
            print(f"   內容預覽: {result.content[:100]}...")
            print()
    
    elif command == "stats":
        stats = manager.get_collection_stats()
        print("📊 向量資料庫統計:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
    
    elif command == "clear":
        if manager.clear_collection():
            print("✅ 集合已清空")
        else:
            print("❌ 清空失敗")
    
    else:
        print("❌ 無效的命令")


if __name__ == "__main__":
    main()

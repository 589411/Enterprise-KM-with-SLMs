"""
RAG 查詢系統 - 企業知識庫問答系統

主要組件:
- vault_indexer: Obsidian vault 內容索引
- embedding_client: 嵌入向量生成客戶端  
- vector_store_manager: ChromaDB 向量資料庫管理
- rag_query_engine: RAG 查詢引擎
- query_interface: 用戶查詢介面
"""

__version__ = "1.0.0"
__author__ = "Enterprise KM Team"

# 主要組件導入
try:
    from .vault_indexer import VaultIndexer, VaultDocument
    from .embedding_client import EmbeddingClient, EmbeddingResult
    from .vector_store_manager import VectorStoreManager, SearchResult
    from .rag_query_engine import RAGQueryEngine, QueryResponse
    from .query_interface import RAGQueryInterface
except ImportError:
    # 如果依賴未安裝，提供友好的錯誤信息
    print("⚠️ RAG 查詢系統需要額外的依賴套件")
    print("請運行: pip install -r rag_query_system/requirements.txt")

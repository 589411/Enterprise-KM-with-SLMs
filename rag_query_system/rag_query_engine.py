"""
RAG 查詢引擎 - 整合所有組件提供完整的問答功能
"""

import os
import json
import requests
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from vault_indexer import VaultIndexer, VaultDocument
from embedding_client import EmbeddingClient
from vector_store_manager import VectorStoreManager, SearchResult


@dataclass
class ConversationTurn:
    """對話回合數據結構"""
    query: str
    response: str
    sources: List[SearchResult]
    timestamp: str


@dataclass
class QueryResponse:
    """查詢回應數據結構"""
    answer: str
    sources: List[SearchResult]
    query: str
    confidence: float
    processing_time: float


class RAGQueryEngine:
    """RAG 查詢引擎"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化查詢引擎"""
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), 'rag_config.json')
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.rag_config = self.config['rag_system']
        self.llm_config = self.config['llm_model']
        self.query_config = self.config['query_settings']
        
        # 初始化組件
        self.vector_store = VectorStoreManager(config_path)
        self.embedding_client = EmbeddingClient(config_path)
        
        # 對話歷史
        self.conversation_history: List[ConversationTurn] = []
        
        # LLM 客戶端設定
        self.llm_api_base = self.llm_config['api_base']
        self.llm_model_name = self.llm_config['model_name']
        self.llm_temperature = self.llm_config['temperature']
        self.llm_max_tokens = self.llm_config['max_tokens']
        
        self.timeout = 60  # LLM 請求超時時間
        
        print(f"🤖 RAG 查詢引擎初始化完成")
        print(f"   LLM 模型: {self.llm_model_name}")
        print(f"   向量資料庫: 已載入")
    
    def index_vault(self, vault_path: str) -> bool:
        """索引 Vault 到向量資料庫"""
        try:
            print(f"📚 開始索引 Vault: {vault_path}")
            
            # 使用 VaultIndexer 解析文檔
            indexer = VaultIndexer()
            documents = indexer.index_vault(vault_path)
            
            if not documents:
                print("❌ 沒有找到可索引的文檔")
                return False
            
            # 索引到向量資料庫
            success = self.vector_store.index_documents(documents)
            
            if success:
                stats = self.vector_store.get_collection_stats()
                print(f"✅ Vault 索引完成！")
                print(f"   總文檔數: {stats.get('total_documents', 0)}")
                return True
            else:
                print("❌ 向量資料庫索引失敗")
                return False
                
        except Exception as e:
            print(f"❌ 索引 Vault 時出錯: {e}")
            return False
    
    def query(self, question: str, context_window: Optional[int] = None) -> QueryResponse:
        """執行 RAG 查詢"""
        import time
        start_time = time.time()
        
        try:
            print(f"🔍 處理查詢: {question}")
            
            # 1. 向量搜索獲取相關文檔
            max_chunks = context_window or self.rag_config['max_chunks_per_query']
            search_results = self.vector_store.search(question, top_k=max_chunks)
            
            if not search_results:
                return QueryResponse(
                    answer="抱歉，我沒有找到相關的資訊來回答您的問題。",
                    sources=[],
                    query=question,
                    confidence=0.0,
                    processing_time=time.time() - start_time
                )
            
            # 2. 過濾低品質結果
            threshold = self.rag_config['similarity_threshold']
            filtered_results = [r for r in search_results if r.score >= threshold]
            
            if not filtered_results:
                print(f"⚠️ 沒有超過相似度閾值 {threshold} 的結果")
                filtered_results = search_results[:2]  # 至少保留前2個結果
            
            print(f"📄 使用 {len(filtered_results)} 個相關文檔片段")
            
            # 3. 構建上下文
            context = self._build_context(filtered_results)
            
            # 4. 生成回答
            answer = self._generate_answer(question, context)
            
            # 5. 計算置信度
            confidence = self._calculate_confidence(filtered_results, answer)
            
            # 6. 記錄對話歷史
            if self.query_config['enable_conversation_memory']:
                self._add_to_conversation_history(question, answer, filtered_results)
            
            processing_time = time.time() - start_time
            
            return QueryResponse(
                answer=answer,
                sources=filtered_results,
                query=question,
                confidence=confidence,
                processing_time=processing_time
            )
            
        except Exception as e:
            print(f"❌ 查詢處理出錯: {e}")
            return QueryResponse(
                answer=f"處理查詢時出現錯誤: {str(e)}",
                sources=[],
                query=question,
                confidence=0.0,
                processing_time=time.time() - start_time
            )
    
    def _build_context(self, search_results: List[SearchResult]) -> str:
        """構建上下文字符串"""
        context_parts = []
        
        for i, result in enumerate(search_results, 1):
            # 添加來源信息
            source_info = f"【文檔 {i}: {result.title}】"
            content = result.content.strip()
            
            context_parts.append(f"{source_info}\n{content}")
        
        return "\n\n".join(context_parts)
    
    def _generate_answer(self, question: str, context: str) -> str:
        """使用 LLM 生成回答"""
        try:
            # 構建系統提示
            system_prompt = self._build_system_prompt()
            
            # 構建用戶提示
            user_prompt = f"""基於以下上下文資訊，回答用戶的問題。

上下文資訊：
{context}

用戶問題：{question}

請基於提供的上下文資訊回答問題。如果上下文中沒有足夠的資訊回答問題，請說明這一點。請用繁體中文回答。"""
            
            # 準備請求數據
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # 添加對話歷史（如果啟用）
            if self.query_config['enable_conversation_memory'] and self.conversation_history:
                messages = self._add_conversation_context(messages)
            
            request_data = {
                "model": self.llm_model_name,
                "messages": messages,
                "temperature": self.llm_temperature,
                "max_tokens": self.llm_max_tokens,
                "stream": False
            }
            
            # 發送請求
            response = requests.post(
                f"{self.llm_api_base}/chat/completions",
                json=request_data,
                headers={"Content-Type": "application/json"},
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if 'choices' in result and len(result['choices']) > 0:
                    answer = result['choices'][0]['message']['content'].strip()
                    print(f"💬 LLM 回答生成完成 ({len(answer)} 字符)")
                    return answer
                else:
                    print(f"❌ LLM 回應格式異常: {result}")
                    return "抱歉，生成回答時出現問題。"
            else:
                print(f"❌ LLM API 請求失敗: HTTP {response.status_code}")
                print(f"   錯誤信息: {response.text}")
                return "抱歉，無法連接到語言模型服務。"
                
        except Exception as e:
            print(f"❌ 生成回答時出錯: {e}")
            return "抱歉，生成回答時出現技術問題。"
    
    def _build_system_prompt(self) -> str:
        """構建系統提示"""
        return """你是一個專業的知識庫助手，專門回答基於企業文檔的問題。

你的特點：
1. 準確性：只基於提供的上下文資訊回答問題
2. 誠實性：如果上下文中沒有足夠資訊，會明確說明
3. 專業性：使用清晰、專業的語言
4. 有用性：提供實用和相關的資訊

回答格式：
- 直接回答問題的核心內容
- 必要時提供相關的背景資訊
- 如果需要，可以分點說明
- 用繁體中文回答

請避免：
- 編造不在上下文中的資訊
- 過於冗長的回答
- 不相關的內容"""
    
    def _add_conversation_context(self, messages: List[Dict]) -> List[Dict]:
        """添加對話上下文"""
        max_turns = self.query_config['max_conversation_turns']
        recent_history = self.conversation_history[-max_turns:]
        
        # 在系統提示後、用戶問題前插入對話歷史
        history_messages = []
        for turn in recent_history:
            history_messages.extend([
                {"role": "user", "content": turn.query},
                {"role": "assistant", "content": turn.response}
            ])
        
        # 合併消息：系統提示 + 歷史對話 + 當前問題
        return [messages[0]] + history_messages + [messages[1]]
    
    def _calculate_confidence(self, search_results: List[SearchResult], answer: str) -> float:
        """計算回答的置信度"""
        if not search_results:
            return 0.0
        
        # 基於搜索結果的平均相似度
        avg_similarity = sum(result.score for result in search_results) / len(search_results)
        
        # 基於回答長度的調整（太短或太長的回答可能品質較低）
        answer_length_factor = 1.0
        if len(answer) < 20:
            answer_length_factor = 0.7
        elif len(answer) > 1000:
            answer_length_factor = 0.9
        
        # 基於來源數量的調整
        source_count_factor = min(1.0, len(search_results) / 3)
        
        confidence = avg_similarity * answer_length_factor * source_count_factor
        return min(1.0, confidence)
    
    def _add_to_conversation_history(self, query: str, response: str, sources: List[SearchResult]):
        """添加到對話歷史"""
        from datetime import datetime
        
        turn = ConversationTurn(
            query=query,
            response=response,
            sources=sources,
            timestamp=datetime.now().isoformat()
        )
        
        self.conversation_history.append(turn)
        
        # 保持歷史記錄在限制範圍內
        max_turns = self.query_config['max_conversation_turns']
        if len(self.conversation_history) > max_turns:
            self.conversation_history = self.conversation_history[-max_turns:]
    
    def clear_conversation_history(self):
        """清空對話歷史"""
        self.conversation_history = []
        print("🗑️ 對話歷史已清空")
    
    def get_conversation_history(self) -> List[ConversationTurn]:
        """獲取對話歷史"""
        return self.conversation_history.copy()
    
    def get_related_concepts(self, query: str, max_concepts: int = 5) -> List[str]:
        """獲取相關概念建議"""
        if not self.query_config['enable_related_concepts']:
            return []
        
        try:
            # 搜索更多結果以找到相關概念
            search_results = self.vector_store.search(query, top_k=max_concepts * 2)
            
            concepts = set()
            for result in search_results:
                # 從標題和標籤中提取概念
                concepts.add(result.title)
                
                # 從元數據中提取標籤
                if 'tags' in result.metadata:
                    try:
                        tags = json.loads(result.metadata['tags'])
                        concepts.update(tags)
                    except:
                        pass
            
            # 排除查詢本身
            concepts.discard(query)
            
            return list(concepts)[:max_concepts]
            
        except Exception as e:
            print(f"❌ 獲取相關概念時出錯: {e}")
            return []
    
    def get_engine_status(self) -> Dict[str, Any]:
        """獲取引擎狀態"""
        vector_stats = self.vector_store.get_collection_stats()
        
        return {
            "vector_database": {
                "total_documents": vector_stats.get('total_documents', 0),
                "collection_name": vector_stats.get('collection_name', ''),
            },
            "llm_model": {
                "model_name": self.llm_model_name,
                "api_base": self.llm_api_base,
                "temperature": self.llm_temperature
            },
            "conversation": {
                "history_length": len(self.conversation_history),
                "memory_enabled": self.query_config['enable_conversation_memory']
            },
            "settings": {
                "max_chunks_per_query": self.rag_config['max_chunks_per_query'],
                "similarity_threshold": self.rag_config['similarity_threshold']
            }
        }


def main():
    """測試 RAG 查詢引擎"""
    import sys
    
    if len(sys.argv) < 2:
        print("使用方法:")
        print("  python rag_query_engine.py index <vault_path>  # 索引 vault")
        print("  python rag_query_engine.py query <question>   # 查詢問題")
        print("  python rag_query_engine.py interactive        # 互動模式")
        print("  python rag_query_engine.py status             # 顯示狀態")
        return
    
    engine = RAGQueryEngine()
    command = sys.argv[1]
    
    if command == "index" and len(sys.argv) == 3:
        vault_path = sys.argv[2]
        success = engine.index_vault(vault_path)
        print("✅ 索引完成" if success else "❌ 索引失敗")
    
    elif command == "query" and len(sys.argv) == 3:
        question = sys.argv[2]
        response = engine.query(question)
        
        print(f"\n❓ 問題: {response.query}")
        print("─" * 50)
        print(f"💡 回答: {response.answer}")
        print(f"⚡ 處理時間: {response.processing_time:.2f}秒")
        print(f"📊 置信度: {response.confidence:.2f}")
        
        if response.sources:
            print(f"\n📚 參考來源 ({len(response.sources)} 個):")
            for i, source in enumerate(response.sources, 1):
                print(f"  {i}. {source.title} (相似度: {source.score:.3f})")
    
    elif command == "interactive":
        print("🤖 進入互動查詢模式 (輸入 'exit' 結束)")
        print("─" * 50)
        
        while True:
            question = input("\n❓ 您的問題: ").strip()
            
            if question.lower() in ['exit', 'quit', '退出']:
                break
            
            if not question:
                continue
            
            response = engine.query(question)
            
            print(f"\n💡 回答: {response.answer}")
            
            if response.sources:
                print(f"\n📚 參考來源:")
                for i, source in enumerate(response.sources[:3], 1):
                    print(f"  {i}. {source.title}")
            
            # 顯示相關概念
            concepts = engine.get_related_concepts(question)
            if concepts:
                print(f"\n🔗 相關概念: {', '.join(concepts[:3])}")
    
    elif command == "status":
        status = engine.get_engine_status()
        print("📊 RAG 引擎狀態:")
        print(json.dumps(status, indent=2, ensure_ascii=False))
    
    else:
        print("❌ 無效的命令")


if __name__ == "__main__":
    main()

"""
嵌入向量客戶端 - 與 LM Studio 的 embedding API 交互
"""

import json
import time
import requests
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class EmbeddingResult:
    """嵌入結果數據結構"""
    text: str
    embedding: List[float]
    model: str
    usage: Dict[str, Any]


class EmbeddingClient:
    """LM Studio 嵌入向量客戶端"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化客戶端"""
        if config_path is None:
            import os
            config_path = os.path.join(os.path.dirname(__file__), 'rag_config.json')
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.embedding_config = self.config['embedding_model']
        self.api_base = self.embedding_config['api_base']
        self.model_name = self.embedding_config['model_name']
        self.max_tokens = self.embedding_config['max_tokens']
        
        # 設定請求會話
        self.session = requests.Session()
        self.timeout = 30
        
        # API 端點
        self.embeddings_url = f"{self.api_base}/embeddings"
        
        print(f"🔗 嵌入客戶端初始化完成")
        print(f"   API 端點: {self.embeddings_url}")
        print(f"   模型: {self.model_name}")
    
    def test_connection(self) -> bool:
        """測試與 LM Studio 的連接"""
        try:
            # 嘗試獲取模型列表
            models_url = f"{self.api_base}/models"
            response = self.session.get(models_url, timeout=self.timeout)
            
            if response.status_code == 200:
                models = response.json()
                print(f"✅ 連接成功！可用模型: {len(models.get('data', []))} 個")
                return True
            else:
                print(f"❌ 連接失敗: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ 連接測試失敗: {e}")
            return False
    
    def get_embedding(self, text: str) -> Optional[EmbeddingResult]:
        """獲取單個文本的嵌入向量"""
        try:
            # 檢查文本長度
            if len(text.strip()) == 0:
                print("⚠️ 空文本，跳過嵌入")
                return None
            
            # 截斷過長的文本
            if len(text) > self.max_tokens * 4:  # 大概估計 token 數
                text = text[:self.max_tokens * 4]
                print(f"⚠️ 文本過長，已截斷至 {len(text)} 字符")
            
            # 構建請求
            request_data = {
                "model": self.model_name,
                "input": text,
                "encoding_format": "float"
            }
            
            # 發送請求
            response = self.session.post(
                self.embeddings_url,
                json=request_data,
                headers={"Content-Type": "application/json"},
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if 'data' in result and len(result['data']) > 0:
                    embedding_data = result['data'][0]
                    
                    return EmbeddingResult(
                        text=text,
                        embedding=embedding_data['embedding'],
                        model=self.model_name,
                        usage=result.get('usage', {})
                    )
                else:
                    print(f"❌ API 返回格式異常: {result}")
                    return None
            else:
                print(f"❌ API 請求失敗: HTTP {response.status_code}")
                print(f"   錯誤信息: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ 獲取嵌入向量時出錯: {e}")
            return None
    
    def get_embeddings_batch(self, texts: List[str], batch_size: int = 10) -> List[EmbeddingResult]:
        """批量獲取嵌入向量"""
        print(f"🔄 開始批量處理 {len(texts)} 個文本，批次大小: {batch_size}")
        
        results = []
        total_processed = 0
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            print(f"   處理批次 {i//batch_size + 1}/{(len(texts) + batch_size - 1)//batch_size}")
            
            batch_results = []
            for j, text in enumerate(batch):
                print(f"      處理文本 {total_processed + j + 1}/{len(texts)}", end=" ")
                
                result = self.get_embedding(text)
                if result:
                    batch_results.append(result)
                    print("✅")
                else:
                    print("❌")
                
                # 適當延遲避免過載 API
                time.sleep(0.1)
            
            results.extend(batch_results)
            total_processed += len(batch)
            
            # 批次間稍作休息
            if i + batch_size < len(texts):
                time.sleep(0.5)
        
        print(f"✅ 批量處理完成！成功處理 {len(results)}/{len(texts)} 個文本")
        return results
    
    def get_query_embedding(self, query: str) -> Optional[List[float]]:
        """獲取查詢文本的嵌入向量（優化版本）"""
        result = self.get_embedding(query)
        return result.embedding if result else None
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """計算兩個嵌入向量的餘弦相似度"""
        try:
            import numpy as np
            
            # 轉換為 numpy 數組
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # 計算餘弦相似度
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except ImportError:
            print("⚠️ 需要安裝 numpy 來計算相似度")
            return 0.0
        except Exception as e:
            print(f"❌ 計算相似度時出錯: {e}")
            return 0.0
    
    def get_client_info(self) -> Dict[str, Any]:
        """獲取客戶端配置信息"""
        return {
            "api_base": self.api_base,
            "model_name": self.model_name,
            "max_tokens": self.max_tokens,
            "dimensions": self.embedding_config.get("dimensions", "未知"),
            "status": "已連接" if self.test_connection() else "未連接"
        }


def main():
    """測試嵌入客戶端"""
    client = EmbeddingClient()
    
    # 測試連接
    if not client.test_connection():
        print("❌ 無法連接到 LM Studio，請確保服務正在運行")
        return
    
    # 測試單個嵌入
    test_text = "這是一個測試文本，用於驗證嵌入功能是否正常工作。"
    print(f"\n🧪 測試文本: {test_text}")
    
    result = client.get_embedding(test_text)
    if result:
        print(f"✅ 嵌入成功！")
        print(f"   向量維度: {len(result.embedding)}")
        print(f"   模型: {result.model}")
        print(f"   使用量: {result.usage}")
        print(f"   向量前5維: {result.embedding[:5]}")
    else:
        print("❌ 嵌入失敗")
    
    # 測試批量嵌入
    test_texts = [
        "企業知識管理是什麼？",
        "如何建立有效的知識庫？",
        "RAG 系統的優勢有哪些？"
    ]
    
    print(f"\n🧪 測試批量嵌入: {len(test_texts)} 個文本")
    batch_results = client.get_embeddings_batch(test_texts, batch_size=2)
    
    print(f"批量處理結果: {len(batch_results)} 個成功")
    
    # 測試相似度計算
    if len(batch_results) >= 2:
        similarity = client.calculate_similarity(
            batch_results[0].embedding,
            batch_results[1].embedding
        )
        print(f"前兩個文本的相似度: {similarity:.4f}")
    
    # 顯示客戶端信息
    print(f"\n📊 客戶端信息:")
    info = client.get_client_info()
    for key, value in info.items():
        print(f"   {key}: {value}")


if __name__ == "__main__":
    main()

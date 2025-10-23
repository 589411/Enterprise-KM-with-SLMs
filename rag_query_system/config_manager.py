#!/usr/bin/env python3
"""
RAG 系統配置管理工具
"""

import json
import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any


class RAGConfigManager:
    """RAG 系統配置管理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), 'rag_config.json')
        
        self.config_path = config_path
        self.config = self.load_config()
    
    def load_config(self) -> Optional[Dict[str, Any]]:
        """載入配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"❌ 載入配置失敗: {e}")
            return None
    
    def save_config(self) -> bool:
        """保存配置"""
        if self.config is None:
            print("❌ 配置為空，無法保存")
            return False
            
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=4)
            print(f"✅ 配置已保存到: {self.config_path}")
            return True
        except Exception as e:
            print(f"❌ 保存配置失敗: {e}")
            return False
    
    def set_index_strategy(self, strategy: str) -> bool:
        """設定索引策略
        
        Args:
            strategy: 'full' 或 'incremental'
        """
        if self.config is None:
            print("❌ 配置為空，無法設定策略")
            return False
            
        if strategy.lower() == 'full':
            self.config['vector_store']['clear_before_index'] = True
            print("📝 索引策略已設定為: 完整重建模式")
            print("   • 每次索引時會清空現有資料庫")
            print("   • 適合用於部署到新主機")
            print("   • 確保資料一致性")
        
        elif strategy.lower() == 'incremental':
            self.config['vector_store']['clear_before_index'] = False
            print("📝 索引策略已設定為: 增量更新模式")
            print("   • 只處理新增或修改的檔案")
            print("   • 適合大型資料庫的日常更新")
            print("   • 節省處理時間")
        
        else:
            print("❌ 無效的策略，請使用 'full' 或 'incremental'")
            return False
        
        return self.save_config()
    
    def show_current_config(self) -> None:
        """顯示目前配置"""
        if not self.config:
            print("❌ 無法載入配置")
            return
        
        print("📋 目前 RAG 系統配置:")
        print("=" * 50)
        
        # 索引策略
        clear_before = self.config['vector_store'].get('clear_before_index', True)
        strategy = "完整重建模式" if clear_before else "增量更新模式"
        print(f"🔄 索引策略: {strategy}")
        
        # 嵌入模型
        embedding = self.config['embedding_model']
        print(f"📊 嵌入模型: {embedding['model_name']}")
        print(f"   API 端點: {embedding['api_base']}")
        
        # LLM 模型
        llm = self.config['llm_model']
        print(f"🤖 LLM 模型: {llm['model_name']}")
        print(f"   API 端點: {llm['api_base']}")
        
        # 向量資料庫
        vector_store = self.config['vector_store']
        print(f"🗄️ 向量資料庫: {vector_store['type']}")
        print(f"   持久化目錄: {vector_store['persist_directory']}")
        print(f"   集合名稱: {vector_store['collection_name']}")
        
        # RAG 設定
        rag = self.config['rag_system']
        print(f"📄 文檔分片大小: {rag['chunk_size']}")
        print(f"   重疊大小: {rag['chunk_overlap']}")
        print(f"   最大檢索片段: {rag['max_chunks_per_query']}")
    
    def update_model_endpoints(self, embedding_port: Optional[int] = None, llm_port: Optional[int] = None) -> bool:
        """更新模型 API 端點"""
        if self.config is None:
            print("❌ 配置為空，無法更新端點")
            return False
            
        if embedding_port:
            self.config['embedding_model']['api_base'] = f"http://127.0.0.1:{embedding_port}/v1"
            print(f"📊 嵌入模型端點已更新: http://127.0.0.1:{embedding_port}/v1")
        
        if llm_port:
            self.config['llm_model']['api_base'] = f"http://127.0.0.1:{llm_port}/v1"
            print(f"🤖 LLM 模型端點已更新: http://127.0.0.1:{llm_port}/v1")
        
        return self.save_config()
    
    def set_chunk_settings(self, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None) -> bool:
        """設定文檔分片設定"""
        if self.config is None:
            print("❌ 配置為空，無法設定分片設定")
            return False
            
        if chunk_size:
            self.config['rag_system']['chunk_size'] = chunk_size
            print(f"📄 文檔分片大小已設定為: {chunk_size}")
        
        if chunk_overlap:
            self.config['rag_system']['chunk_overlap'] = chunk_overlap
            print(f"📄 文檔重疊大小已設定為: {chunk_overlap}")
        
        return self.save_config()


def main():
    """命令行介面"""
    if len(sys.argv) < 2:
        print("RAG 系統配置管理工具")
        print("=" * 30)
        print("用法:")
        print("  python config_manager.py show                          # 顯示目前配置")
        print("  python config_manager.py strategy <full|incremental>   # 設定索引策略")
        print("  python config_manager.py endpoint --embedding <port>   # 設定嵌入模型端點")
        print("  python config_manager.py endpoint --llm <port>         # 設定 LLM 模型端點")
        print("  python config_manager.py chunk --size <size>           # 設定分片大小")
        print("  python config_manager.py chunk --overlap <overlap>     # 設定重疊大小")
        print()
        print("範例:")
        print("  python config_manager.py strategy full")
        print("  python config_manager.py strategy incremental")
        print("  python config_manager.py endpoint --embedding 1234")
        return
    
    command = sys.argv[1]
    manager = RAGConfigManager()
    
    if command == "show":
        manager.show_current_config()
    
    elif command == "strategy" and len(sys.argv) >= 3:
        strategy = sys.argv[2]
        manager.set_index_strategy(strategy)
    
    elif command == "endpoint":
        embedding_port = None
        llm_port = None
        
        # 解析端點參數
        for i, arg in enumerate(sys.argv[2:], 2):
            if arg == "--embedding" and i + 1 < len(sys.argv):
                embedding_port = int(sys.argv[i + 1])
            elif arg == "--llm" and i + 1 < len(sys.argv):
                llm_port = int(sys.argv[i + 1])
        
        manager.update_model_endpoints(embedding_port, llm_port)
    
    elif command == "chunk":
        chunk_size = None
        chunk_overlap = None
        
        # 解析分片參數
        for i, arg in enumerate(sys.argv[2:], 2):
            if arg == "--size" and i + 1 < len(sys.argv):
                chunk_size = int(sys.argv[i + 1])
            elif arg == "--overlap" and i + 1 < len(sys.argv):
                chunk_overlap = int(sys.argv[i + 1])
        
        manager.set_chunk_settings(chunk_size, chunk_overlap)
    
    else:
        print("❌ 無效的命令，請使用 --help 查看用法")


if __name__ == "__main__":
    main()

"""
Vault 索引器 - 解析 Obsidian vault 並提取內容用於向量化
"""

import os
import re
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class VaultDocument:
    """Vault 文檔數據結構"""
    path: str
    title: str
    content: str
    metadata: Dict
    links: List[str]
    tags: List[str]
    folder: str
    priority: int


class VaultIndexer:
    """Obsidian Vault 索引器"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化索引器"""
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), 'rag_config.json')
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.vault_config = self.config['vault_processing']
        self.priority_folders = self.vault_config['priority_folders']
        self.exclude_folders = self.vault_config['exclude_folders']
    
    def index_vault(self, vault_path: str) -> List[VaultDocument]:
        """索引整個 vault"""
        print(f"🔍 開始索引 Vault: {vault_path}")
        
        documents = []
        vault_path_obj = Path(vault_path)
        
        if not vault_path_obj.exists():
            raise FileNotFoundError(f"Vault 路徑不存在: {vault_path}")
        
        # 遞歸遍歷所有 .md 文件
        for md_file in vault_path_obj.rglob("*.md"):
            if self._should_exclude_file(md_file):
                continue
            
            try:
                doc = self._parse_markdown_file(md_file, vault_path_obj)
                if doc and doc.content.strip():  # 只保留有內容的文件
                    documents.append(doc)
                    print(f"  ✅ 已索引: {doc.title}")
            except Exception as e:
                print(f"  ❌ 解析失敗: {md_file.name} - {e}")
        
        # 按優先級排序
        documents.sort(key=lambda x: x.priority, reverse=True)
        
        print(f"📄 總共索引了 {len(documents)} 個文檔")
        return documents
    
    def _should_exclude_file(self, file_path: Path) -> bool:
        """檢查是否應該排除此文件"""
        # 檢查是否在排除的文件夾中
        for exclude_folder in self.exclude_folders:
            if exclude_folder in file_path.parts:
                return True
        
        # 排除隱藏文件
        if file_path.name.startswith('.'):
            return True
        
        return False
    
    def _parse_markdown_file(self, file_path: Path, vault_root: Path) -> Optional[VaultDocument]:
        """解析單個 Markdown 文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取元數據
            metadata, content_without_frontmatter = self._extract_frontmatter(content)
            
            # 提取標題
            title = self._extract_title(file_path.stem, content_without_frontmatter)
            
            # 提取連結
            links = self._extract_links(content_without_frontmatter)
            
            # 提取標籤
            tags = self._extract_tags(content_without_frontmatter, metadata)
            
            # 獲取相對路徑和文件夾
            relative_path = str(file_path.relative_to(vault_root))
            folder = file_path.parent.name
            
            # 計算優先級
            priority = self._calculate_priority(folder, file_path)
            
            return VaultDocument(
                path=relative_path,
                title=title,
                content=self._clean_content(content_without_frontmatter),
                metadata=metadata,
                links=links,
                tags=tags,
                folder=folder,
                priority=priority
            )
            
        except Exception as e:
            print(f"解析文件時出錯 {file_path}: {e}")
            return None
    
    def _extract_frontmatter(self, content: str) -> Tuple[Dict, str]:
        """提取 YAML frontmatter"""
        frontmatter_pattern = r'^---\n(.*?)\n---\n'
        match = re.match(frontmatter_pattern, content, re.DOTALL)
        
        if match:
            try:
                import yaml
                metadata = yaml.safe_load(match.group(1)) or {}
                content_without_frontmatter = content[match.end():]
                return metadata, content_without_frontmatter
            except ImportError:
                print("警告: 需要安裝 PyYAML 來解析 frontmatter")
                return {}, content
            except Exception as e:
                print(f"解析 frontmatter 時出錯: {e}")
                return {}, content
        
        return {}, content
    
    def _extract_title(self, filename: str, content: str) -> str:
        """提取文檔標題"""
        # 首先嘗試從內容中找到第一個 H1 標題
        h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if h1_match:
            return h1_match.group(1).strip()
        
        # 如果沒有 H1，使用文件名
        return filename.replace('_', ' ').replace('-', ' ')
    
    def _extract_links(self, content: str) -> List[str]:
        """提取內部連結"""
        if not self.vault_config['preserve_links']:
            return []
        
        # 匹配 [[連結]] 格式
        links = re.findall(r'\[\[([^\]]+)\]\]', content)
        
        # 清理連結（移除別名）
        cleaned_links = []
        for link in links:
            if '|' in link:
                link = link.split('|')[0]
            cleaned_links.append(link.strip())
        
        return list(set(cleaned_links))  # 去重
    
    def _extract_tags(self, content: str, metadata: Dict) -> List[str]:
        """提取標籤"""
        tags = set()
        
        # 從 frontmatter 中提取標籤
        if 'tags' in metadata:
            if isinstance(metadata['tags'], list):
                tags.update(metadata['tags'])
            elif isinstance(metadata['tags'], str):
                tags.add(metadata['tags'])
        
        # 從內容中提取 #標籤
        content_tags = re.findall(r'#([a-zA-Z\u4e00-\u9fff][a-zA-Z0-9\u4e00-\u9fff_-]*)', content)
        tags.update(content_tags)
        
        return list(tags)
    
    def _calculate_priority(self, folder: str, file_path: Path) -> int:
        """計算文檔優先級"""
        # 根據文件夾設定優先級
        for i, priority_folder in enumerate(self.priority_folders):
            if priority_folder in str(file_path):
                return len(self.priority_folders) - i + 10
        
        # 根據文件名設定特殊優先級
        filename = file_path.stem.lower()
        if any(keyword in filename for keyword in ['索引', 'index', '目錄', 'toc']):
            return 15
        
        if any(keyword in filename for keyword in ['重要', 'important', '關鍵', 'key']):
            return 8
        
        return 5  # 默認優先級
    
    def _clean_content(self, content: str) -> str:
        """清理內容，移除不必要的格式"""
        # 移除過多的空行
        content = re.sub(r'\n\s*\n', '\n\n', content)
        
        # 保留基本的 Markdown 格式，但清理一些特殊標記
        # 移除 Obsidian 特有的標記，如 %%註釋%%
        content = re.sub(r'%%.*?%%', '', content, flags=re.DOTALL)
        
        # 移除過多的空白
        content = re.sub(r'[ \t]+', ' ', content)
        
        return content.strip()
    
    def get_vault_statistics(self, documents: List[VaultDocument]) -> Dict:
        """獲取 vault 統計信息"""
        stats = {
            'total_documents': len(documents),
            'total_content_length': sum(len(doc.content) for doc in documents),
            'documents_by_folder': {},
            'documents_by_priority': {},
            'total_links': sum(len(doc.links) for doc in documents),
            'total_tags': len(set(tag for doc in documents for tag in doc.tags)),
            'unique_tags': list(set(tag for doc in documents for tag in doc.tags))
        }
        
        # 按文件夾統計
        for doc in documents:
            folder = doc.folder
            if folder not in stats['documents_by_folder']:
                stats['documents_by_folder'][folder] = 0
            stats['documents_by_folder'][folder] += 1
        
        # 按優先級統計
        for doc in documents:
            priority = doc.priority
            if priority not in stats['documents_by_priority']:
                stats['documents_by_priority'][priority] = 0
            stats['documents_by_priority'][priority] += 1
        
        return stats


def main():
    """測試索引器"""
    import sys
    
    if len(sys.argv) != 2:
        print("使用方法: python vault_indexer.py <vault_path>")
        return
    
    vault_path = sys.argv[1]
    indexer = VaultIndexer()
    
    try:
        documents = indexer.index_vault(vault_path)
        stats = indexer.get_vault_statistics(documents)
        
        print("\n📊 Vault 統計信息:")
        print(f"總文檔數: {stats['total_documents']}")
        print(f"總內容長度: {stats['total_content_length']:,} 字符")
        print(f"總連結數: {stats['total_links']}")
        print(f"總標籤數: {stats['total_tags']}")
        
        print("\n📁 按文件夾分布:")
        for folder, count in stats['documents_by_folder'].items():
            print(f"  {folder}: {count} 個文檔")
        
        print("\n🏆 按優先級分布:")
        for priority, count in sorted(stats['documents_by_priority'].items(), reverse=True):
            print(f"  優先級 {priority}: {count} 個文檔")
        
        # 顯示前 5 個高優先級文檔
        print("\n⭐ 高優先級文檔:")
        for doc in documents[:5]:
            print(f"  {doc.title} (優先級: {doc.priority}, 文件夾: {doc.folder})")
    
    except Exception as e:
        print(f"❌ 索引失敗: {e}")


if __name__ == "__main__":
    main()

"""
企業知識庫智慧整理策略模組
針對 SLM 設計的多階段文件分析和整理系統
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
from collections import defaultdict, Counter

@dataclass
class DocumentAnalysis:
    """文件分析結果結構"""
    document_type: str  # 手冊、報告、政策、流程等
    main_topics: List[str]  # 主要主題
    key_concepts: List[str]  # 關鍵概念
    organizational_units: List[str]  # 組織單位
    processes: List[str]  # 流程
    standards: List[str]  # 標準規範
    roles_responsibilities: List[str]  # 角色職責
    technical_terms: List[str]  # 技術術語

@dataclass
class ChunkAnalysis:
    """文本塊分析結果"""
    chunk_id: str
    content: str
    analysis: DocumentAnalysis
    importance_score: float  # 重要性評分 0-10
    content_type: str  # 目錄、內容、程序、表格等
    relationships: List[str]  # 與其他chunks的關係

class IntelligentDocumentProcessor:
    """智慧文件處理器"""
    
    def __init__(self, model_config: Dict[str, Any]):
        self.model_config = model_config
        self.analysis_prompts = self._load_analysis_prompts()
    
    def _load_analysis_prompts(self) -> Dict[str, str]:
        """載入各種分析提示詞"""
        return {
            "document_classification": """
你是一個企業文件分析專家。請分析以下文件片段，識別：

1. 文件類型（手冊、報告、政策、流程、規範等）
2. 主要主題（3-5個）
3. 關鍵概念（5-10個重要概念）
4. 組織單位（部門、職位、角色）
5. 流程步驟
6. 標準規範
7. 技術術語

請以JSON格式回答：
{
  "document_type": "文件類型",
  "main_topics": ["主題1", "主題2"],
  "key_concepts": ["概念1", "概念2"],
  "organizational_units": ["單位1", "單位2"],
  "processes": ["流程1", "流程2"],
  "standards": ["標準1", "標準2"],
  "roles_responsibilities": ["角色1", "角色2"],
  "technical_terms": ["術語1", "術語2"]
}

文件內容：
""",
            
            "chunk_importance": """
你是文件重要性評估專家。請評估以下文本塊的重要性（0-10分）：

評估標準：
- 是否包含核心概念或定義？
- 是否描述重要流程或程序？
- 是否涉及關鍵職責或決策？
- 是否包含重要數據或標準？
- 對整體文件理解的重要程度？

請回答一個0-10的數字，並簡述理由。

文本內容：
""",
            
            "content_categorization": """
請識別以下文本塊的內容類型：

可能類型：
- 目錄/索引
- 政策聲明
- 流程描述
- 職責定義
- 技術規範
- 表格數據
- 案例說明
- 附錄資料

請回答內容類型並簡述原因。

文本內容：
""",
            
            "concept_extraction": """
你是概念提取專家。請從以下文本中提取：

1. 專業術語和定義
2. 重要概念和其解釋
3. 流程步驟
4. 標準要求

請以以下格式回答：
術語："術語名" - 定義
概念："概念名" - 解釋
流程："流程名" - 步驟描述
標準："標準名" - 要求描述

文本內容：
""",
            
            "relationship_analysis": """
分析此文本塊與其他內容的關係：

1. 前置條件（需要先了解什麼）
2. 後續內容（接下來會談到什麼）
3. 相關概念（與哪些概念有關）
4. 依賴關係（依賴於哪些其他部分）

請簡潔地列出這些關係。

文本內容：
"""
        }
    
    def analyze_document_structure(self, chunks: List[str], doc_name: str) -> Tuple[List[ChunkAnalysis], DocumentAnalysis]:
        """分析文件結構和每個文本塊"""
        print(f"🔍 開始智慧分析文件：{doc_name}")
        
        chunk_analyses = []
        overall_analysis = DocumentAnalysis(
            document_type="",
            main_topics=[],
            key_concepts=[],
            organizational_units=[],
            processes=[],
            standards=[],
            roles_responsibilities=[],
            technical_terms=[]
        )
        
        # 階段1：分析每個文本塊
        print("   📋 階段1：分析各文本塊...")
        for i, chunk in enumerate(chunks):
            chunk_analysis = self._analyze_single_chunk(chunk, f"chunk_{i+1}")
            chunk_analyses.append(chunk_analysis)
            
            # 累積到整體分析
            self._accumulate_analysis(overall_analysis, chunk_analysis.analysis)
        
        # 階段2：整合分析結果
        print("   🔗 階段2：整合分析結果...")
        overall_analysis = self._consolidate_analysis(overall_analysis)
        
        # 階段3：建立關係網路
        print("   🌐 階段3：建立概念關係...")
        chunk_analyses = self._analyze_relationships(chunk_analyses)
        
        return chunk_analyses, overall_analysis
    
    def _analyze_single_chunk(self, chunk: str, chunk_id: str) -> ChunkAnalysis:
        """分析單一文本塊"""
        from doc_to_rag_pipeline.main import call_slm_for_task
        
        # 1. 文件分類分析
        classification_prompt = self.analysis_prompts["document_classification"] + chunk
        classification_result = call_slm_for_task(
            self.model_config['api_base'],
            self.model_config['model_identifier'],
            "你是專業的企業文件分析專家，擅長識別文件類型和提取關鍵信息。",
            classification_prompt
        )
        
        # 2. 重要性評分
        importance_prompt = self.analysis_prompts["chunk_importance"] + chunk
        importance_result = call_slm_for_task(
            self.model_config['api_base'],
            self.model_config['model_identifier'],
            "你是文件重要性評估專家。",
            importance_prompt
        )
        
        # 3. 內容類型識別
        category_prompt = self.analysis_prompts["content_categorization"] + chunk
        category_result = call_slm_for_task(
            self.model_config['api_base'],
            self.model_config['model_identifier'],
            "你是內容分類專家。",
            category_prompt
        )
        
        # 解析結果
        analysis = self._parse_classification_result(classification_result)
        importance_score = self._parse_importance_score(importance_result)
        content_type = self._parse_content_type(category_result)
        
        return ChunkAnalysis(
            chunk_id=chunk_id,
            content=chunk,
            analysis=analysis,
            importance_score=importance_score,
            content_type=content_type,
            relationships=[]
        )
    
    def _parse_classification_result(self, result: str) -> DocumentAnalysis:
        """解析分類結果"""
        try:
            # 嘗試解析JSON
            if '{' in result and '}' in result:
                json_part = result[result.find('{'):result.rfind('}')+1]
                data = json.loads(json_part)
                return DocumentAnalysis(
                    document_type=data.get("document_type", ""),
                    main_topics=data.get("main_topics", []),
                    key_concepts=data.get("key_concepts", []),
                    organizational_units=data.get("organizational_units", []),
                    processes=data.get("processes", []),
                    standards=data.get("standards", []),
                    roles_responsibilities=data.get("roles_responsibilities", []),
                    technical_terms=data.get("technical_terms", [])
                )
        except:
            pass
        
        # 降級處理：使用正則表達式提取
        return self._fallback_parse(result)
    
    def _parse_importance_score(self, result: str) -> float:
        """解析重要性評分"""
        # 尋找數字
        import re
        numbers = re.findall(r'\b(\d+(?:\.\d+)?)\b', result)
        for num in numbers:
            score = float(num)
            if 0 <= score <= 10:
                return score
        return 5.0  # 預設中等重要性
    
    def _parse_content_type(self, result: str) -> str:
        """解析內容類型"""
        types = ["目錄", "政策", "流程", "職責", "規範", "表格", "案例", "附錄"]
        for t in types:
            if t in result:
                return t
        return "一般內容"
    
    def _fallback_parse(self, text: str) -> DocumentAnalysis:
        """降級解析方法"""
        # 使用關鍵字匹配
        analysis = DocumentAnalysis("", [], [], [], [], [], [], [])
        
        # 文件類型
        if any(word in text for word in ["手冊", "管理手冊"]):
            analysis.document_type = "管理手冊"
        elif "報告" in text:
            analysis.document_type = "報告"
        elif "政策" in text:
            analysis.document_type = "政策文件"
        else:
            analysis.document_type = "一般文件"
        
        # 提取組織單位
        org_patterns = [r"([^，。\s]{2,6}(?:部|廠|處|科|組|課))", r"([^，。\s]{2,6}(?:經理|主任|負責人))"]
        for pattern in org_patterns:
            matches = re.findall(pattern, text)
            analysis.organizational_units.extend(matches)
        
        return analysis
    
    def _accumulate_analysis(self, overall: DocumentAnalysis, chunk_analysis: DocumentAnalysis):
        """累積分析結果"""
        if chunk_analysis.document_type and not overall.document_type:
            overall.document_type = chunk_analysis.document_type
        
        overall.main_topics.extend(chunk_analysis.main_topics)
        overall.key_concepts.extend(chunk_analysis.key_concepts)
        overall.organizational_units.extend(chunk_analysis.organizational_units)
        overall.processes.extend(chunk_analysis.processes)
        overall.standards.extend(chunk_analysis.standards)
        overall.roles_responsibilities.extend(chunk_analysis.roles_responsibilities)
        overall.technical_terms.extend(chunk_analysis.technical_terms)
    
    def _consolidate_analysis(self, analysis: DocumentAnalysis) -> DocumentAnalysis:
        """整合並去重分析結果"""
        # 去重並按頻率排序
        analysis.main_topics = self._deduplicate_and_rank(analysis.main_topics)[:5]
        analysis.key_concepts = self._deduplicate_and_rank(analysis.key_concepts)[:15]
        analysis.organizational_units = self._deduplicate_and_rank(analysis.organizational_units)[:10]
        analysis.processes = self._deduplicate_and_rank(analysis.processes)[:10]
        analysis.standards = self._deduplicate_and_rank(analysis.standards)[:10]
        analysis.roles_responsibilities = self._deduplicate_and_rank(analysis.roles_responsibilities)[:10]
        analysis.technical_terms = self._deduplicate_and_rank(analysis.technical_terms)[:20]
        
        return analysis
    
    def _deduplicate_and_rank(self, items: List[str]) -> List[str]:
        """去重並按頻率排序"""
        if not items:
            return []
        
        # 清理和標準化
        cleaned_items = []
        for item in items:
            cleaned = item.strip().replace("、", "").replace("，", "")
            if len(cleaned) > 1 and cleaned not in cleaned_items:
                cleaned_items.append(cleaned)
        
        # 按長度和重要性排序（較長的通常更具體）
        return sorted(set(cleaned_items), key=lambda x: (-len(x), x))
    
    def _analyze_relationships(self, chunk_analyses: List[ChunkAnalysis]) -> List[ChunkAnalysis]:
        """分析文本塊之間的關係"""
        from doc_to_rag_pipeline.main import call_slm_for_task
        
        for i, chunk_analysis in enumerate(chunk_analyses):
            if chunk_analysis.importance_score < 3:  # 跳過不重要的塊
                continue
            
            # 構建上下文
            context_chunks = []
            start = max(0, i-2)
            end = min(len(chunk_analyses), i+3)
            
            for j in range(start, end):
                if j != i:
                    context_chunks.append(f"Chunk {j+1}: {chunk_analyses[j].content[:100]}...")
            
            context = "\n".join(context_chunks)
            relationship_prompt = self.analysis_prompts["relationship_analysis"]
            full_prompt = f"{relationship_prompt}\n\n相關上下文：\n{context}\n\n當前文本：\n{chunk_analysis.content}"
            
            relationship_result = call_slm_for_task(
                self.model_config['api_base'],
                self.model_config['model_identifier'],
                "你是文件關係分析專家。",
                full_prompt
            )
            
            # 解析關係
            relationships = self._parse_relationships(relationship_result)
            chunk_analysis.relationships = relationships
        
        return chunk_analyses
    
    def _parse_relationships(self, result: str) -> List[str]:
        """解析關係描述"""
        relationships = []
        lines = result.split('\n')
        for line in lines:
            line = line.strip()
            if line and len(line) > 5:
                relationships.append(line)
        return relationships[:5]  # 限制數量


class ObsidianKnowledgeBuilder:
    """Obsidian 知識庫建構器"""
    
    def __init__(self, project_path: Path, model_config: Dict[str, Any]):
        self.project_path = project_path
        self.model_config = model_config
        self.processor = IntelligentDocumentProcessor(model_config)
    
    def build_intelligent_knowledge_base(self, doc_path: Path, content: str, chunks: List[str]) -> bool:
        """建構智慧知識庫"""
        print(f"🧠 開始建構智慧知識庫：{doc_path.name}")
        
        # 階段1：智慧分析
        chunk_analyses, overall_analysis = self.processor.analyze_document_structure(chunks, doc_path.name)
        
        # 階段2：生成結構化知識庫
        print("   📚 階段2：生成結構化知識庫...")
        
        vault_dir = self.project_path / "obsidian_vault"
        
        # 2.1 生成概念詞典
        self._create_concept_dictionary(vault_dir, overall_analysis)
        
        # 2.2 生成主題地圖
        self._create_topic_map(vault_dir, overall_analysis, chunk_analyses)
        
        # 2.3 生成流程圖
        self._create_process_map(vault_dir, overall_analysis)
        
        # 2.4 生成組織架構
        self._create_organization_structure(vault_dir, overall_analysis)
        
        # 2.5 生成智慧筆記
        self._create_intelligent_notes(vault_dir, chunk_analyses, doc_path.name)
        
        # 2.6 生成主索引
        self._create_master_index(vault_dir, overall_analysis, doc_path.name)
        
        print("✅ 智慧知識庫建構完成！")
        return True
    
    def _create_concept_dictionary(self, vault_dir: Path, analysis: DocumentAnalysis):
        """創建概念詞典"""
        concept_dir = vault_dir / "01-概念"
        concept_dir.mkdir(parents=True, exist_ok=True)
        
        # 合併所有概念
        all_concepts = analysis.key_concepts + analysis.technical_terms
        
        for concept in all_concepts:
            if len(concept.strip()) < 2:
                continue
                
            concept_file = concept_dir / f"{self._sanitize_filename(concept)}.md"
            
            # 使用 SLM 生成概念解釋
            concept_content = self._generate_concept_explanation(concept, analysis)
            
            with open(concept_file, 'w', encoding='utf-8') as f:
                f.write(concept_content)
    
    def _generate_concept_explanation(self, concept: str, analysis: DocumentAnalysis) -> str:
        """生成概念解釋"""
        from doc_to_rag_pipeline.main import call_slm_for_task
        
        prompt = f"""
請為企業文件中的概念「{concept}」創建一個專業的解釋文件。

文件背景：
- 文件類型：{analysis.document_type}
- 主要主題：{', '.join(analysis.main_topics)}
- 相關組織：{', '.join(analysis.organizational_units)}

請包含：
1. 概念定義
2. 在此企業文件中的作用
3. 相關術語和概念
4. 應用場景

使用 Markdown 格式，專業但易懂。
        """
        
        explanation = call_slm_for_task(
            self.model_config['api_base'],
            self.model_config['model_identifier'],
            "你是企業管理專家，擅長解釋複雜概念。",
            prompt
        )
        
        # 構建完整的概念文件
        content = f"""---
title: "{concept}"
type: "概念"
category: "企業知識"
tags: [{', '.join([f'"{tag}"' for tag in analysis.main_topics[:3]])}]
---

# {concept}

{explanation}

## 相關概念

"""
        
        # 添加相關概念連結
        related_concepts = [c for c in analysis.key_concepts if c != concept][:5]
        for related in related_concepts:
            content += f"- [[{self._sanitize_filename(related)}]]\n"
        
        content += f"""

## 來源文件

- 文件類型：{analysis.document_type}
- 主要領域：{', '.join(analysis.main_topics)}

---
*此概念解釋由智慧系統自動生成*
"""
        
        return content
    
    def _sanitize_filename(self, name: str) -> str:
        """清理檔案名稱"""
        import re
        name = re.sub(r'[\\/*?:"<>|]', "", name)
        name = name.replace(" ", "_").replace("　", "_")
        return name[:50]  # 限制長度
    
    def _create_topic_map(self, vault_dir: Path, analysis: DocumentAnalysis, chunk_analyses: List[ChunkAnalysis]):
        """創建主題地圖"""
        map_dir = vault_dir / "02-重點整理"
        map_dir.mkdir(parents=True, exist_ok=True)
        
        topic_map_file = map_dir / "主題地圖.md"
        
        content = f"""---
title: "主題地圖"
type: "主題地圖"
created: "{Path(__file__).stat().st_mtime}"
---

# 📊 主題地圖

## 文件類型
**{analysis.document_type}**

## 🎯 主要主題

"""
        
        for i, topic in enumerate(analysis.main_topics, 1):
            content += f"{i}. **{topic}**\n"
            
            # 找到相關的高重要性文本塊
            related_chunks = [ca for ca in chunk_analyses 
                            if ca.importance_score >= 7 and topic.lower() in ca.content.lower()]
            
            if related_chunks:
                content += f"   - 相關內容：{len(related_chunks)} 個重要段落\n"
                for chunk in related_chunks[:3]:  # 只顯示前3個
                    content += f"   - [[筆記_{chunk.chunk_id.split('_')[1]}]]\n"
            content += "\n"
        
        content += """
## 🔗 概念網路

```mermaid
graph TD
"""
        
        # 生成概念關係圖
        concepts = analysis.key_concepts[:8]  # 限制數量避免太複雜
        for i, concept in enumerate(concepts):
            safe_name = self._sanitize_filename(concept)
            content += f"    {safe_name}[{concept}]\n"
            
            # 添加一些連結
            if i > 0:
                prev_concept = self._sanitize_filename(concepts[i-1])
                content += f"    {prev_concept} --> {safe_name}\n"
        
        content += "```\n"
        
        with open(topic_map_file, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _create_process_map(self, vault_dir: Path, analysis: DocumentAnalysis):
        """創建流程圖"""
        if not analysis.processes:
            return
            
        process_dir = vault_dir / "02-重點整理"
        process_file = process_dir / "流程地圖.md"
        
        content = f"""---
title: "流程地圖"
type: "流程圖"
---

# 🔄 流程地圖

## 識別的流程

"""
        
        for i, process in enumerate(analysis.processes, 1):
            content += f"{i}. **{process}**\n"
        
        with open(process_file, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _create_organization_structure(self, vault_dir: Path, analysis: DocumentAnalysis):
        """創建組織架構"""
        if not analysis.organizational_units:
            return
            
        org_dir = vault_dir / "02-重點整理"
        org_file = org_dir / "組織架構.md"
        
        content = f"""---
title: "組織架構"
type: "組織圖"
---

# 🏢 組織架構

## 識別的組織單位

"""
        
        for unit in analysis.organizational_units:
            content += f"- **{unit}**\n"
        
        content += """

## 角色與職責

"""
        
        for role in analysis.roles_responsibilities:
            content += f"- {role}\n"
        
        with open(org_file, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _create_intelligent_notes(self, vault_dir: Path, chunk_analyses: List[ChunkAnalysis], doc_name: str):
        """創建智慧筆記"""
        notes_dir = vault_dir / "03-原始文件"
        notes_dir.mkdir(parents=True, exist_ok=True)
        
        # 按重要性分組
        high_importance = [ca for ca in chunk_analyses if ca.importance_score >= 8]
        medium_importance = [ca for ca in chunk_analyses if 5 <= ca.importance_score < 8]
        
        # 創建重要內容筆記
        if high_importance:
            important_file = notes_dir / f"{self._sanitize_filename(doc_name)}_重要內容.md"
            self._create_importance_based_note(important_file, high_importance, "重要內容")
        
        # 創建一般內容筆記
        if medium_importance:
            general_file = notes_dir / f"{self._sanitize_filename(doc_name)}_一般內容.md"
            self._create_importance_based_note(general_file, medium_importance, "一般內容")
    
    def _create_importance_based_note(self, file_path: Path, chunk_analyses: List[ChunkAnalysis], category: str):
        """創建基於重要性的筆記"""
        content = f"""---
title: "{file_path.stem}"
type: "{category}"
importance: "high" if "重要" in category else "medium"
---

# {category}

"""
        
        for i, chunk_analysis in enumerate(chunk_analyses, 1):
            content += f"""
## 段落 {i} (重要性: {chunk_analysis.importance_score:.1f}/10)

**內容類型**: {chunk_analysis.content_type}

{chunk_analysis.content}

"""
            
            if chunk_analysis.relationships:
                content += "**關係分析**:\n"
                for rel in chunk_analysis.relationships:
                    content += f"- {rel}\n"
                content += "\n"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _create_master_index(self, vault_dir: Path, analysis: DocumentAnalysis, doc_name: str):
        """創建主索引"""
        index_dir = vault_dir / "00-索引"
        index_dir.mkdir(parents=True, exist_ok=True)
        
        index_file = index_dir / "智慧索引.md"
        
        content = f"""---
title: "智慧知識庫索引"
type: "主索引"
generated: "智慧系統"
---

# 🧠 智慧知識庫索引

## 📄 文件信息
- **文件名稱**: {doc_name}
- **文件類型**: {analysis.document_type}
- **處理日期**: {Path(__file__).stat().st_mtime}

## 🎯 核心主題 ({len(analysis.main_topics)})
"""
        
        for topic in analysis.main_topics:
            content += f"- [[{self._sanitize_filename(topic)}]]\n"
        
        content += f"""

## 🔑 關鍵概念 ({len(analysis.key_concepts)})
"""
        
        for concept in analysis.key_concepts:
            content += f"- [[{self._sanitize_filename(concept)}]]\n"
        
        content += f"""

## 🏢 組織架構 ({len(analysis.organizational_units)})
"""
        
        for unit in analysis.organizational_units:
            content += f"- {unit}\n"
        
        content += f"""

## 📋 流程清單 ({len(analysis.processes)})
"""
        
        for process in analysis.processes:
            content += f"- {process}\n"
        
        content += f"""

## 📊 統計摘要
- 主題數量: {len(analysis.main_topics)}
- 概念數量: {len(analysis.key_concepts)}
- 組織單位: {len(analysis.organizational_units)}
- 流程數量: {len(analysis.processes)}
- 技術術語: {len(analysis.technical_terms)}

---
*由智慧文件分析系統自動生成*
"""
        
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(content)

# 使用範例
def demonstrate_intelligent_processing():
    """演示智慧處理功能"""
    print("智慧文件整理策略演示")
    print("=" * 50)
    
    # 這將整合到主要的處理流程中
    pass

"""
批量文件處理模組 - 修復多文件處理問題
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
import shutil

def enhanced_batch_process_documents(project_path: Path, doc_files: List[Path], 
                                   file_content_cache: Dict[Path, str], 
                                   model_config: Dict[str, Any], 
                                   system_instruction: Optional[str] = None,
                                   processing_mode: str = "individual") -> bool:
    """
    改進的批量文件處理函數
    
    Args:
        project_path: 專案路徑
        doc_files: 要處理的文件列表
        file_content_cache: 文件內容緩存
        model_config: 模型配置
        system_instruction: 系統指令
        processing_mode: 處理模式 ("individual" 或 "unified")
    
    Returns:
        bool: 處理是否成功
    """
    
    vault_dir = project_path / "obsidian_vault"
    concept_dir = vault_dir / "01-概念"
    summary_dir = vault_dir / "02-重點整理"
    original_dir = vault_dir / "03-原始文件"
    
    # 確保目錄存在
    for dir_path in [vault_dir, concept_dir, summary_dir, original_dir]:
        dir_path.mkdir(parents=True, exist_ok=True)
    
    print(f"🚀 開始批量處理 {len(doc_files)} 個文件...")
    print(f"📊 處理模式: {'統一分析' if processing_mode == 'unified' else '獨立處理'}")
    
    successful_files = []
    failed_files = []
    all_concepts = set()  # 收集所有概念
    all_relationships = []  # 收集所有關係
    
    if processing_mode == "unified":
        # 統一分析模式：將所有文件作為一個整體來分析概念關係
        return _unified_processing(project_path, doc_files, file_content_cache, 
                                 model_config, system_instruction)
    else:
        # 獨立處理模式：每個文件獨立處理，但建立跨文件連結
        return _individual_processing(project_path, doc_files, file_content_cache,
                                    model_config, system_instruction)


def _individual_processing(project_path: Path, doc_files: List[Path], 
                          file_content_cache: Dict[Path, str],
                          model_config: Dict[str, Any], 
                          system_instruction: Optional[str]) -> bool:
    """
    獨立處理模式：每個文件單獨處理，但建立跨文件連結
    """
    from main import call_slm_for_task, sanitize_filename
    
    vault_dir = project_path / "obsidian_vault"
    concept_dir = vault_dir / "01-概念"
    summary_dir = vault_dir / "02-重點整理"
    original_dir = vault_dir / "03-原始文件"
    
    all_concepts = {}  # 概念 -> 來源文件列表
    all_documents = {}  # 文件名 -> 摘要
    successful_files = []
    failed_files = []
    
    # 第一階段：處理每個文件
    for i, doc_path in enumerate(doc_files):
        print(f"\n📄 處理文件 {i+1}/{len(doc_files)}: {doc_path.name}")
        
        content = file_content_cache.get(doc_path, "")
        if not content:
            print(f"  ❌ 無法獲取文件內容: {doc_path.name}")
            failed_files.append(doc_path)
            continue
        
        try:
            # 分析文件並提取概念
            concepts, summary = _analyze_single_document(
                doc_path, content, model_config, system_instruction
            )
            
            if not concepts:
                print(f"  ⚠️ 未能提取概念: {doc_path.name}")
                failed_files.append(doc_path)
                continue
            
            # 記錄文件信息
            doc_name = sanitize_filename(doc_path.stem)
            all_documents[doc_name] = {
                'path': doc_path,
                'summary': summary,
                'concepts': concepts,
                'content': content
            }
            
            # 記錄概念來源
            for concept in concepts:
                if concept not in all_concepts:
                    all_concepts[concept] = []
                all_concepts[concept].append(doc_name)
            
            successful_files.append(doc_path)
            print(f"  ✅ 成功分析，提取 {len(concepts)} 個概念")
            
        except Exception as e:
            print(f"  ❌ 處理失敗: {doc_path.name} - {e}")
            failed_files.append(doc_path)
    
    if not successful_files:
        print("❌ 沒有文件處理成功")
        return False
    
    # 第二階段：生成知識庫內容
    print(f"\n📚 第二階段：生成知識庫內容...")
    print(f"   成功處理: {len(successful_files)} 個文件")
    print(f"   總概念數: {len(all_concepts)} 個")
    
    # 生成概念文件（包含跨文件引用）
    _generate_concept_files(concept_dir, all_concepts, all_documents, model_config)
    
    # 生成原始文件
    _generate_original_files(original_dir, all_documents)
    
    # 生成重點整理
    _generate_summary_files(summary_dir, all_documents)
    
    # 生成主索引（跨文件關係圖）
    _generate_master_index(vault_dir, all_concepts, all_documents)
    
    print(f"✅ 批量處理完成！")
    print(f"   處理成功: {len(successful_files)} 個文件")
    print(f"   處理失敗: {len(failed_files)} 個文件")
    
    return len(successful_files) > 0


def _analyze_single_document(doc_path: Path, content: str, 
                           model_config: Dict[str, Any], 
                           system_instruction: Optional[str]) -> tuple[List[str], str]:
    """
    分析單個文件，提取概念和摘要
    """
    from main import call_slm_for_task
    
    # 構建分析提示詞
    analysis_prompt = f"""請分析以下企業文件，提取關鍵概念和生成摘要：

文件名稱: {doc_path.name}
文件內容: {content[:3000]}{"..." if len(content) > 3000 else ""}

請按以下格式回答：

## 文件摘要
[提供簡潔但完整的文件摘要，說明主要內容和目的]

## 關鍵概念
[提取 5-15 個最重要的概念，用逗號分隔。這些概念應該是：]
[1. 專業術語或技術名詞]
[2. 重要的流程或程序名稱]
[3. 組織單位或角色名稱]
[4. 標準規範或政策名稱]
[5. 其他在企業知識庫中值得單獨說明的概念]

## 文件類型
[識別文件類型：手冊、規範、流程、報告、政策等]
"""
    
    system_prompt = system_instruction or "你是一個專業的企業知識管理專家，擅長提取和整理關鍵信息，特別是企業文件中的專業概念和流程。"
    
    response = call_slm_for_task(
        model_config['api_base'], 
        model_config['model_identifier'], 
        system_prompt, 
        analysis_prompt
    )
    
    if not response:
        return [], ""
    
    # 解析回應
    lines = response.split('\n')
    summary = ""
    concepts_str = ""
    current_section = ""
    
    for line in lines:
        line = line.strip()
        if "## 文件摘要" in line:
            current_section = "summary"
        elif "## 關鍵概念" in line:
            current_section = "concepts"
        elif "## 文件類型" in line:
            current_section = "type"
        elif line and current_section == "summary":
            summary += line + "\n"
        elif line and current_section == "concepts":
            concepts_str += line + " "
    
    # 處理概念列表
    concepts = []
    if concepts_str:
        # 移除編號和特殊字符
        concepts_str = concepts_str.replace('[', '').replace(']', '')
        raw_concepts = [c.strip() for c in concepts_str.split(',') if c.strip()]
        
        for concept in raw_concepts:
            # 清理概念名稱
            concept = concept.strip('123456789. ')
            if len(concept) > 2 and len(concept) < 50:  # 過濾太短或太長的概念
                concepts.append(concept)
    
    return concepts, summary.strip()


def _generate_concept_files(concept_dir: Path, all_concepts: Dict[str, List[str]], 
                          all_documents: Dict[str, Dict], model_config: Dict[str, Any]):
    """
    生成概念文件，包含跨文件引用
    """
    from main import call_slm_for_task, sanitize_filename
    
    print(f"   📝 生成概念文件...")
    
    for concept, source_docs in all_concepts.items():
        concept_filename = sanitize_filename(concept)
        concept_file = concept_dir / f"{concept_filename}.md"
        
        # 收集概念的相關內容
        related_content = []
        for doc_name in source_docs:
            doc_info = all_documents[doc_name]
            # 在文件內容中搜索概念相關的段落
            content = doc_info['content']
            sentences = content.split('。')
            relevant_sentences = [s for s in sentences if concept in s]
            if relevant_sentences:
                related_content.extend(relevant_sentences[:2])  # 取前兩個相關句子
        
        # 生成概念解釋
        explanation_prompt = f"""請解釋以下概念，基於提供的上下文：

概念名稱: {concept}
出現在文件: {', '.join(source_docs)}
相關內容: {' '.join(related_content[:500])}

請提供：
1. 概念的定義或解釋
2. 在企業情境中的重要性
3. 相關的流程或應用
4. 需要注意的事項

請用專業但易懂的語言回答。
"""
        
        explanation = call_slm_for_task(
            model_config['api_base'],
            model_config['model_identifier'],
            "你是企業知識管理專家，擅長解釋專業概念。",
            explanation_prompt
        )
        
        # 創建概念文件
        concept_content = f"""# {concept}

## 概念說明
{explanation or '待補充說明'}

## 相關文件
{chr(10).join([f'- [[{doc_name}]]' for doc_name in source_docs])}

## 標籤
#{concept_filename} #概念解釋

---
*自動生成於批量處理過程*
"""
        
        with open(concept_file, 'w', encoding='utf-8') as f:
            f.write(concept_content)
        
        print(f"     ✅ {concept_filename}.md")


def _generate_original_files(original_dir: Path, all_documents: Dict[str, Dict]):
    """
    生成原始文件的 Obsidian 版本
    """
    from main import sanitize_filename
    
    print(f"   📄 生成原始文件...")
    
    for doc_name, doc_info in all_documents.items():
        original_file = original_dir / f"{doc_name}.md"
        
        # 創建概念連結
        content = doc_info['content']
        for concept in doc_info['concepts']:
            concept_link = f"[[{sanitize_filename(concept)}]]"
            # 簡單的概念連結替換（避免重複替換）
            if concept in content and concept_link not in content:
                content = content.replace(concept, concept_link, 1)
        
        original_content = f"""# {doc_info['path'].stem}

## 文件摘要
{doc_info['summary']}

## 關鍵概念
{' • '.join([f'[[{sanitize_filename(c)}]]' for c in doc_info['concepts']])}

## 文件內容

{content}

---
**檔案資訊**
- 原始檔名: {doc_info['path'].name}
- 處理時間: {os.path.getctime(doc_info['path'])}
- 概念數量: {len(doc_info['concepts'])}
"""
        
        with open(original_file, 'w', encoding='utf-8') as f:
            f.write(original_content)
        
        print(f"     ✅ {doc_name}.md")


def _generate_summary_files(summary_dir: Path, all_documents: Dict[str, Dict]):
    """
    生成重點整理文件
    """
    from main import sanitize_filename
    
    print(f"   📋 生成重點整理...")
    
    # 按主題分組文件（簡單的關鍵詞匹配）
    topic_groups = {}
    
    for doc_name, doc_info in all_documents.items():
        # 基於概念相似性分組
        doc_concepts = set(doc_info['concepts'])
        
        assigned = False
        for topic, docs in topic_groups.items():
            # 檢查概念重疊度
            existing_concepts = set()
            for existing_doc in docs:
                existing_concepts.update(all_documents[existing_doc]['concepts'])
            
            overlap = len(doc_concepts & existing_concepts)
            if overlap >= 2:  # 至少有 2 個概念重疊
                topic_groups[topic].append(doc_name)
                assigned = True
                break
        
        if not assigned:
            # 創建新主題組
            main_concept = doc_info['concepts'][0] if doc_info['concepts'] else doc_name
            topic_groups[main_concept] = [doc_name]
    
    # 為每個主題組生成整理文件
    for topic, docs in topic_groups.items():
        if len(docs) == 1:
            continue  # 跳過只有一個文件的組
        
        summary_file = summary_dir / f"主題整理_{sanitize_filename(topic)}.md"
        
        summary_content = f"""# 主題整理：{topic}

## 相關文件
{chr(10).join([f'- [[{doc}]]' for doc in docs])}

## 共同概念
"""
        
        # 找出共同概念
        common_concepts = set(all_documents[docs[0]]['concepts'])
        for doc in docs[1:]:
            common_concepts &= set(all_documents[doc]['concepts'])
        
        if common_concepts:
            summary_content += f"{chr(10).join([f'- [[{sanitize_filename(c)}]]' for c in common_concepts])}\n\n"
        
        summary_content += f"""## 各文件摘要
{chr(10).join([f'### [[{doc}]]' + chr(10) + all_documents[doc]['summary'] + chr(10) for doc in docs])}

---
*自動生成的主題整理*
"""
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(summary_content)
        
        print(f"     ✅ 主題整理_{sanitize_filename(topic)}.md")


def _generate_master_index(vault_dir: Path, all_concepts: Dict[str, List[str]], 
                          all_documents: Dict[str, Dict]):
    """
    生成主索引文件
    """
    from main import sanitize_filename
    
    print(f"   📚 生成主索引...")
    
    index_dir = vault_dir / "00-索引"
    index_dir.mkdir(exist_ok=True)
    
    index_file = index_dir / "智慧索引.md"
    
    index_content = f"""# 企業知識庫智慧索引

## 📊 統計資訊
- 總文件數：{len(all_documents)}
- 總概念數：{len(all_concepts)}
- 平均每文件概念數：{sum(len(doc['concepts']) for doc in all_documents.values()) / len(all_documents):.1f}

## 📁 文件列表
{chr(10).join([f'- [[{doc_name}]] ({len(doc_info["concepts"])} 個概念)' for doc_name, doc_info in all_documents.items()])}

## 🔗 核心概念
{chr(10).join([f'- [[{sanitize_filename(concept)}]] (出現在 {len(sources)} 個文件)' for concept, sources in sorted(all_concepts.items(), key=lambda x: len(x[1]), reverse=True)])}

## 📈 跨文件概念關係

### 高頻概念 (出現在多個文件)
{chr(10).join([f'- **[[{sanitize_filename(concept)}]]** → {", ".join([f"[[{doc}]]" for doc in sources])}' for concept, sources in all_concepts.items() if len(sources) > 1])}

### 獨特概念 (僅出現在單一文件)
{chr(10).join([f'- [[{sanitize_filename(concept)}]] ← [[{sources[0]}]]' for concept, sources in all_concepts.items() if len(sources) == 1][:10])}  

## 🎯 建議閱讀路徑

### 新手入門
{chr(10).join([f'1. [[{doc_name}]]' for doc_name, doc_info in sorted(all_documents.items(), key=lambda x: len(x[1]["concepts"]))[:3]])}

### 深度學習
{chr(10).join([f'1. [[{doc_name}]]' for doc_name, doc_info in sorted(all_documents.items(), key=lambda x: len(x[1]["concepts"]), reverse=True)[:3]])}

---
*批量處理生成 • 更新時間: {os.path.getctime(vault_dir)}*
"""
    
    with open(index_file, 'w', encoding='utf-8') as f:
        f.write(index_content)
    
    print(f"     ✅ 智慧索引.md")


def _unified_processing(project_path: Path, doc_files: List[Path], 
                       file_content_cache: Dict[Path, str],
                       model_config: Dict[str, Any], 
                       system_instruction: Optional[str]) -> bool:
    """
    統一分析模式：將所有文件作為一個整體來分析
    """
    # TODO: 實現統一分析模式
    print("🚧 統一分析模式開發中...")
    return _individual_processing(project_path, doc_files, file_content_cache,
                                model_config, system_instruction)


# 為了向後相容，提供簡化的介面
def batch_process_all_files(project_path: Path, doc_files: List[Path], 
                           file_content_cache: Dict[Path, str], 
                           model_config: Dict[str, Any], 
                           system_instruction: Optional[str] = None) -> bool:
    """
    批量處理所有文件的簡化介面
    """
    return enhanced_batch_process_documents(
        project_path, doc_files, file_content_cache, 
        model_config, system_instruction, "individual"
    )

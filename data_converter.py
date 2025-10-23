#!/usr/bin/env python3
"""
通用資料轉換器 - 企業知識庫微調資料生成
將各專案的知識庫資料轉換為適合大語言模型微調的格式
支援多種資料來源和輸出格式
"""

import os
import json
import sqlite3
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple

class DataConverter:
    """通用資料轉換器"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.project_name = self.project_path.name
        self.output_dir = Path("converted_data")
        self.output_dir.mkdir(exist_ok=True)
        
    def discover_data_sources(self) -> Dict[str, Optional[str]]:
        """探索專案中可用的資料來源"""
        print(f"🔍 探索專案資料來源: {self.project_name}")
        
        sources: Dict[str, Optional[str]] = {
            "keyword_assessments": None,
            "obsidian_vault": None,
            "processed_chunks": None,
            "chroma_db": None
        }
        
        # 檢查關鍵字評估資料庫
        keyword_db = self.project_path / "keyword_assessments.db"
        if keyword_db.exists():
            sources["keyword_assessments"] = str(keyword_db)
            print(f"  ✅ 關鍵字評估資料庫: {keyword_db}")
        
        # 檢查 Obsidian 知識庫
        obsidian_vault = self.project_path / "obsidian_vault"
        if obsidian_vault.exists():
            sources["obsidian_vault"] = str(obsidian_vault)
            print(f"  ✅ Obsidian 知識庫: {obsidian_vault}")
        
        return sources
    
    def load_keyword_assessments(self, min_quality: float = 0.6, max_samples: int = 200) -> List[Dict]:
        """載入關鍵字評估資料"""
        db_path = self.project_path / "keyword_assessments.db"
        if not db_path.exists():
            return []
        
        print(f"📊 載入關鍵字評估資料 (品質門檻: {min_quality}, 最大樣本: {max_samples})")
        
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        query = """
            SELECT keyword, file_path, refinery_relevance_score, 
                   content_quality_score, professional_accuracy_score, 
                   overall_score, assessment_reason, suggestions, tags
            FROM keyword_assessments
            WHERE content_quality_score >= ? 
            AND overall_score >= ?
            ORDER BY overall_score DESC, content_quality_score DESC
            LIMIT ?
        """
        
        cursor.execute(query, (min_quality, min_quality * 0.8, max_samples))
        results = cursor.fetchall()
        conn.close()
        
        data = []
        for item in results:
            keyword, file_path, relevance, quality, accuracy, overall, reason, suggestions, tags = item
            data.append({
                "keyword": keyword,
                "file_path": file_path,
                "quality_scores": {
                    "relevance": relevance,
                    "content_quality": quality,
                    "professional_accuracy": accuracy,
                    "overall": overall
                },
                "assessment_reason": reason or "",
                "suggestions": suggestions or "",
                "tags": tags or "",
                "source_type": "keyword_assessment"
            })
        
        print(f"  ✅ 載入 {len(data)} 筆關鍵字評估資料")
        return data
    
    def convert_to_chat_format(self, data: List[Dict], model_type: str = "gemma3") -> List[Dict]:
        """轉換為聊天格式"""
        print(f"🔄 轉換為 {model_type.upper()} 聊天格式...")
        
        converted_data = []
        
        for item in data:
            if item["source_type"] == "keyword_assessment":
                converted_item = self._convert_keyword_assessment(item, model_type)
                if converted_item:
                    converted_data.append(converted_item)
        
        print(f"  ✅ 轉換完成，產生 {len(converted_data)} 個訓練範例")
        return converted_data
    
    def _convert_keyword_assessment(self, item: Dict, model_type: str) -> Optional[Dict]:
        """轉換關鍵字評估資料為聊天格式"""
        keyword = item["keyword"]
        file_path = item["file_path"]
        
        # 系統提示根據專案類型調整
        if "工業" in self.project_name or "TR_info" in self.project_name:
            system_message = "你是一個專業的工業設施技術專家，專門負責解釋原料處理相關的技術術語和概念。請提供準確、專業的解釋。"
        elif "工安" in self.project_name:
            system_message = "你是一個專業的工業安全專家，專門負責解釋工業安全相關的技術術語和規範。請提供準確、實用的解釋。"
        else:
            system_message = "你是一個專業的技術專家，專門負責解釋相關領域的技術術語和概念。請提供準確、專業的解釋。"
        
        user_question = f"請解釋技術術語「{keyword}」的含義和應用。"
        
        # 從 Obsidian 文件中提取實際內容
        assistant_answer = None
        
        try:
            obsidian_file = Path(file_path)
            
            # 如果路徑不存在，嘗試尋找相似名稱的文件
            if not obsidian_file.exists():
                # 在概念目錄中尋找匹配的檔案
                concept_dir = self.project_path / "obsidian_vault" / "01-概念"
                if concept_dir.exists():
                    for candidate_file in concept_dir.glob("*.md"):
                        if keyword in candidate_file.stem or candidate_file.stem in keyword:
                            obsidian_file = candidate_file
                            print(f"  📄 找到相似文件: {candidate_file.name}")
                            break
            
            # 讀取文件內容
            if obsidian_file.exists():
                with open(obsidian_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 提取核心技術內容
                assistant_answer = self._extract_technical_content(content, keyword)
                print(f"  ✅ 提取內容長度: {len(assistant_answer)} 字符")
            else:
                print(f"  ⚠️  文件不存在: {file_path}")
        
        except Exception as e:
            print(f"  ❌ 讀取文件錯誤: {e}")
        
        # 如果沒有成功提取內容，使用基本模板
        if not assistant_answer or len(assistant_answer.strip()) < 20:
            if "工業" in self.project_name or "TR_info" in self.project_name:
                assistant_answer = f"「{keyword}」是原料處理工藝中的重要技術概念。在工業設施操作中，這個術語涉及具體的技術流程和設備操作要求。操作人員需要了解其技術原理、安全要求和實際應用方法，以確保生產過程的安全性和效率。"
            else:
                assistant_answer = f"「{keyword}」是相關技術領域的重要概念，在實際應用中具有特定的技術要求和操作規範。"
        
        # 根據模型類型格式化
        if model_type.lower() == "gemma3":
            text = f"<start_of_turn>system\n{system_message}<end_of_turn>\n"
            text += f"<start_of_turn>user\n{user_question}<end_of_turn>\n"
            text += f"<start_of_turn>model\n{assistant_answer}<end_of_turn>"
            
            return {
                "text": text,
                "metadata": {
                    "keyword": keyword,
                    "file_path": item["file_path"],
                    "quality_scores": item["quality_scores"],
                    "tags": item["tags"],
                    "source": f"{self.project_name}_keyword_assessments"
                }
            }
        else:
            # 通用的對話格式
            return {
                "conversations": [
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_question},
                    {"role": "assistant", "content": assistant_answer}
                ],
                "metadata": {
                    "keyword": keyword,
                    "file_path": item["file_path"],
                    "quality_scores": item["quality_scores"],
                    "tags": item["tags"],
                    "source": f"{self.project_name}_keyword_assessments"
                }
            }
    
    def _extract_technical_content(self, content: str, keyword: str) -> str:
        """從 Obsidian 內容中提取技術性內容"""
        lines = content.split('\n')
        
        technical_sections = []
        current_section = []
        current_section_name = ""
        in_technical_section = False
        skip_evaluation = False
        
        for line in lines:
            stripped_line = line.strip()
            
            # 跳過主標題
            if stripped_line.startswith('# '):
                continue
                
            # 檢測評估相關內容並跳過
            if any(phrase in stripped_line for phrase in [
                '作為企業知識管理專家', '我來為您解釋', '我來為您', '讓我為您',
                '並結合文件內容進行分析', '評估理由', '品質評估'
            ]):
                skip_evaluation = True
                continue
                
            # 檢測技術章節標題 - 支援更多標題格式
            if (stripped_line.startswith('## ') or stripped_line.startswith('### ') or 
                stripped_line.startswith('**') and stripped_line.endswith('**')):
                if current_section and in_technical_section:
                    technical_sections.append({
                        'title': current_section_name,
                        'content': current_section
                    })
                
                section_title = stripped_line.replace('###', '').replace('##', '').replace('**', '').replace(':', '').strip()
                
                # 判斷是否為技術相關章節
                if any(keyword in section_title for keyword in [
                    '概念', '定義', '解釋', '說明', '重要性', '應用', '流程', '特性', 
                    '原理', '作用', '功能', '方法', '步驟', '程序', '規定', '要求', 
                    '術語', '場景', '背景', '基礎', '技術'
                ]):
                    in_technical_section = True
                    current_section = []
                    current_section_name = section_title
                    skip_evaluation = False
                else:
                    in_technical_section = False
                continue
            
            # 收集技術內容
            if in_technical_section and not skip_evaluation and stripped_line:
                # 清理格式
                cleaned_line = stripped_line
                cleaned_line = re.sub(r'^\*+\s+', '• ', cleaned_line)  # 轉換列表標記
                cleaned_line = re.sub(r'\*\*([^*]+)\*\*', r'\1', cleaned_line)  # 移除加粗
                cleaned_line = re.sub(r'\[\[([^\]]+)\]\]', r'\1', cleaned_line)  # 移除連結
                
                if cleaned_line and len(cleaned_line) > 5:  # 過濾太短的行
                    current_section.append(cleaned_line)
        
        # 添加最後一個章節
        if current_section and in_technical_section:
            technical_sections.append({
                'title': current_section_name,
                'content': current_section
            })
        
        # 組合技術內容，優先選擇定義和重要應用
        priority_sections = []
        other_sections = []
        
        for section in technical_sections:
            if any(keyword in section['title'] for keyword in ['定義', '概念', '解釋', '說明']):
                priority_sections.append(section)
            else:
                other_sections.append(section)
        
        # 組建最終內容
        final_content = []
        
        # 先加入優先章節
        for section in priority_sections[:2]:  # 最多2個優先章節
            section_text = '\n'.join(section['content'][:8])  # 每章節最多8行
            if section_text.strip():
                final_content.append(f"{section['title']}:\n{section_text}")
        
        # 再加入其他章節
        for section in other_sections[:2]:  # 最多2個其他章節
            section_text = '\n'.join(section['content'][:5])  # 每章節最多5行
            if section_text.strip():
                final_content.append(f"{section['title']}:\n{section_text}")
        
        # 如果沒有結構化內容，提取文本前段
        if not final_content:
            clean_lines = []
            for line in lines:
                if line.strip() and not line.startswith('#') and not any(phrase in line for phrase in [
                    '作為企業知識管理專家', '我來為您', '評估理由'
                ]):
                    clean_lines.append(line.strip())
                if len(clean_lines) >= 10:
                    break
            final_content = ['\n'.join(clean_lines)]
        
        result = '\n\n'.join(final_content)
        
        # 長度控制
        if len(result) > 1000:
            # 在句號處截斷
            truncated = result[:1000]
            last_period = max(truncated.rfind('。'), truncated.rfind('。 '))
            if last_period > 500:
                result = truncated[:last_period + 1]
            else:
                result = truncated
        
        return result.strip() if result.strip() else f"{keyword} 的相關技術概念說明。"
        
        # 如果沒有找到合適的內容，嘗試提取定義部分
        if not technical_content:
            definition_started = False
            for line in lines:
                if '定義或解釋' in line or '概念的定義' in line:
                    definition_started = True
                    continue
                
                if definition_started and line.strip():
                    if line.startswith('**') or '在企業情境中' in line:
                        break
                    if line.strip() and not line.startswith('*'):
                        technical_content.append(line.strip())
        
        # 組合最終回答
        if technical_content:
            content_text = '\n'.join(technical_content[:5])  # 限制長度
            return f"「{keyword}」{content_text}"
        else:
            return f"「{keyword}」是工業設施技術中的重要概念，涉及原料處理工藝的核心流程。這個術語在實際生產操作中具有重要意義，需要操作人員充分理解其技術原理和應用場景。"
    
    def save_training_data(self, data: List[Dict], format_type: str = "gemma3") -> Tuple[str, Dict]:
        """儲存訓練資料"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = f"{self.project_name}_{format_type}_training_{timestamp}"
        
        # JSONL 格式儲存
        jsonl_path = self.output_dir / f"{base_filename}.jsonl"
        print(f"💾 儲存訓練資料到: {jsonl_path}")
        
        with open(jsonl_path, 'w', encoding='utf-8') as f:
            for item in data:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')
        
        # 生成統計報告
        stats = self._generate_stats(data, timestamp)
        stats_path = self.output_dir / f"{base_filename}_stats.json"
        with open(stats_path, 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 儲存完成:")
        print(f"   訓練資料 (JSONL): {jsonl_path}")
        print(f"   統計報告: {stats_path}")
        
        return str(jsonl_path), stats
    
    def _generate_stats(self, data: List[Dict], timestamp: str) -> Dict:
        """生成統計報告"""
        source_counts = {}
        quality_scores = []
        
        for item in data:
            source = item.get("metadata", {}).get("source", "unknown")
            source_counts[source] = source_counts.get(source, 0) + 1
            
            if "quality_scores" in item.get("metadata", {}):
                quality_scores.append(item["metadata"]["quality_scores"])
        
        stats = {
            "project_name": self.project_name,
            "total_samples": len(data),
            "conversion_time": timestamp,
            "source_distribution": source_counts
        }
        
        if quality_scores:
            stats["quality_stats"] = {
                "avg_content_quality": sum(q["content_quality"] for q in quality_scores) / len(quality_scores),
                "avg_overall": sum(q["overall"] for q in quality_scores) / len(quality_scores),
                "samples_with_quality": len(quality_scores)
            }
        
        return stats

def select_project_for_conversion() -> Optional[str]:
    """選擇要轉換的專案"""
    projects_dir = Path("projects")
    if not projects_dir.exists():
        print("❌ 專案目錄不存在")
        return None
    
    # 列出所有專案
    projects = [d for d in projects_dir.iterdir() if d.is_dir()]
    if not projects:
        print("❌ 沒有找到任何專案")
        return None
    
    print("📁 可用的專案:")
    for i, project in enumerate(projects, 1):
        print(f"   [{i}] {project.name}")
    
    while True:
        try:
            choice = input(f"\n請選擇專案 (1-{len(projects)}): ").strip()
            if not choice:
                return None
            
            idx = int(choice) - 1
            if 0 <= idx < len(projects):
                return str(projects[idx])
            else:
                print("❌ 無效的選擇，請重新輸入")
        except ValueError:
            print("❌ 請輸入數字")
        except KeyboardInterrupt:
            return None

def main():
    """主程式"""
    print("🚀 企業知識庫資料轉換器")
    print("=" * 50)
    print("將專案資料轉換為大語言模型微調格式")
    print()
    
    # 選擇專案
    project_path = select_project_for_conversion()
    if not project_path:
        print("取消轉換")
        return
    
    print(f"\n📂 選擇的專案: {Path(project_path).name}")
    
    # 建立轉換器
    converter = DataConverter(project_path)
    
    # 探索資料來源
    sources = converter.discover_data_sources()
    
    if not any(sources.values()):
        print("❌ 專案中沒有找到可轉換的資料來源")
        return
    
    # 設定轉換參數
    print("\n⚙️  轉換設定:")
    try:
        min_quality = float(input("最低品質門檻 (0.0-1.0, 預設 0.6): ").strip() or "0.6")
        max_samples = int(input("最大樣本數量 (預設 200): ").strip() or "200")
        model_type = input("目標模型類型 (gemma3/general, 預設 gemma3): ").strip().lower() or "gemma3"
    except ValueError:
        print("使用預設設定")
        min_quality = 0.6
        max_samples = 200
        model_type = "gemma3"
    
    try:
        # 載入資料
        all_data = []
        
        if sources["keyword_assessments"]:
            keyword_data = converter.load_keyword_assessments(min_quality, max_samples)
            all_data.extend(keyword_data)
        
        if not all_data:
            print("❌ 沒有載入到任何資料")
            return
        
        # 轉換格式
        training_data = converter.convert_to_chat_format(all_data, model_type)
        
        if not training_data:
            print("❌ 資料轉換失敗")
            return
        
        # 儲存資料
        output_path, stats = converter.save_training_data(training_data, model_type)
        
        # 顯示摘要
        print(f"\n📊 轉換摘要:")
        print(f"   專案: {converter.project_name}")
        print(f"   原始資料: {len(all_data)} 筆")
        print(f"   訓練樣本: {stats['total_samples']} 個")
        print(f"   資料來源: {list(stats['source_distribution'].keys())}")
        print(f"   輸出檔案: {output_path}")
        
        if "quality_stats" in stats:
            print(f"   平均品質: {stats['quality_stats']['avg_content_quality']:.3f}")
        
        print(f"\n✅ 資料轉換完成！")
        print(f"💡 可以在 Google Colab 中使用此檔案進行微調:")
        print(f"   1. 上傳 {Path(output_path).name} 到 Colab")
        print(f"   2. 使用 unsloth 的 standardize_data_formats 函數載入")
        print(f"   3. 開始微調！")
        
    except Exception as e:
        print(f"❌ 轉換過程出錯: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

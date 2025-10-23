import os
import json
import re
import fitz  # PyMuPDF
import requests
import hashlib
from pathlib import Path
import shutil
import docx
import subprocess
from typing import Optional

# 嘗試匯入 OCR 處理器
try:
    from ocr_processor import create_ocr_processor
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print("⚠️ OCR 模組載入失敗，OCR 功能將不可用")
import zipfile
import tempfile
import openpyxl
import csv
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional, Union, Tuple

# --- Path Setup ---
# Use the script's location to determine the correct paths
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECTS_ROOT = SCRIPT_DIR.parent / 'projects'
CONFIG_FILE = SCRIPT_DIR / "config.json"

# --- Project Management ---
def select_project() -> Optional[Path]:
    """Shows a list of projects for the user to choose from, or create a new one."""
    PROJECTS_ROOT.mkdir(exist_ok=True)
    
    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print("--- 請選擇您要處理的專案 ---")
        projects = sorted([d for d in PROJECTS_ROOT.iterdir() if d.is_dir()])
        
        for i, proj_path in enumerate(projects):
            print(f"[{i+1}] {proj_path.name}")
        
        print("\n[+] 建立新專案")
        print("[q] 退出")
        
        choice = input("> ").lower()

        if choice == 'q':
            return None
        elif choice == '+':
            project_name = input("請輸入新專案的名稱: ")
            if project_name:
                new_project_path = PROJECTS_ROOT / project_name
                # Create all necessary subdirectories for the new project
                ensure_project_structure(new_project_path)
                print(f"專案 '{project_name}' 已建立.")
                return new_project_path
        elif choice.isdigit() and 1 <= int(choice) <= len(projects):
            selected_project = projects[int(choice) - 1]
            # Ensure existing project has all required directories
            ensure_project_structure(selected_project)
            return selected_project
        else:
            print("無效的選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

def ensure_project_structure(project_path: Path) -> None:
    """確保專案有完整的資料夾結構"""
    basic_dirs = ["input_docs", "processed_docs", "pending_review", "needs_correction", "approved_qa", "chroma_db"]
    obsidian_dirs = [
        "obsidian_vault",
        "obsidian_vault/00-索引",
        "obsidian_vault/01-概念",
        "obsidian_vault/02-重點整理", 
        "obsidian_vault/03-原始文件",
        "obsidian_processing"
    ]
    
    for sub_dir in basic_dirs + obsidian_dirs:
        (project_path / sub_dir).mkdir(parents=True, exist_ok=True)

# --- Configuration Loading ---
def load_config() -> Dict[str, Any]:
    """Loads settings from config.json."""
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"錯誤: 找不到 config.json，預期路徑為: {CONFIG_FILE}")
        exit()

# --- Model Selection ---
def select_model(config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Lets the user select an LLM model from config.json and validates it."""
    models = config.get("llm_models", [])
    if not models:
        print("錯誤: config.json 中未定義 'llm_models'。")
        return None

    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print("--- 請選擇要使用的 LLM 模型 ---")
        for i, model in enumerate(models):
            print(f"[{i+1}] {model.get('name', '未命名模型')} ({model.get('model_identifier', 'N/A')})")
        
        print("\n[q] 返回上一層")
        choice = input("> ").lower()

        if choice == 'q':
            return None
        if choice.isdigit() and 1 <= int(choice) <= len(models):
            selected_model = models[int(choice) - 1]
            api_base = selected_model.get("api_base", "")
            if not api_base or "YOUR_" in api_base or not api_base.startswith("http"):
                print(f"\n錯誤: 您選擇的模型 '{selected_model.get('name')}' 的 API 位址無效。")
                print(f"在 config.json 中，它的 'api_base' 仍然是預留位置或格式不正確 ('{api_base}')。")
                print("請將它修改為您本地端模型的正確網址 (例如: http://127.0.0.1:1234)。")
                input("\n按 Enter 鍵退出。")
                exit()
            return selected_model
        else:
            print("無效的選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

# --- PDF Processing with OCR Support ---
def read_pdf_with_ocr_support(file_path: Path) -> str:
    """
    讀取 PDF 文件，支援 OCR 處理掃描版 PDF
    """
    try:
        doc = fitz.open(str(file_path))
        content = ""
        has_text = False
        
        # 先嘗試提取文字內容
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_text = page.get_text()
            content += page_text
            if page_text.strip():
                has_text = True
        
        # 如果有文字內容，直接返回
        if has_text:
            doc.close()
            return content
        
        # 如果沒有文字內容，檢查是否為掃描版PDF並嘗試使用OCR
        if len(doc) > 0:
            page = doc[0]
            images = page.get_images()
            doc.close()
            
            if images and OCR_AVAILABLE:
                # 載入配置並建立OCR處理器
                try:
                    config = load_config()
                    ocr_processor = create_ocr_processor(config)
                    
                    if ocr_processor.is_available():
                        # 詢問使用者是否使用OCR
                        ocr_result = ocr_processor.interactive_ocr_choice(file_path)
                        if ocr_result:
                            return ocr_result
                    else:
                        print(f"⚠️  OCR 功能未正確配置")
                        print("   請檢查 config.json 中的 ocr_settings 配置")
                except Exception as e:
                    print(f"⚠️  OCR 處理失敗: {e}")
                
                # OCR失敗或用戶選擇跳過，給出建議
                print(f"⚠️  PDF 文件 {file_path.name} 是掃描版（圖片格式），無法提取文字")
                print("   建議: 使用 OCR 工具轉換為可搜尋的 PDF，或轉換為 Word 格式")
            elif images:
                # 有圖片但OCR不可用
                print(f"⚠️  PDF 文件 {file_path.name} 是掃描版（圖片格式），無法提取文字")
                print("   建議: 安裝 OCR 套件或使用外部工具轉換")
                print("   安裝 OCR: pip install easyocr")
            else:
                print(f"警告: PDF 文件 {file_path.name} 無法提取文字內容")
        else:
            print(f"警告: PDF 文件 {file_path.name} 為空文件")
        
        return ""
        
    except Exception as e:
        print(f"讀取 PDF {file_path.name} 時發生錯誤: {e}")
        return ""

# --- Document Reading ---
def read_document(file_path: Path) -> str:
    """Reads content from various file types."""
    print(f"正在讀取文件: {file_path.name}")
    
    if file_path.suffix.lower() == '.txt':
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content:
                    print(f"警告: 文件 {file_path.name} 為空")
                    return ""
                return content
        except Exception as e:
            print(f"讀取 TXT {file_path.name} 時發生錯誤: {e}")
            return ""
            
    elif file_path.suffix.lower() == '.pdf':
        return read_pdf_with_ocr_support(file_path)
            
    elif file_path.suffix.lower() == '.docx':
        try:
            doc = docx.Document(str(file_path))
            content = '\n'.join([para.text for para in doc.paragraphs])
            if not content.strip():
                print(f"警告: DOCX 文件 {file_path.name} 無內容或無法讀取")
                return ""
            return content
        except Exception as e:
            print(f"讀取 DOCX {file_path.name} 時發生錯誤: {e}")
            return ""
            
    elif file_path.suffix.lower() == '.doc':
        # 嘗試使用 LibreOffice 轉換 .doc 到 .docx
        temp_dir = None
        try:
            print(f"檢測到 .doc 文件，嘗試轉換為 .docx...")
            temp_dir = tempfile.mkdtemp()
            temp_docx = Path(temp_dir) / f"{file_path.stem}.docx"
            
            # 使用 LibreOffice 轉換 (嘗試 soffice 或 libreoffice)
            libre_cmd = None
            for cmd in ['soffice', 'libreoffice']:
                try:
                    subprocess.run([cmd, '--version'], capture_output=True, check=True)
                    libre_cmd = cmd
                    break
                except (subprocess.CalledProcessError, FileNotFoundError):
                    continue
            
            if not libre_cmd:
                raise FileNotFoundError("Neither soffice nor libreoffice found")
            
            result = subprocess.run([
                libre_cmd, '--headless', '--convert-to', 'docx',
                '--outdir', temp_dir, str(file_path)
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0 and temp_docx.exists():
                print(f"✅ 成功轉換 {file_path.name} 為 DOCX 格式")
                # 讀取轉換後的文件
                doc = docx.Document(str(temp_docx))
                content = '\n'.join([para.text for para in doc.paragraphs])
                
                # 清理臨時文件
                if temp_dir:
                    shutil.rmtree(temp_dir)
                
                if not content.strip():
                    print(f"警告: 轉換後的文件 {file_path.name} 無內容")
                    return ""
                return content
            else:
                print(f"❌ LibreOffice 轉換失敗: {result.stderr}")
                # 清理臨時文件
                if temp_dir:
                    shutil.rmtree(temp_dir)
                return ""
                
        except subprocess.TimeoutExpired:
            print(f"❌ LibreOffice 轉換超時: {file_path.name}")
            if temp_dir:
                shutil.rmtree(temp_dir)
            return ""
        except FileNotFoundError:
            print(f"❌ 未找到 LibreOffice，無法轉換 .doc 文件: {file_path.name}")
            print("   提示: 請安裝 LibreOffice 或將 .doc 文件轉換為 .docx 格式")
            if temp_dir:
                shutil.rmtree(temp_dir)
            return ""
        except Exception as e:
            print(f"❌ 轉換 .doc 文件時發生錯誤: {e}")
            if temp_dir:
                shutil.rmtree(temp_dir)
            return ""
    else:
        print(f"❌ 不支援的檔案類型: {file_path.suffix}")
        print(f"   支援的格式: .txt, .pdf, .docx, .doc (需要 LibreOffice)")
        return ""

# --- Semantic Chunking ---
def semantic_chunker(text: str, chunk_size: int, overlap_sentences: int = 1) -> List[str]:
    """Splits text into semantic chunks based on Chinese punctuation."""
    sentences = re.split(r'([。！？])', text)
    sentences = ["".join(x) for x in zip(sentences[0::2], sentences[1::2])]
    
    chunks = []
    current_chunk = ""
    for i, sentence in enumerate(sentences):
        if not sentence.strip():
            continue
        if len(current_chunk) + len(sentence) > chunk_size and current_chunk:
            chunks.append(current_chunk)
            overlap_start_index = max(0, i - overlap_sentences)
            current_chunk = "".join(sentences[overlap_start_index:i])
        current_chunk += sentence

    if current_chunk:
        chunks.append(current_chunk)
    return chunks

# --- Interactive Chunking Preview ---
def interactive_chunking_preview(doc_path: Path, content: str, config: Dict[str, Any], workflow_type: str) -> Tuple[Optional[List[str]], int, int]:
    """Shows an interactive preview for chunking and allows adjustments."""
    chunk_size = config.get("chunk_size", 300)
    overlap = config.get("overlap_sentences", 1)

    workflow_map = {
        'rag': "生成嵌入向量",
        'qa': "生成 QA",
        'obsidian': "生成 Obsidian 筆記"
    }
    action_text = workflow_map.get(workflow_type, "處理")
    confirmation_text = f"[1] 確認並繼續 (使用此分片結果{action_text})"

    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print(f"--- 分片預覽: {doc_path.name} ---")
        chunks = semantic_chunker(content, chunk_size, overlap)
        print(f"\n已根據目前設定 (大小: {chunk_size}, 重疊: {overlap}句) 切分為 {len(chunks)} 個文本塊。\n")
        
        for i, chunk in enumerate(chunks[:3]):
            print(f"[文本塊 {i+1}]\n{chunk}\n{'-'*20}")

        print("\n請選擇操作:")
        print(confirmation_text)
        print("[2] 手動調整設定")
        print("[3] 略過此文件")
        choice = input("> ")

        if choice == '1':
            return chunks, chunk_size, overlap
        elif choice == '2':
            try:
                new_size = input(f"請輸入新的分片目標大小 (目前為 {chunk_size}): ")
                chunk_size = int(new_size) if new_size.strip() else chunk_size
                new_overlap = input(f"請輸入新的重疊句子數 (目前為 {overlap}): ")
                overlap = int(new_overlap) if new_overlap.strip() else overlap
            except ValueError:
                print("無效輸入，請輸入數字。按 Enter 鍵重試。")
                input()
        elif choice == '3':
            return None, 0, 0
        else:
            print("無效的選擇。按 Enter 鍵重試。")
            input()

# --- Generic LLM Task Caller ---
def call_slm_for_task(api_base: str, model_id: str, system_prompt: str, user_prompt: str) -> str:
    """A robust, generic function to call a local LLM API."""
    # Construct the full URL, assuming a standard OpenAI-compatible endpoint
    full_api_url = f"{api_base.rstrip('/')}/v1/chat/completions"
    
    headers = {"Content-Type": "application/json"}
    data = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.5,
        "stream": False
    }
    
    try:
        response = requests.post(full_api_url, headers=headers, json=data)
        response.raise_for_status()
        response_json = response.json()

        if 'choices' not in response_json or not response_json['choices']:
            print(f"API 回應中缺少 'choices'。完整回應: {response_json}")
            return ""
        
        content = response_json['choices'][0]['message']['content']
        return content.strip()
        
    except requests.exceptions.RequestException as e:
        print(f"API 請求失敗 ({full_api_url}): {e}")
        return ""
    except Exception as e:
        print(f"呼叫 SLM 時發生預期外的錯誤: {e}")
        return ""

# --- Enhanced Obsidian Workflow for Enterprise Knowledge Base ---
def sanitize_filename(name: str) -> str:
    """Sanitizes a string to be a valid filename."""
    name = re.sub(r'[\\/*?:"<>|]', "", name)
    name = name.replace(" ", "_").replace("　", "_")  # Handle both types of spaces
    return name[:100]

def create_obsidian_index(project_path: Path, doc_name: str, keywords: List[str]) -> None:
    """Creates or updates the main index file for the Obsidian vault."""
    index_dir = project_path / "obsidian_vault" / "00-索引"
    index_file = index_dir / "主要索引.md"
    
    # Create index content
    index_content = f"""# 企業知識庫索引

## 最近處理的文件
- [[{doc_name}]]

## 重要概念
"""
    
    for keyword in keywords:
        index_content += f"- [[{sanitize_filename(keyword)}]]\n"
    
    index_content += f"""

## 統計資料
- 文件總數: 待計算
- 概念總數: {len(keywords)}
- 最後更新: {doc_name}

---
*此索引由系統自動維護*
"""
    
    # Write or update index
    try:
        if index_file.exists():
            # Read existing content and merge
            with open(index_file, 'r', encoding='utf-8') as f:
                existing = f.read()
            
            # Simple merge logic - replace the "最近處理的文件" section
            lines = existing.split('\n')
            new_lines = []
            skip_until_next_section = False
            
            for line in lines:
                if line.startswith("## 最近處理的文件"):
                    new_lines.append(line)
                    new_lines.append(f"- [[{doc_name}]]")
                    skip_until_next_section = True
                elif line.startswith("## ") and skip_until_next_section:
                    skip_until_next_section = False
                    new_lines.append(line)
                elif not skip_until_next_section:
                    new_lines.append(line)
            
            with open(index_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(new_lines))
        else:
            with open(index_file, 'w', encoding='utf-8') as f:
                f.write(index_content)
                
    except Exception as e:
        print(f"      - 無法更新索引文件: {e}")

def process_documents_for_obsidian(project_path: Path, model_config: Dict[str, Any], system_instruction: Optional[str] = None):
    """Enhanced Obsidian processing for enterprise knowledge management."""
    print(f"--- 開始為 Obsidian 企業知識庫處理文件 (專案: {project_path.name}) ---")
    config = load_config()
    input_dir = project_path / "input_docs"
    processed_dir = project_path / "processed_docs"
    
    # Obsidian vault directories
    vault_dir = project_path / "obsidian_vault"
    concept_dir = vault_dir / "01-概念"
    summary_dir = vault_dir / "02-重點整理"
    original_dir = vault_dir / "03-原始文件"
    processing_dir = project_path / "obsidian_processing"

    supported_extensions = ['.txt', '.pdf', '.docx', '.doc']
    all_files = [f for f in input_dir.iterdir() if f.is_file() and f.suffix.lower() in supported_extensions]
    
    if not all_files:
        print(f"在 '{input_dir}' 中沒有找到可處理的文件。")
        print(f"支援的格式: {', '.join(supported_extensions)}")
        return

    # 預先檢查文件可讀性並緩存內容
    print("🔍 正在檢查文件可讀性...")
    readable_files = []
    unreadable_files = []
    file_content_cache = {}  # 緩存文件內容，避免重複讀取
    
    for file_path in all_files:
        print(f"檢查: {file_path.name}")
        test_content = read_document(file_path)
        if test_content and test_content.strip():
            readable_files.append(file_path)
            file_content_cache[file_path] = test_content  # 緩存內容
            print(f"  ✅ 可讀取 ({len(test_content)} 字元)")
        else:
            unreadable_files.append(file_path)
            print(f"  ❌ 無法讀取或內容為空")
    
    if not readable_files:
        print("❌ 沒有找到可成功讀取的文件。")
        if unreadable_files:
            print("無法讀取的文件:")
            for f in unreadable_files:
                print(f"  • {f.name}")
        return
    
    doc_files = readable_files  # 只使用可讀取的文件
    
    if unreadable_files:
        print(f"\n⚠️  警告: 有 {len(unreadable_files)} 個文件無法讀取，將被跳過:")
        for f in unreadable_files:
            print(f"  • {f.name}")
        print(f"\n✅ 將處理 {len(doc_files)} 個可讀取的文件")
        input("按 Enter 鍵繼續...")

    # Let user select processing mode
    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print("--- 選擇處理模式 ---")
        print("[1] 🧠 智慧分析模式 (推薦) - 深度分析，生成結構化知識庫")
        print("[2] 📝 基本模式 - 簡單轉換和概念提取")
        print("[q] 返回上一層")
        
        mode_choice = input("> ").lower()
        if mode_choice == 'q':
            return
        elif mode_choice in ['1', '2']:
            break
        else:
            print("無效選擇，請重新輸入。")
            input("按 Enter 鍵繼續...")

    # Let user select a file
    doc_path = None
    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print("--- 批量處理 Obsidian 企業知識庫 ---")
        print("⚠️  注意：系統將處理資料夾中的【所有文件】，並建立概念關聯")
        print("📁 待處理文件清單：")
        for i, f in enumerate(doc_files):
            print(f"   [{i+1}] {f.name}")
        print(f"\n💡 選擇一個主要文件開始處理，系統會詳細分析所有 {len(doc_files)} 個文件")
        print("✅ 每個文件都會獲得完整的概念提取和知識庫處理")
        print("🔗 系統會自動建立跨文件的概念關聯性")
        print("\n[q] 返回上一層")
        choice = input("> ").lower()
        if choice == 'q': 
            return
        if choice.isdigit() and 1 <= int(choice) <= len(doc_files):
            doc_path = doc_files[int(choice) - 1]
            break
        else:
            print("無效的選擇。")
            input("按 Enter 鍵繼續...")

    print(f"\n🚀 開始批量處理：以 {doc_path.name} 為主文件，同時分析資料夾中的所有文件")
    print(f"📊 總共 {len(doc_files)} 個文件將被處理和移動")
    
    # 使用緩存的內容，避免重複讀取
    content = file_content_cache.get(doc_path, "")
    if not content:
        print(f"❌ 緩存中沒有找到文件內容: {doc_path.name}")
        return

    chunks, _, _ = interactive_chunking_preview(doc_path, content, config, 'obsidian')
    if chunks is None:
        print(f"已略過處理: {doc_path.name}")
        return

    print(f"✅ 分片確認！將詳細處理所有 {len(doc_files)} 個文件並生成企業知識庫...")
    print(f"� 每個文件都會進行完整的概念提取和跨文件關聯分析")
    
    # 選擇處理模式
    success = False
    if mode_choice == '1':
        # 智慧分析模式 - 使用新的批量處理器
        print("\n🧠 啟動智慧批量分析模式...")
        try:
            from batch_processor import enhanced_batch_process_documents
            success = enhanced_batch_process_documents(
                project_path, 
                doc_files, 
                file_content_cache, 
                model_config, 
                system_instruction, 
                processing_mode="individual"
            )
            
            if success:
                print("✅ 智慧批量知識庫建構完成！")
            else:
                print("❌ 智慧批量處理失敗，改用基本模式...")
                mode_choice = '2'
        except ImportError:
            print("⚠️ 批量處理模組載入失敗，改用基本模式...")
            mode_choice = '2'
    
    if mode_choice == '2':
        # 基本模式 - 原有單文件功能
        # 使用緩存的內容，避免重複讀取
        content = file_content_cache.get(doc_path, "")
        if not content:
            print(f"❌ 緩存中沒有找到文件內容: {doc_path.name}")
            return

        chunks, _, _ = interactive_chunking_preview(doc_path, content, config, 'obsidian')
        if chunks is None:
            print(f"已略過處理: {doc_path.name}")
            return
        
        success = _process_basic_mode(doc_path, content, chunks, project_path, model_config, system_instruction)
    
    # Move all processed files to processed_docs
    if success:
        moved_files = []
        failed_files = []
        
        print(f"\n📁 正在移動 {len(doc_files)} 個處理過的文件到 processed_docs...")
        
        for file_path in doc_files:
            try:
                target_path = processed_dir / file_path.name
                # 如果目標文件已存在，重命名
                if target_path.exists():
                    counter = 1
                    stem = file_path.stem
                    suffix = file_path.suffix
                    while target_path.exists():
                        target_path = processed_dir / f"{stem}_{counter}{suffix}"
                        counter += 1
                
                shutil.move(str(file_path), target_path)
                moved_files.append(file_path.name)
                print(f"  ✅ {file_path.name}")
            except Exception as e:
                failed_files.append((file_path.name, str(e)))
                print(f"  ❌ {file_path.name}: {e}")
        
        if moved_files:
            print(f"\n🎉 成功移動 {len(moved_files)} 個文件到 processed_docs:")
            for filename in moved_files:
                print(f"   • {filename}")
        
        if failed_files:
            print(f"\n⚠️  有 {len(failed_files)} 個文件移動失敗:")
            for filename, error in failed_files:
                print(f"   • {filename}: {error}")
            print("這些文件仍保留在 input_docs 中。")

def _process_basic_mode(doc_path: Path, content: str, chunks: List[str], project_path: Path, model_config: Dict[str, Any], system_instruction: Optional[str]) -> bool:
    """基本處理模式 - 原有的處理邏輯"""
    vault_dir = project_path / "obsidian_vault"
    concept_dir = vault_dir / "01-概念"
    summary_dir = vault_dir / "02-重點整理"
    original_dir = vault_dir / "03-原始文件"
    
    # Step 1: Generate document summary and key concepts
    print("  - 正在生成文件摘要和關鍵概念...")
    doc_summary_prompt = f"""請為以下文件生成一個完整的摘要，並提取5-10個最重要的關鍵概念。

文件名稱: {doc_path.name}
文件內容:
{content[:2000]}...

請按以下格式回答：
## 文件摘要
[生成簡潔但完整的文件摘要]

## 關鍵概念
[用逗號分隔5-10個最重要的概念，這些概念將成為知識庫的核心節點]
"""
    
    system_prompt = system_instruction or "你是一個專業的企業知識管理專家，擅長提取和整理關鍵信息。"
    doc_analysis = call_slm_for_task(model_config['api_base'], model_config['model_identifier'], system_prompt, doc_summary_prompt)
    
    if not doc_analysis:
        print("  - 文件分析失敗，已終止處理。")
        return False
    
    # Parse the analysis result
    lines = doc_analysis.split('\n')
    doc_summary = ""
    keywords_str = ""
    current_section = ""
    
    for line in lines:
        if "## 文件摘要" in line:
            current_section = "summary"
        elif "## 關鍵概念" in line:
            current_section = "keywords"
        elif line.strip() and current_section == "summary":
            doc_summary += line + "\n"
        elif line.strip() and current_section == "keywords":
            keywords_str += line.strip()
    
    keywords = [k.strip() for k in keywords_str.split(',') if k.strip()]
    
    if not keywords:
        print("  - 未能提取到關鍵概念，將使用默認處理...")
        keywords = ["重要概念"]
    
    print(f"  - 已識別關鍵概念: {keywords}")
    
    # Step 2: Create original document in Obsidian format
    doc_name_clean = sanitize_filename(doc_path.stem)
    original_doc_path = original_dir / f"{doc_name_clean}.md"
    
    original_content = f"""---
title: "{doc_path.name}"
source: "{doc_path.name}"
type: "原始文件"
keywords: {keywords}
created: "{Path(__file__).stat().st_ctime}"
---

# {doc_path.name}

## 文件摘要
{doc_summary.strip()}

## 關鍵概念快速導航
"""
    
    for keyword in keywords:
        original_content += f"- [[{sanitize_filename(keyword)}]]\n"
    
    original_content += f"""

---

## 原始內容

{content}

---

## 相關文件
- 重點整理: [[{doc_name_clean}_重點整理]]
"""
    
    try:
        with open(original_doc_path, 'w', encoding='utf-8') as f:
            f.write(original_content)
        print(f"  - 已創建原始文件: {original_doc_path.name}")
    except Exception as e:
        print(f"  - 創建原始文件失敗: {e}")
        return False
    
    # Step 3: Generate structured summary
    print("  - 正在生成結構化重點整理...")
    summary_prompt = f"""請將以下文件內容轉換為結構化的重點整理，使用 Markdown 格式。

要求：
1. 使用階層式標題 (##, ###, ####)
2. 重要概念用粗體標示
3. 關鍵信息用條列式呈現
4. 在適當的地方添加 [[概念名稱]] 格式的內部連結

關鍵概念: {', '.join(keywords)}
文件內容: {content}
"""
    
    structured_summary = call_slm_for_task(model_config['api_base'], model_config['model_identifier'], system_prompt, summary_prompt)
    
    if structured_summary:
        summary_path = summary_dir / f"{doc_name_clean}_重點整理.md"
        summary_content = f"""---
title: "{doc_path.name} - 重點整理"
source: "[[{doc_name_clean}]]"
type: "重點整理"
keywords: {keywords}
---

# {doc_path.name} - 重點整理

{structured_summary}

---

## 相關文件
- 原始文件: [[{doc_name_clean}]]

## 相關概念
"""
        
        for keyword in keywords:
            summary_content += f"- [[{sanitize_filename(keyword)}]]\n"
        
        try:
            with open(summary_path, 'w', encoding='utf-8') as f:
                f.write(summary_content)
            print(f"  - 已創建重點整理: {summary_path.name}")
        except Exception as e:
            print(f"  - 創建重點整理失敗: {e}")
    
    # Step 4: Create concept notes
    print("  - 正在生成概念解釋文件...")
    for keyword in keywords:
        concept_prompt = f"""請為以下概念創建一個詳細的解釋文件，適合企業知識庫使用。

概念: {keyword}
來源文件: {doc_path.name}
相關內容: {content[:1000]}...

請包含：
1. 概念定義
2. 在企業環境中的應用
3. 相關概念和術語
4. 實際案例或例子（如果適用）

使用 Markdown 格式，保持專業但易懂。
"""
        
        concept_explanation = call_slm_for_task(model_config['api_base'], model_config['model_identifier'], system_prompt, concept_prompt)
        
        if concept_explanation:
            concept_filename = sanitize_filename(keyword)
            concept_path = concept_dir / f"{concept_filename}.md"
            
            # Check if concept file already exists and merge if needed
            if concept_path.exists():
                with open(concept_path, 'r', encoding='utf-8') as f:
                    existing_content = f.read()
                
                concept_content = f"""{existing_content}

---

## 補充資料 (來源: {doc_path.name})

{concept_explanation}
"""
            else:
                related_concepts = [sanitize_filename(k) for k in keywords if k != keyword]
                concept_content = f"""---
title: "{keyword}"
type: "概念"
sources: ["{doc_path.name}"]
---

# {keyword}

{concept_explanation}

## 相關概念
"""
                for related in related_concepts:
                    concept_content += f"- [[{related}]]\n"
                
                concept_content += f"""

## 來源文件
- [[{doc_name_clean}]]
"""
            
            try:
                with open(concept_path, 'w', encoding='utf-8') as f:
                    f.write(concept_content)
                print(f"    - 已創建/更新概念: {keyword}")
            except Exception as e:
                print(f"    - 創建概念文件 {keyword} 失敗: {e}")
    
    # Step 5: Update main index
    create_obsidian_index(project_path, doc_name_clean, keywords)
    
    print(f"\n📚 基本模式處理完成：")
    print(f"   - 原始文件: {original_doc_path.name}")
    print(f"   - 重點整理: {doc_name_clean}_重點整理.md")
    print(f"   - 概念文件: {len(keywords)} 個")
    print(f"   - 主要索引已更新")
    
    return True

# --- Main Menu and Execution ---
def main_menu():
    """Displays the main menu and handles user choices."""
    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print("--- RAG 知識庫管理工具 ---")
        print("\n請選擇工作流程:")
        print("[1] 文件轉 Obsidian 企業知識庫 (推薦)")
        print("[2] 文件轉 RAG 知識庫 (直接嵌入)")
        print("[3] 文件轉 QA (人工審核)")
        print("\n[q] 退出")
        
        choice = input("> ").lower()

        if choice == '1':
            project_path = select_project()
            if not project_path:
                continue
            
            config = load_config()
            model_config = select_model(config)
            if not model_config:
                continue
            
            # 詢問是否要自定義系統指令
            print("\n是否要自定義 AI 處理指令？")
            print("[1] 使用預設指令")
            print("[2] 自定義指令")
            instruction_choice = input("> ")
            
            system_instruction = None
            if instruction_choice == '2':
                print("\n請輸入自定義的系統指令（留空使用預設）：")
                custom_instruction = input("> ")
                if custom_instruction.strip():
                    system_instruction = custom_instruction
                
            process_documents_for_obsidian(project_path, model_config, system_instruction)

        elif choice == '2':
            print("RAG 直接嵌入功能尚未實現。")
            
        elif choice == '3':
            print("QA 生成功能尚未實現。")

        elif choice == 'q':
            print("程式已退出。")
            break
        else:
            print("無效的選擇，請重新輸入。")
        
        input("\n按 Enter 鍵返回主選單...")

if __name__ == "__main__":
    main_menu()
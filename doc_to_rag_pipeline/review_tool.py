import os
import json
from pathlib import Path
import shutil

# --- Project Management ---
PROJECTS_ROOT = Path("projects")

def select_project():
    """顯示專案列表供使用者選擇，或建立新專案."""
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
                new_project_path.mkdir(exist_ok=True)
                for sub_dir in ["input_docs", "processed_docs", "pending_review", "needs_correction", "approved_qa"]:
                    (new_project_path / sub_dir).mkdir(exist_ok=True)
                print(f"專案 '{project_name}' 已建立.")
                return new_project_path
        elif choice.isdigit() and 1 <= int(choice) <= len(projects):
            return projects[int(choice) - 1]
        else:
            print("無效的選擇，請重新輸入.")
            input("按 Enter 鍵繼續...")

# --- Constants & Helpers ---
ITEMS_PER_PAGE = 10

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def pause(message="按 Enter 鍵繼續..."):
    input(f"\n{message}")

def save_as_markdown(data, output_path):
    content = f"### {data['question']}\n\n**答案:**\n{data['answer']}\n\n---\n*來源檔案: {data['source_file']}*\n*原始文本: {data['original_chunk']}*"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)

# --- UI Functions ---
def display_top_menu(project_name):
    clear_screen()
    print(f"--- 知識庫管理工具 ---")
    print(f"目前專案: {project_name}\n")
    print("1. 審核待處理的 QA")
    print("2. 瀏覽已批准的 QA")
    print("3. 瀏覽細讀評分結果")
    print("b. 返回專案選擇")
    print("q. 退出")
    return input("> ").lower()

def display_file_list(files, page, title):
    clear_screen()
    print(f"--- {title} --- \n")
    start_index = page * ITEMS_PER_PAGE
    end_index = start_index + ITEMS_PER_PAGE
    paginated_files = files[start_index:end_index]

    if not paginated_files:
        print("沒有找到任何檔案.")
        return

    for i, file_path in enumerate(paginated_files, start=start_index + 1):
        try:
            if file_path.suffix == '.json':
                with open(file_path, 'r', encoding='utf-8') as f:
                    item_text = json.load(f).get('question', '[無問題]')
            elif file_path.suffix == '.md':
                with open(file_path, 'r', encoding='utf-8') as f:
                    item_text = f.readline().strip().replace('### ', '')
            print(f"{i:2d}. {item_text} ({file_path.name})")
        except (json.JSONDecodeError, IOError) as e:
            print(f"{i:2d}. 讀取檔案時發生錯誤: {file_path.name} ({e})")

    print(f"\n第 {page + 1} 頁 / 共 {(len(files) - 1) // ITEMS_PER_PAGE + 1} 頁")
    print("請輸入編號以檢視，(n) 下一頁，(p) 上一頁，或 (b) 返回:")

# --- Reviewing Logic ---
def review_loop(project_path):
    pending_dir = project_path / "pending_review"
    approved_dir = project_path / "approved_qa"
    correction_dir = project_path / "needs_correction"
    page = 0
    while True:
        all_files = sorted(list(pending_dir.glob("*.json")))
        if not all_files:
            clear_screen()
            print("此專案沒有待審核的檔案.")
            pause()
            return
        display_file_list(all_files, page, f"待審核的 QA - {project_path.name}")
        choice = input("> ").lower()
        if choice == 'b': break
        elif choice == 'n' and (page + 1) * ITEMS_PER_PAGE < len(all_files): page += 1
        elif choice == 'p' and page > 0: page -= 1
        elif choice.isdigit() and 1 <= int(choice) <= len(all_files):
            handle_review_detail(all_files[int(choice) - 1], approved_dir, correction_dir)
        else: print("無效的輸入."); pause()

def handle_review_detail(file_path, approved_dir, correction_dir):
    try:
        with open(file_path, 'r', encoding='utf-8') as f: data = json.load(f)
    except (json.JSONDecodeError, IOError) as e: print(f"讀取 {file_path.name} 時發生錯誤: {e}"); pause(); return

    while True:
        clear_screen()
        print(f"--- 正在審核: {file_path.name} ---")
        print(f"\n[原始文本]\n{'-'*20}\n{data.get('original_chunk', 'N/A')}\n{'-'*20}")
        print(f"\n[生成的問題]\n問: {data.get('question', 'N/A')}")
        print(f"\n[生成的答案]\n答: {data.get('answer', 'N/A')}")
        print(f"\n{'='*50}\n操作: (a)批准 | (e)編輯 | (r)拒絕 | (d)刪除 | (b)返回列表")
        action = input("> ").lower()

        if action == 'a':
            save_as_markdown(data, approved_dir / file_path.with_suffix('.md').name); os.remove(file_path)
            print("\n✅ 已批准並儲存."); pause(); return
        elif action == 'e':
            new_q = input("\n請輸入新的問題 (Enter 保留原樣): "); data['question'] = new_q.strip() or data['question']
            new_a = input("請輸入新的答案 (Enter 保留原樣): "); data['answer'] = new_a.strip() or data['answer']
            save_as_markdown(data, approved_dir / file_path.with_suffix('.md').name); os.remove(file_path)
            print("\n✏️ 已編輯並批准!"); pause(); return
        elif action == 'r':
            data['user_notes'] = input("\n請提供拒絕的原因或修正建議: ")
            shutil.move(str(file_path), correction_dir / file_path.name)
            print(f"\n❌ 已拒絕並移動至 '{correction_dir.name}' 資料夾."); pause(); return
        elif action == 'd' and input("您確定要永久刪除此檔案嗎? (y/n): ").lower() == 'y':
            os.remove(file_path); print("\n🗑️ 檔案已刪除."); pause(); return
        elif action == 'b': return
        else: print("無效的操作."); pause()

# --- Browsing Logic ---
def browse_loop(project_path):
    approved_dir = project_path / "approved_qa"
    page = 0
    while True:
        all_files = sorted(list(approved_dir.glob("*.md")))
        if not all_files:
            clear_screen(); print("此專案沒有已批准的檔案."); pause(); return
        display_file_list(all_files, page, f"已批准的 QA - {project_path.name}")
        choice = input("> ").lower()
        if choice == 'b': break
        elif choice == 'n' and (page + 1) * ITEMS_PER_PAGE < len(all_files): page += 1
        elif choice == 'p' and page > 0: page -= 1
        elif choice.isdigit() and 1 <= int(choice) <= len(all_files):
            handle_browse_detail(all_files[int(choice) - 1])
        else: print("無效的輸入."); pause()

def handle_browse_detail(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f: content = f.read()
    except IOError as e: print(f"讀取檔案時發生錯誤: {e}"); pause(); return

    while True:
        clear_screen(); print(f"--- 正在瀏覽: {file_path.name} ---\n{content}\n{'='*50}")
        action = input("操作: (d)刪除 | (b)返回列表 > ").lower()
        if action == 'd' and input("您確定要永久刪除此已存檔的 QA 嗎? (y/n): ").lower() == 'y':
            os.remove(file_path); print("\n🗑️ 檔案已刪除."); pause(); return
        elif action == 'b': return
        else: print("無效的操作."); pause()

# --- Detailed Review Browsing Logic ---
def browse_detailed_reviews_loop(project_path):
    detailed_review_dir = project_path / "detailed_review"
    if not detailed_review_dir.exists():
        clear_screen()
        print("此專案沒有 'detailed_review' 資料夾。")
        print("請先執行主選單的 [5] 自動細讀與評分 功能。")
        pause()
        return

    # Load all files and their scores
    all_files_with_scores = []
    for file_path in detailed_review_dir.glob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                score = data.get('score', 0) # Default to 0 if score is missing
                all_files_with_scores.append({'path': file_path, 'score': score})
        except (json.JSONDecodeError, IOError):
            # Append with a score of -1 to indicate an error
            all_files_with_scores.append({'path': file_path, 'score': -1})

    if not all_files_with_scores:
        clear_screen()
        print("在 'detailed_review' 資料夾中沒有找到任何評分檔案。")
        pause()
        return

    # Ask for sorting preference
    while True:
        clear_screen()
        print("--- 瀏覽細讀評分結果 ---")
        print("請選擇排序方式：")
        print("1. 依分數從低到高")
        print("2. 依分數從高到低")
        print("3. 依檔案名稱")
        print("b. 返回")
        sort_choice = input("> ").lower()

        if sort_choice == '1':
            sorted_files = sorted(all_files_with_scores, key=lambda x: x['score'])
            break
        elif sort_choice == '2':
            sorted_files = sorted(all_files_with_scores, key=lambda x: x['score'], reverse=True)
            break
        elif sort_choice == '3':
            sorted_files = sorted(all_files_with_scores, key=lambda x: x['path'].name)
            break
        elif sort_choice == 'b':
            return
        else:
            print("無效的選擇。")
            pause()

    page = 0
    while True:
        display_detailed_review_list(sorted_files, page, f"細讀評分結果 - {project_path.name}")
        choice = input("> ").lower()
        if choice == 'b': break
        elif choice == 'n' and (page + 1) * ITEMS_PER_PAGE < len(sorted_files): page += 1
        elif choice == 'p' and page > 0: page -= 1
        elif choice.isdigit() and 1 <= int(choice) <= len(sorted_files):
            handle_detailed_review_detail(sorted_files[int(choice) - 1]['path'])
        else: print("無效的輸入."); pause()

def display_detailed_review_list(files_with_scores, page, title):
    clear_screen()
    print(f"--- {title} --- \n")
    start_index = page * ITEMS_PER_PAGE
    end_index = start_index + ITEMS_PER_PAGE
    paginated_files = files_with_scores[start_index:end_index]

    if not paginated_files:
        print("沒有找到任何檔案.")
        return

    for i, file_info in enumerate(paginated_files, start=start_index + 1):
        score = file_info['score']
        path = file_info['path']
        score_display = f"[{score}/5]" if score != -1 else "[讀取錯誤]"
        print(f"{i:2d}. {score_display} {path.name}")

    print(f"\n第 {page + 1} 頁 / 共 {(len(files_with_scores) - 1) // ITEMS_PER_PAGE + 1} 頁")
    print("請輸入編號以檢視，(n) 下一頁，(p) 上一頁，或 (b) 返回:")

def handle_detailed_review_detail(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f: data = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"讀取 {file_path.name} 時發生錯誤: {e}"); pause(); return

    while True:
        clear_screen()
        print(f"--- 正在檢視: {file_path.name} ---")
        print(f"\n[分數]: {data.get('score', 'N/A')} / 5")
        print(f"[理由]: {data.get('score_reason', 'N/A')}")
        print(f"\n{'='*20}")
        print(f"\n[AI 生成的摘要]\n{'*'*20}\n{data.get('summary', 'N/A')}\n{'*'*20}")
        print(f"\n[原始三句文本]\n{'*'*20}\n{data.get('original_3_sentence_chunk', 'N/A')}\n{'*'*20}")
        print(f"\n{'='*50}\n操作: (d)刪除 | (b)返回列表")
        action = input("> ").lower()

        if action == 'd' and input("您確定要永久刪除此評分檔案嗎? (y/n): ").lower() == 'y':
            os.remove(file_path); print("\n🗑️ 檔案已刪除."); pause(); return
        elif action == 'b': return
        else: print("無效的操作."); pause()

# --- Main Entry Point ---
def main():
    while True:
        project_path = select_project()
        if not project_path:
            break
        
        while True:
            choice = display_top_menu(project_path.name)
            if choice == '1': review_loop(project_path)
            elif choice == '2': browse_loop(project_path)
            elif choice == '3': browse_detailed_reviews_loop(project_path)
            elif choice == 'b': break
            elif choice == 'q': exit()
            else: print("無效的選擇，請重新輸入."); pause()

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
靜態 Vault 資料生成器
掃描 vaults 目錄並生成 vault-data.js 供靜態網頁使用
"""
import json
import re
from pathlib import Path
from datetime import datetime

def extract_frontmatter(content):
    """提取 frontmatter"""
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            try:
                import yaml
                frontmatter = yaml.safe_load(parts[1])
                clean_content = parts[2].strip()
                return frontmatter, clean_content
            except:
                pass
    return {}, content

def extract_links(content):
    """提取 wiki 連結"""
    links = []
    # 匹配 [[連結]] 或 [[連結|顯示文字]]
    pattern = r'\[\[([^\]]+)\]\]'
    matches = re.findall(pattern, content)
    
    for match in matches:
        if '|' in match:
            target, display = match.split('|', 1)
            links.append({
                'target': target.strip(),
                'display': display.strip(),
                'type': 'internal'
            })
        else:
            links.append({
                'target': match.strip(),
                'display': match.strip(),
                'type': 'internal'
            })
    
    return links

def scan_vault_directory(vault_path):
    """掃描單一 vault 目錄"""
    vault_path = Path(vault_path)
    
    if not vault_path.exists():
        return None
    
    files_data = []
    links_data = []
    
    # 掃描所有 .md 檔案
    for file_path in vault_path.rglob('*.md'):
        try:
            content = file_path.read_text(encoding='utf-8')
            frontmatter, clean_content = extract_frontmatter(content)
            
            # 計算相對路徑
            relative_path = file_path.relative_to(vault_path)
            
            # 提取連結
            file_links = extract_links(clean_content)
            
            # 建立檔案資料
            file_data = {
                'id': str(relative_path).replace('\\', '/').replace('.md', ''),
                'name': file_path.name,
                'path': str(relative_path).replace('\\', '/'),
                'title': frontmatter.get('title', file_path.stem),
                'type': get_file_type(relative_path),
                'size': len(content),
                'lastModified': datetime.fromtimestamp(file_path.stat().st_mtime).strftime('%Y-%m-%d'),
                'content': clean_content,
                'frontmatter': frontmatter,
                'links': file_links,
                'tags': frontmatter.get('tags', [])
            }
            
            files_data.append(file_data)
            
            # 收集連結資料
            for link in file_links:
                links_data.append({
                    'source': file_data['id'],
                    'target': link['target'],
                    'type': link['type']
                })
                
        except Exception as e:
            print(f"警告: 無法處理檔案 {file_path}: {e}")
            continue
    
    return {
        'files': files_data,
        'links': links_data,
        'statistics': {
            'totalFiles': len(files_data),
            'totalLinks': len(links_data),
            'lastUpdated': datetime.now().strftime('%Y-%m-%d'),
            'categories': get_categories_stats(files_data)
        }
    }

def get_file_type(path):
    """根據路徑判斷檔案類型"""
    path_str = str(path).lower()
    if '00-索引' in path_str or 'index' in path_str:
        return 'index'
    elif '01-概念' in path_str or 'concept' in path_str:
        return 'concept'
    elif '02-重點整理' in path_str or 'summary' in path_str:
        return 'summary'
    elif '03-原始文件' in path_str or 'document' in path_str:
        return 'document'
    elif '04-工具資源' in path_str or 'tool' in path_str:
        return 'tool'
    else:
        return 'other'

def get_categories_stats(files_data):
    """計算分類統計"""
    categories = {}
    for file_data in files_data:
        file_type = file_data['type']
        categories[file_type] = categories.get(file_type, 0) + 1
    return categories

def generate_vault_data_js():
    """生成所有 vault 的資料檔案"""
    vaults_dir = Path('vaults')
    
    if not vaults_dir.exists():
        print("❌ vaults 目錄不存在")
        return False
    
    all_vaults = {}
    projects_list = []
    
    # 掃描所有 vault
    for vault_dir in vaults_dir.iterdir():
        if vault_dir.is_dir():
            print(f"📁 掃描 vault: {vault_dir.name}")
            
            vault_data = scan_vault_directory(vault_dir)
            if vault_data:
                all_vaults[vault_dir.name] = vault_data
                
                projects_list.append({
                    'name': vault_dir.name,
                    'displayName': get_display_name(vault_dir.name),
                    'path': f'vaults/{vault_dir.name}',
                    'description': get_project_description(vault_dir.name),
                    'fileCount': vault_data['statistics']['totalFiles']
                })
                
                print(f"   ✅ 已處理 {vault_data['statistics']['totalFiles']} 個檔案")
            else:
                print(f"   ❌ 無法處理 vault {vault_dir.name}")
    
    # 生成 JavaScript 檔案
    js_content = f"""// 靜態 Vault 資料
// 自動生成於 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

window.VAULT_DATA = {json.dumps(all_vaults, ensure_ascii=False, indent=2)};

window.PROJECTS_DATA = {json.dumps(projects_list, ensure_ascii=False, indent=2)};
"""
    
    # 寫入檔案
    output_file = Path('vault-data.js')
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(js_content)
    
    print(f"\n🎉 成功生成 {output_file}")
    print(f"📊 總計:")
    print(f"   - {len(projects_list)} 個專案")
    print(f"   - {sum(v['statistics']['totalFiles'] for v in all_vaults.values())} 個檔案")
    print(f"   - {sum(v['statistics']['totalLinks'] for v in all_vaults.values())} 個連結")
    
    return True

def get_display_name(name):
    """取得專案顯示名稱"""
    name_map = {
        'demo_project': '演示專案',
        # 'TR_info': 'Removed for public release'
    }
    return name_map.get(name, name)

def get_project_description(name):
    """取得專案描述"""
    desc_map = {
        'demo_project': '系統演示用的範例專案',
        # 'TR_info': 'Removed for public release'
    }
    return desc_map.get(name, f'{name} 專案')

if __name__ == '__main__':
    print("🏢 靜態 Vault 資料生成器")
    print("=" * 40)
    generate_vault_data_js()

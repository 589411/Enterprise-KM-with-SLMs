#!/usr/bin/env python3
"""
Vault Viewer Server
為 vault 檢視器提供本地 HTTP 服務器和 API
"""
import os
import json
import http.server
import socketserver
import urllib.parse
from pathlib import Path
import threading
import webbrowser
import time
import mimetypes

class VaultViewerHandler(http.server.SimpleHTTPRequestHandler):
    """自定義請求處理器"""
    
    def __init__(self, *args, **kwargs):
        # 設置靜態檔案目錄
        self.vault_viewer_dir = Path(__file__).parent
        self.vaults_dir = self.vault_viewer_dir / "vaults"
        super().__init__(*args, directory=str(self.vault_viewer_dir), **kwargs)
    
    def do_GET(self):
        """處理 GET 請求"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        
        # API 路由
        if path.startswith('/api/'):
            self.handle_api_request(path, parsed_path.query)
        else:
            # 靜態檔案
            super().do_GET()
    
    def handle_api_request(self, path, query):
        """處理 API 請求"""
        try:
            if path == '/api/projects':
                self.send_projects_list()
            elif path.startswith('/api/vault/'):
                project_name = path.split('/')[-1]
                self.send_vault_structure(project_name)
            elif path.startswith('/api/file/'):
                parts = path.split('/')[3:]  # 去掉 'api', 'file'
                project_name = parts[0]
                file_path = '/'.join(parts[1:])
                self.send_file_content(project_name, file_path)
            else:
                self.send_error(404, "API endpoint not found")
        except Exception as e:
            self.send_error(500, f"Server error: {str(e)}")
    
    def send_projects_list(self):
        """發送專案列表"""
        projects = []
        
        if self.vaults_dir.exists():
            for vault_dir in self.vaults_dir.iterdir():
                if vault_dir.is_dir():
                    projects.append({
                        "name": vault_dir.name,
                        "displayName": self.get_display_name(vault_dir.name),
                        "path": str(vault_dir.relative_to(self.vault_viewer_dir)),
                        "description": self.get_project_description(vault_dir.name)
                    })
        
        self.send_json_response(projects)
    
    def send_vault_structure(self, project_name):
        """發送 vault 結構"""
        vault_dir = self.vaults_dir / project_name
        
        if not vault_dir.exists():
            self.send_error(404, f"Project {project_name} not found")
            return
        
        structure = {
            "index": [],
            "concepts": [],
            "summaries": [],
            "original": [],
            "files": {},
            "links": {}
        }
        
        # 掃描目錄結構
        for section_dir in vault_dir.iterdir():
            if section_dir.is_dir():
                section_name = section_dir.name
                files = self.scan_section_files(section_dir, section_name)
                
                if section_name.startswith("00-"):
                    structure["index"].extend(files)
                elif section_name.startswith("01-"):
                    structure["concepts"].extend(files)
                elif section_name.startswith("02-"):
                    structure["summaries"].extend(files)
                elif section_name.startswith("03-"):
                    structure["original"].extend(files)
        
        # 掃描根目錄的 .md 檔案
        for file_path in vault_dir.glob("*.md"):
            file_info = self.get_file_info(file_path, vault_dir)
            structure["original"].append(file_info)
        
        self.send_json_response(structure)
    
    def scan_section_files(self, section_dir, section_name):
        """掃描目錄中的檔案"""
        files = []
        for file_path in section_dir.glob("*.md"):
            file_info = self.get_file_info(file_path, section_dir.parent)
            files.append(file_info)
        return files
    
    def get_file_info(self, file_path, base_dir):
        """獲取檔案資訊"""
        relative_path = file_path.relative_to(base_dir)
        title = file_path.stem
        
        # 嘗試從檔案內容中提取標題和元數據
        try:
            content = file_path.read_text(encoding='utf-8')
            title, tags, file_type = self.extract_metadata(content, title)
        except Exception:
            tags = []
            file_type = "unknown"
        
        return {
            "name": file_path.name,
            "path": str(relative_path).replace('\\', '/'),
            "title": title,
            "type": file_type,
            "tags": tags
        }
    
    def extract_metadata(self, content, default_title):
        """從檔案內容中提取元數據"""
        title = default_title
        tags = []
        file_type = "unknown"
        
        lines = content.split('\n')
        
        # 檢查是否有 YAML frontmatter
        if lines and lines[0].strip() == '---':
            frontmatter_end = -1
            for i, line in enumerate(lines[1:], 1):
                if line.strip() == '---':
                    frontmatter_end = i
                    break
            
            if frontmatter_end > 0:
                frontmatter = '\n'.join(lines[1:frontmatter_end])
                try:
                    import yaml
                    metadata = yaml.safe_load(frontmatter)
                    if isinstance(metadata, dict):
                        title = metadata.get('title', title)
                        tags = metadata.get('tags', [])
                        file_type = metadata.get('type', file_type)
                except ImportError:
                    # 簡單解析
                    for line in frontmatter.split('\n'):
                        if line.startswith('title:'):
                            title = line.split(':', 1)[1].strip().strip('"\'')
                        elif line.startswith('tags:'):
                            tags_str = line.split(':', 1)[1].strip()
                            if tags_str.startswith('[') and tags_str.endswith(']'):
                                tags = [t.strip().strip('"\'') for t in tags_str[1:-1].split(',')]
                        elif line.startswith('type:'):
                            file_type = line.split(':', 1)[1].strip().strip('"\'')
        
        # 如果沒有 frontmatter，從第一個標題提取
        if title == default_title:
            for line in lines:
                if line.startswith('# '):
                    title = line[2:].strip()
                    break
        
        # 根據路徑推斷類型
        if file_type == "unknown":
            path_lower = default_title.lower()
            if "索引" in path_lower or "index" in path_lower:
                file_type = "index"
            elif "概念" in path_lower or "concept" in path_lower:
                file_type = "concept"
            elif "整理" in path_lower or "summary" in path_lower:
                file_type = "summary"
            else:
                file_type = "original"
        
        return title, tags, file_type
    
    def send_file_content(self, project_name, file_path):
        """發送檔案內容"""
        vault_dir = self.vaults_dir / project_name
        full_path = vault_dir / file_path
        
        if not full_path.exists() or not full_path.is_file():
            self.send_error(404, f"File {file_path} not found")
            return
        
        try:
            content = full_path.read_text(encoding='utf-8')
            self.send_text_response(content)
        except Exception as e:
            self.send_error(500, f"Error reading file: {str(e)}")
    
    def send_json_response(self, data):
        """發送 JSON 回應"""
        json_data = json.dumps(data, ensure_ascii=False, indent=2)
        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json_data.encode('utf-8'))
    
    def send_text_response(self, text):
        """發送文字回應"""
        self.send_response(200)
        self.send_header('Content-type', 'text/plain; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(text.encode('utf-8'))
    
    def get_display_name(self, project_name):
        """獲取專案顯示名稱"""
        display_names = {
            "TR_info": "Industrial Facility Info",
            "demo_project": "演示專案",
            "公文寫作": "公文寫作",
            "廢水": "廢水處理",
            "職安法": "職業安全法規",
            "bible": "聖經研讀"
        }
        return display_names.get(project_name, project_name)
    
    def get_project_description(self, project_name):
        """獲取專案描述"""
        descriptions = {
            "TR_info": "Industrial facility documentation",
            "demo_project": "系統演示用的範例專案",
            "公文寫作": "公文寫作規範與範例",
            "廢水": "廢水處理相關程序與法規",
            "職安法": "職業安全衛生法規與實務",
            "bible": "聖經研讀與註解"
        }
        return descriptions.get(project_name, f"{project_name} 專案")

def start_server(port=8080):
    """啟動服務器"""
    handler = VaultViewerHandler
    
    try:
        with socketserver.TCPServer(("", port), handler) as httpd:
            print(f"🚀 Vault Viewer 服務器已啟動")
            print(f"📍 本地地址: http://localhost:{port}")
            print(f"🌐 網路地址: http://0.0.0.0:{port}")
            print("按 Ctrl+C 停止服務器")
            
            # 延遲開啟瀏覽器
            def open_browser():
                time.sleep(1)
                webbrowser.open(f"http://localhost:{port}")
            
            browser_thread = threading.Thread(target=open_browser)
            browser_thread.daemon = True
            browser_thread.start()
            
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n🛑 服務器已停止")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"❌ 埠 {port} 已被使用，請嘗試其他埠")
            start_server(port + 1)
        else:
            print(f"❌ 啟動服務器失敗: {e}")

def main():
    """主函式"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Vault Viewer 服務器")
    parser.add_argument('--port', '-p', type=int, default=8080, 
                       help='服務器埠 (預設: 8080)')
    parser.add_argument('--no-browser', action='store_true',
                       help='不自動開啟瀏覽器')
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("🏢 企業知識庫 Vault 檢視器")
    print("=" * 50)
    
    # 檢查必要檔案
    vault_viewer_dir = Path(__file__).parent
    required_files = ['index.html', 'styles.css', 'app.js', 'vault-parser.js', 'graph-renderer.js']
    
    missing_files = [f for f in required_files if not (vault_viewer_dir / f).exists()]
    if missing_files:
        print(f"❌ 缺少必要檔案: {', '.join(missing_files)}")
        return
    
    if args.no_browser:
        # 修改以避免自動開啟瀏覽器
        original_open = webbrowser.open
        webbrowser.open = lambda url: None
    
    start_server(args.port)

if __name__ == "__main__":
    main()

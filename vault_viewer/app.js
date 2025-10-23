/**
 * 主應用程式 - 企業知識庫檢視器
 */
class VaultViewerApp {
    constructor() {
        this.currentProject = null;
        this.currentVault = null;
        this.currentFile = null;
        this.viewMode = 'document'; // 'document' 或 'graph'
        this.theme = 'dark';
        
        this.init();
    }

    async init() {
        this.showLoading();
        await this.loadProjects();
        this.setupEventListeners();
        this.setupUI();
        this.hideLoading();
    }

    showLoading() {
        document.getElementById('loading-overlay').classList.remove('hidden');
    }

    hideLoading() {
        document.getElementById('loading-overlay').classList.add('hidden');
    }

    async loadProjects() {
        try {
            const projects = await vaultParser.loadProjects();
            this.populateProjectSelector(projects);
        } catch (error) {
            console.error('載入專案失敗:', error);
            this.showError('載入專案失敗');
        }
    }

    populateProjectSelector(projects) {
        const selector = document.getElementById('project-select');
        selector.innerHTML = '<option value="">選擇專案</option>';
        
        projects.forEach(project => {
            const option = document.createElement('option');
            option.value = project.name;
            option.textContent = project.displayName;
            option.title = project.description;
            selector.appendChild(option);
        });
    }

    async loadProject(projectName) {
        if (!projectName) return;

        this.showLoading();
        try {
            this.currentProject = projectName;
            this.currentVault = await vaultParser.loadVaultStructure(projectName);
            this.populateFileTree();
            this.loadWelcomeContent();
            
            // 初始化圖形檢視器
            if (!window.graphRenderer) {
                window.graphRenderer = new GraphRenderer('knowledge-graph');
            }
            window.graphRenderer.loadData(this.currentVault);
            
        } catch (error) {
            console.error('載入專案失敗:', error);
            this.showError('載入專案失敗');
        }
        this.hideLoading();
    }

    populateFileTree() {
        if (!this.currentVault) return;

        // 索引文件
        this.populateTreeSection('index-items', this.currentVault.index, '📋');
        
        // 概念文件
        this.populateTreeSection('concepts-items', this.currentVault.concepts, '💡');
        
        // 重點整理
        this.populateTreeSection('summaries-items', this.currentVault.summaries, '📝');
        
        // 原始文件
        this.populateTreeSection('original-items', this.currentVault.original, '📄');
    }

    populateTreeSection(containerId, files, icon) {
        const container = document.getElementById(containerId);
        container.innerHTML = '';

        files.forEach(file => {
            const item = document.createElement('div');
            item.className = 'tree-item';
            item.dataset.path = file.path;
            
            item.innerHTML = `
                <span class="tree-item-icon">${icon}</span>
                <span class="tree-item-name">${file.title}</span>
            `;
            
            item.addEventListener('click', () => {
                this.selectFile(file.path);
            });
            
            container.appendChild(item);
        });
    }

    async selectFile(filePath) {
        // 更新UI狀態
        document.querySelectorAll('.tree-item').forEach(item => {
            item.classList.remove('active');
        });
        
        const selectedItem = document.querySelector(`[data-path="${filePath}"]`);
        if (selectedItem) {
            selectedItem.classList.add('active');
        }

        // 載入檔案內容
        await this.loadFileContent(filePath);
    }

    async loadFileContent(filePath) {
        this.showLoading();
        try {
            const fileData = await vaultParser.getFileContent(filePath);
            this.currentFile = fileData;
            this.displayFileContent(fileData);
        } catch (error) {
            console.error('載入檔案失敗:', error);
            this.showError('載入檔案失敗');
        }
        this.hideLoading();
    }

    displayFileContent(fileData) {
        const titleElement = document.getElementById('document-title');
        const typeElement = document.getElementById('document-type');
        const tagsElement = document.getElementById('document-tags');
        const contentElement = document.getElementById('document-content');

        // 設置標題
        titleElement.textContent = fileData.title || '未命名文件';
        
        // 設置類型
        if (fileData.type) {
            typeElement.innerHTML = `<span class="tag tag-type">${fileData.type}</span>`;
        }
        
        // 設置標籤
        if (fileData.tags && fileData.tags.length > 0) {
            tagsElement.innerHTML = fileData.tags
                .map(tag => `<span class="tag tag-category">${tag}</span>`)
                .join('');
        }

        // 渲染內容
        if (fileData.content) {
            const htmlContent = this.renderMarkdown(fileData.content);
            contentElement.innerHTML = htmlContent;
            
            // 處理內部連結
            this.processInternalLinks(contentElement);
            
            // 高亮代碼
            this.highlightCode(contentElement);
        }
    }

    renderMarkdown(content) {
        // 使用 marked.js 渲染 Markdown
        if (typeof marked !== 'undefined') {
            return marked.parse(content);
        }
        
        // 簡單的 Markdown 渲染（後備選項）
        return content
            .replace(/^# (.*$)/gim, '<h1>$1</h1>')
            .replace(/^## (.*$)/gim, '<h2>$1</h2>')
            .replace(/^### (.*$)/gim, '<h3>$1</h3>')
            .replace(/\*\*(.*)\*\*/gim, '<strong>$1</strong>')
            .replace(/\*(.*)\*/gim, '<em>$1</em>')
            .replace(/\n/gim, '<br>');
    }

    processInternalLinks(container) {
        // 處理 [[連結]] 格式
        const linkRegex = /\[\[([^\]]+)\]\]/g;
        
        container.innerHTML = container.innerHTML.replace(linkRegex, (match, linkText) => {
            const [target, alias] = linkText.split('|');
            const displayText = alias || target;
            
            return `<a href="#" class="internal-link" data-target="${target.trim()}">${displayText.trim()}</a>`;
        });

        // 為內部連結添加事件監聽器
        container.querySelectorAll('.internal-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const target = e.target.dataset.target;
                this.navigateToLink(target);
            });
        });
    }

    navigateToLink(target) {
        // 查找目標檔案
        if (!this.currentVault) return;

        const allFiles = [
            ...this.currentVault.index,
            ...this.currentVault.concepts,
            ...this.currentVault.summaries,
            ...this.currentVault.original
        ];

        const targetFile = allFiles.find(file => 
            file.title === target || file.name === target + '.md'
        );

        if (targetFile) {
            this.selectFile(targetFile.path);
        }
    }

    highlightCode(container) {
        if (typeof hljs !== 'undefined') {
            container.querySelectorAll('pre code').forEach(block => {
                hljs.highlightElement(block);
            });
        }
    }

    loadWelcomeContent() {
        const titleElement = document.getElementById('document-title');
        const contentElement = document.getElementById('document-content');
        
        titleElement.textContent = `歡迎使用 ${this.currentProject} 知識庫`;
        
        const stats = vaultParser.getStatistics();
        const welcomeHTML = `
            <div class="welcome-message">
                <h2>📚 專案概覽</h2>
                <div class="stats-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin: 2rem 0;">
                    <div class="stat-card" style="background: var(--accent-bg); padding: 1rem; border-radius: 8px;">
                        <h3>總檔案數</h3>
                        <div style="font-size: 2rem; color: var(--accent-color);">${stats.totalFiles}</div>
                    </div>
                    <div class="stat-card" style="background: var(--accent-bg); padding: 1rem; border-radius: 8px;">
                        <h3>連結數</h3>
                        <div style="font-size: 2rem; color: var(--success-color);">${stats.totalLinks}</div>
                    </div>
                </div>
                
                <h3>📁 檔案類型分布</h3>
                <ul style="list-style: none; padding: 0;">
                    ${Object.entries(stats.fileTypes).map(([type, count]) => 
                        `<li style="margin: 0.5rem 0;"><span class="tag tag-type">${type}</span> ${count} 個檔案</li>`
                    ).join('')}
                </ul>
                
                ${Object.keys(stats.tagCount).length > 0 ? `
                    <h3>🏷️ 熱門標籤</h3>
                    <div style="margin: 1rem 0;">
                        ${Object.entries(stats.tagCount)
                            .sort((a, b) => b[1] - a[1])
                            .slice(0, 10)
                            .map(([tag, count]) => 
                                `<span class="tag tag-category" style="margin: 0.25rem;">${tag} (${count})</span>`
                            ).join('')}
                    </div>
                ` : ''}
                
                <h3>🚀 開始探索</h3>
                <p>選擇左側的檔案開始瀏覽，或切換到圖形檢視查看知識關聯圖。</p>
            </div>
        `;
        
        contentElement.innerHTML = welcomeHTML;
    }

    setupEventListeners() {
        // 專案選擇器
        document.getElementById('project-select').addEventListener('change', (e) => {
            this.loadProject(e.target.value);
        });

        // 工具列按鈕
        document.getElementById('toggle-sidebar').addEventListener('click', () => {
            this.toggleSidebar();
        });

        document.getElementById('toggle-graph').addEventListener('click', () => {
            this.toggleViewMode();
        });

        document.getElementById('refresh-data').addEventListener('click', () => {
            if (this.currentProject) {
                this.loadProject(this.currentProject);
            }
        });

        document.getElementById('toggle-theme').addEventListener('click', () => {
            this.toggleTheme();
        });

        // 搜尋功能
        document.getElementById('search-input').addEventListener('input', (e) => {
            this.handleSearch(e.target.value);
        });

        document.getElementById('search-btn').addEventListener('click', () => {
            const query = document.getElementById('search-input').value;
            this.handleSearch(query);
        });

        // 樹狀目錄折疊
        document.querySelectorAll('.tree-header').forEach(header => {
            header.addEventListener('click', () => {
                this.toggleTreeSection(header);
            });
        });

        // 圖形控制
        document.getElementById('zoom-in')?.addEventListener('click', () => {
            window.graphRenderer?.zoomIn();
        });

        document.getElementById('zoom-out')?.addEventListener('click', () => {
            window.graphRenderer?.zoomOut();
        });

        document.getElementById('reset-zoom')?.addEventListener('click', () => {
            window.graphRenderer?.resetZoom();
        });

        document.getElementById('show-labels')?.addEventListener('change', (e) => {
            window.graphRenderer?.toggleLabels(e.target.checked);
        });

        document.getElementById('show-connections')?.addEventListener('change', (e) => {
            window.graphRenderer?.toggleConnections(e.target.checked);
        });

        // 節點選擇事件
        window.addEventListener('nodeSelected', (e) => {
            const node = e.detail.node;
            this.selectFile(node.id);
            this.switchToDocumentView();
        });

        // 鍵盤快捷鍵
        document.addEventListener('keydown', (e) => {
            this.handleKeyboard(e);
        });
    }

    setupUI() {
        // 設置初始主題
        this.applyTheme(this.theme);
        
        // 設置側邊欄初始狀態
        const sidebar = document.querySelector('.sidebar');
        if (window.innerWidth < 768) {
            sidebar.classList.add('collapsed');
        }
    }

    toggleSidebar() {
        const sidebar = document.querySelector('.sidebar');
        sidebar.classList.toggle('collapsed');
    }

    toggleViewMode() {
        this.viewMode = this.viewMode === 'document' ? 'graph' : 'document';
        
        const documentView = document.getElementById('document-view');
        const graphView = document.getElementById('graph-view');
        const toggleBtn = document.getElementById('toggle-graph');
        
        if (this.viewMode === 'graph') {
            documentView.style.display = 'none';
            graphView.style.display = 'block';
            toggleBtn.textContent = '📄';
            toggleBtn.title = '切換到文件檢視';
        } else {
            documentView.style.display = 'block';
            graphView.style.display = 'none';
            toggleBtn.textContent = '🔗';
            toggleBtn.title = '切換到圖形檢視';
        }
    }

    switchToDocumentView() {
        if (this.viewMode === 'graph') {
            this.toggleViewMode();
        }
    }

    toggleTheme() {
        this.theme = this.theme === 'dark' ? 'light' : 'dark';
        this.applyTheme(this.theme);
    }

    applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        const toggleBtn = document.getElementById('toggle-theme');
        toggleBtn.textContent = theme === 'dark' ? '☀️' : '🌙';
    }

    handleSearch(query) {
        if (!query.trim()) {
            this.clearSearch();
            return;
        }

        // 搜尋檔案
        const results = vaultParser.searchFiles(query);
        this.displaySearchResults(results);
        
        // 在圖形檢視中高亮搜尋結果
        if (window.graphRenderer) {
            window.graphRenderer.searchNodes(query);
        }
    }

    displaySearchResults(results) {
        // 可以在未來實現搜尋結果面板
        console.log('搜尋結果:', results);
    }

    clearSearch() {
        document.getElementById('search-input').value = '';
        
        if (window.graphRenderer) {
            window.graphRenderer.clearSearch();
        }
    }

    toggleTreeSection(header) {
        header.classList.toggle('collapsed');
        const items = header.nextElementSibling;
        items.classList.toggle('collapsed');
    }

    handleKeyboard(e) {
        // Ctrl/Cmd + F: 聚焦搜尋框
        if ((e.ctrlKey || e.metaKey) && e.key === 'f') {
            e.preventDefault();
            document.getElementById('search-input').focus();
        }
        
        // Ctrl/Cmd + G: 切換圖形檢視
        if ((e.ctrlKey || e.metaKey) && e.key === 'g') {
            e.preventDefault();
            this.toggleViewMode();
        }
        
        // Ctrl/Cmd + B: 切換側邊欄
        if ((e.ctrlKey || e.metaKey) && e.key === 'b') {
            e.preventDefault();
            this.toggleSidebar();
        }
    }

    showError(message) {
        // 簡單的錯誤顯示
        alert(message);
    }
}

// 初始化應用程式
document.addEventListener('DOMContentLoaded', () => {
    window.app = new VaultViewerApp();
});

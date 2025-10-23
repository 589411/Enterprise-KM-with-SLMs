/**
 * 靜態 Vault 檢視器應用程式
 * 主要控制器，協調所有組件
 */
class StaticVaultViewerApp {
    constructor() {
        this.vaultParser = new StaticVaultParser();
        this.graphRenderer = null;
        this.currentView = 'document'; // 'document' 或 'graph'
        this.currentFile = null;
        this.searchResults = [];
        this.isLoading = false;
        
        // DOM 元素
        this.elements = {};
        
        // 鍵盤快捷鍵
        this.shortcuts = {
            '/': () => this.focusSearch(),
            'Escape': () => this.clearSearch(),
            'g': () => this.toggleView()
        };
    }

    /**
     * 初始化應用程式
     */
    async initialize() {
        try {
            this.showLoading(true);
            
            // 初始化 DOM 元素
            this.initializeElements();
            
            // 載入數據
            await this.loadInitialData();
            
            // 設置事件監聽器
            this.setupEventListeners();
            
            // 初始化圖形渲染器
            this.initializeGraphRenderer();
            
            // 載入檔案結構
            await this.loadFileTree();
            
            // 設置主題
            this.initializeTheme();
            
            this.showLoading(false);
            
            console.log('靜態 Vault 檢視器初始化完成');
        } catch (error) {
            console.error('應用程式初始化失敗:', error);
            this.showError('應用程式初始化失敗: ' + error.message);
        }
    }

    /**
     * 初始化 DOM 元素引用
     */
    initializeElements() {
        this.elements = {
            loadingScreen: document.getElementById('loading-screen'),
            mainInterface: document.getElementById('main-interface'),
            currentProject: document.getElementById('current-project'),
            stats: document.getElementById('stats'),
            fileCount: document.getElementById('file-count'),
            linkCount: document.getElementById('link-count'),
            themeToggle: document.getElementById('theme-toggle'),
            viewToggle: document.getElementById('view-toggle'),
            sidebar: document.getElementById('sidebar'),
            searchInput: document.getElementById('search-input'),
            searchResults: document.getElementById('search-results'),
            fileTree: document.getElementById('file-tree'),
            contentArea: document.getElementById('content-area'),
            documentView: document.getElementById('document-view'),
            graphView: document.getElementById('graph-view'),
            knowledgeGraph: document.getElementById('knowledge-graph'),
            centerGraph: document.getElementById('center-graph'),
            resetZoom: document.getElementById('reset-zoom'),
            graphSearchInput: document.getElementById('graph-search-input')
        };
    }

    /**
     * 載入初始數據
     */
    async loadInitialData() {
        // 載入專案資訊
        const projectResult = await this.vaultParser.loadProject();
        if (projectResult.success) {
            this.updateProjectInfo(projectResult.data);
        }

        // 載入統計資訊
        const statsResult = await this.vaultParser.getStatistics();
        if (statsResult.success) {
            this.updateStatistics(statsResult.data);
        }
    }

    /**
     * 設置事件監聽器
     */
    setupEventListeners() {
        // 主題切換
        this.elements.themeToggle.addEventListener('click', () => this.toggleTheme());
        
        // 檢視模式切換
        this.elements.viewToggle.addEventListener('click', () => this.toggleView());
        
        // 搜尋功能
        this.elements.searchInput.addEventListener('input', (e) => this.handleSearch(e.target.value));
        this.elements.searchInput.addEventListener('focus', () => this.showSearchResults());
        this.elements.searchInput.addEventListener('blur', () => {
            // 延遲隱藏，讓點擊事件能觸發
            setTimeout(() => this.hideSearchResults(), 200);
        });
        
        // 圖形控制
        if (this.elements.centerGraph) {
            this.elements.centerGraph.addEventListener('click', () => this.centerGraph());
        }
        if (this.elements.resetZoom) {
            this.elements.resetZoom.addEventListener('click', () => this.resetGraphZoom());
        }
        if (this.elements.graphSearchInput) {
            this.elements.graphSearchInput.addEventListener('input', (e) => this.searchGraph(e.target.value));
        }
        
        // 鍵盤快捷鍵
        document.addEventListener('keydown', (e) => this.handleKeyboard(e));
        
        // 窗口大小變化
        window.addEventListener('resize', () => this.handleResize());
    }

    /**
     * 初始化圖形渲染器
     */
    initializeGraphRenderer() {
        if (typeof GraphRenderer !== 'undefined') {
            this.graphRenderer = new GraphRenderer('knowledge-graph');
            this.graphRenderer.onNodeClick = (nodeId) => this.handleNodeClick(nodeId);
        }
    }

    /**
     * 載入檔案樹
     */
    async loadFileTree() {
        try {
            const result = await this.vaultParser.loadVaultStructure();
            
            if (result.success) {
                this.renderFileTree(result.data.structure, result.data.files);
                await this.loadGraphData();
            } else {
                this.showError('載入檔案結構失敗: ' + result.error);
            }
        } catch (error) {
            console.error('載入檔案樹失敗:', error);
            this.showError('載入檔案樹失敗: ' + error.message);
        }
    }

    /**
     * 渲染檔案樹
     */
    renderFileTree(structure, files) {
        const treeHTML = this.generateTreeHTML(structure);
        this.elements.fileTree.innerHTML = treeHTML;
        
        // 為檔案連結添加點擊事件
        this.elements.fileTree.querySelectorAll('.file-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const fileId = link.dataset.fileId;
                this.loadFile(fileId);
            });
        });
        
        // 為目錄添加展開/收合功能
        this.elements.fileTree.querySelectorAll('.folder-toggle').forEach(toggle => {
            toggle.addEventListener('click', (e) => {
                e.preventDefault();
                const folder = toggle.closest('.folder');
                folder.classList.toggle('expanded');
            });
        });
    }

    /**
     * 產生檔案樹 HTML
     */
    generateTreeHTML(structure, level = 0) {
        let html = '';
        
        for (const [key, value] of Object.entries(structure)) {
            if (value.type === 'directory') {
                html += `
                <div class="folder ${level === 0 ? 'expanded' : ''}" style="margin-left: ${level * 20}px">
                    <div class="folder-header">
                        <a href="#" class="folder-toggle">
                            <span class="folder-icon">📁</span>
                            <span class="folder-name">${key}</span>
                        </a>
                    </div>
                    <div class="folder-content">
                        ${this.generateTreeHTML(value.children, level + 1)}
                        ${value.files ? value.files.map(file => `
                            <div class="file" style="margin-left: ${(level + 1) * 20}px">
                                <a href="#" class="file-link" data-file-id="${file.id}">
                                    <span class="file-icon">📄</span>
                                    <span class="file-name">${file.name}</span>
                                </a>
                            </div>
                        `).join('') : ''}
                    </div>
                </div>`;
            }
        }
        
        return html;
    }

    /**
     * 載入單一檔案
     */
    async loadFile(fileId) {
        try {
            this.showLoading(true, '載入檔案中...');
            
            const result = await this.vaultParser.loadFileContent(fileId);
            
            if (result.success) {
                this.currentFile = result.data;
                this.renderFileContent(result.data);
                this.updateActiveFile(fileId);
                
                // 切換到文件檢視
                if (this.currentView !== 'document') {
                    this.setView('document');
                }
            } else {
                this.showError('載入檔案失敗: ' + result.error);
            }
        } catch (error) {
            console.error('載入檔案失敗:', error);
            this.showError('載入檔案失敗: ' + error.message);
        } finally {
            this.showLoading(false);
        }
    }

    /**
     * 渲染檔案內容
     */
    renderFileContent(file) {
        let content = '';
        
        if (file.type === 'markdown') {
            // 處理 wiki 連結
            let processedContent = file.content.replace(/\[\[([^\]]+)\]\]/g, (match, linkText) => {
                return `<a href="#" class="wiki-link" data-link="${linkText}">${linkText}</a>`;
            });
            
            // 使用 marked 處理 Markdown
            if (typeof marked !== 'undefined') {
                content = marked.parse(processedContent);
            } else {
                content = `<pre>${processedContent}</pre>`;
            }
        } else {
            content = `<pre>${file.content}</pre>`;
        }
        
        const html = `
        <div class="document-header">
            <h1>${file.name}</h1>
            <div class="document-meta">
                <span class="document-path">${file.path}</span>
                <span class="document-date">最後修改: ${file.lastModified}</span>
            </div>
        </div>
        <div class="document-content">
            ${content}
        </div>`;
        
        this.elements.documentView.innerHTML = html;
        
        // 為 wiki 連結添加點擊事件
        this.elements.documentView.querySelectorAll('.wiki-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                this.handleWikiLink(link.dataset.link);
            });
        });
        
        // 語法高亮
        if (typeof hljs !== 'undefined') {
            this.elements.documentView.querySelectorAll('pre code').forEach(block => {
                hljs.highlightElement(block);
            });
        }
    }

    /**
     * 處理 wiki 連結點擊
     */
    async handleWikiLink(linkText) {
        // 嘗試找到匹配的檔案
        const result = await this.vaultParser.searchFiles(linkText);
        
        if (result.success && result.data.length > 0) {
            const file = result.data[0].file;
            this.loadFile(file.id);
        } else {
            this.showError(`找不到連結: ${linkText}`);
        }
    }

    /**
     * 載入圖形數據
     */
    async loadGraphData() {
        if (!this.graphRenderer) return;
        
        try {
            const result = await this.vaultParser.getGraphData();
            
            if (result.success) {
                this.graphRenderer.setData(result.data.nodes, result.data.links);
            }
        } catch (error) {
            console.error('載入圖形數據失敗:', error);
        }
    }

    /**
     * 處理搜尋
     */
    async handleSearch(query) {
        if (!query || query.trim() === '') {
            this.hideSearchResults();
            return;
        }
        
        try {
            const result = await this.vaultParser.searchFiles(query);
            
            if (result.success) {
                this.searchResults = result.data;
                this.renderSearchResults(result.data);
                this.showSearchResults();
            }
        } catch (error) {
            console.error('搜尋失敗:', error);
        }
    }

    /**
     * 渲染搜尋結果
     */
    renderSearchResults(results) {
        if (results.length === 0) {
            this.elements.searchResults.innerHTML = '<div class="search-no-results">沒有找到結果</div>';
            return;
        }
        
        const html = results.map(result => `
        <div class="search-result" data-file-id="${result.file.id}">
            <div class="search-result-title">${result.file.name}</div>
            <div class="search-result-path">${result.file.path}</div>
            <div class="search-result-snippet">${result.snippet}</div>
        </div>`).join('');
        
        this.elements.searchResults.innerHTML = html;
        
        // 添加點擊事件
        this.elements.searchResults.querySelectorAll('.search-result').forEach(result => {
            result.addEventListener('click', () => {
                const fileId = result.dataset.fileId;
                this.loadFile(fileId);
                this.hideSearchResults();
                this.elements.searchInput.blur();
            });
        });
    }

    /**
     * 顯示/隱藏搜尋結果
     */
    showSearchResults() {
        this.elements.searchResults.style.display = 'block';
    }

    hideSearchResults() {
        this.elements.searchResults.style.display = 'none';
    }

    /**
     * 清除搜尋
     */
    clearSearch() {
        this.elements.searchInput.value = '';
        this.hideSearchResults();
        this.elements.searchInput.blur();
    }

    /**
     * 焦點到搜尋框
     */
    focusSearch() {
        this.elements.searchInput.focus();
    }

    /**
     * 切換檢視模式
     */
    toggleView() {
        const newView = this.currentView === 'document' ? 'graph' : 'document';
        this.setView(newView);
    }

    /**
     * 設置檢視模式
     */
    setView(view) {
        this.currentView = view;
        
        if (view === 'document') {
            this.elements.documentView.style.display = 'block';
            this.elements.graphView.style.display = 'none';
            this.elements.viewToggle.textContent = '📊';
            this.elements.viewToggle.title = '切換到圖形檢視';
        } else {
            this.elements.documentView.style.display = 'none';
            this.elements.graphView.style.display = 'block';
            this.elements.viewToggle.textContent = '📄';
            this.elements.viewToggle.title = '切換到文件檢視';
            
            // 載入圖形
            if (this.graphRenderer) {
                this.graphRenderer.render();
            }
        }
    }

    /**
     * 切換主題
     */
    toggleTheme() {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
    }

    /**
     * 設置主題
     */
    setTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        this.elements.themeToggle.textContent = theme === 'dark' ? '☀️' : '🌙';
        localStorage.setItem('vault-viewer-theme', theme);
    }

    /**
     * 初始化主題
     */
    initializeTheme() {
        const savedTheme = localStorage.getItem('vault-viewer-theme');
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        const theme = savedTheme || (prefersDark ? 'dark' : 'light');
        this.setTheme(theme);
    }

    /**
     * 處理鍵盤事件
     */
    handleKeyboard(e) {
        // 避免在輸入框中觸發快捷鍵
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
            if (e.key === 'Escape') {
                e.target.blur();
            }
            return;
        }
        
        const shortcut = this.shortcuts[e.key];
        if (shortcut) {
            e.preventDefault();
            shortcut();
        }
    }

    /**
     * 處理視窗大小變化
     */
    handleResize() {
        if (this.graphRenderer && this.currentView === 'graph') {
            this.graphRenderer.handleResize();
        }
    }

    /**
     * 處理圖形節點點擊
     */
    handleNodeClick(nodeId) {
        this.loadFile(nodeId);
    }

    /**
     * 圖形控制方法
     */
    centerGraph() {
        if (this.graphRenderer) {
            this.graphRenderer.centerGraph();
        }
    }

    resetGraphZoom() {
        if (this.graphRenderer) {
            this.graphRenderer.resetZoom();
        }
    }

    searchGraph(query) {
        if (this.graphRenderer) {
            this.graphRenderer.searchNodes(query);
        }
    }

    /**
     * 更新專案資訊
     */
    updateProjectInfo(project) {
        if (this.elements.currentProject) {
            this.elements.currentProject.textContent = project.name;
        }
    }

    /**
     * 更新統計資訊
     */
    updateStatistics(stats) {
        if (this.elements.fileCount) {
            this.elements.fileCount.textContent = stats.totalFiles;
        }
        if (this.elements.linkCount) {
            this.elements.linkCount.textContent = stats.totalLinks;
        }
    }

    /**
     * 更新活動檔案顯示
     */
    updateActiveFile(fileId) {
        // 移除舊的活動狀態
        this.elements.fileTree.querySelectorAll('.file-link.active').forEach(link => {
            link.classList.remove('active');
        });
        
        // 添加新的活動狀態
        const activeLink = this.elements.fileTree.querySelector(`[data-file-id="${fileId}"]`);
        if (activeLink) {
            activeLink.classList.add('active');
            
            // 展開父目錄
            let parent = activeLink.closest('.folder');
            while (parent) {
                parent.classList.add('expanded');
                parent = parent.parentElement.closest('.folder');
            }
        }
    }

    /**
     * 顯示載入狀態
     */
    showLoading(show, message = '載入中...') {
        if (show) {
            this.elements.loadingScreen.style.display = 'flex';
            if (message) {
                const loadingText = this.elements.loadingScreen.querySelector('p');
                if (loadingText) {
                    loadingText.textContent = message;
                }
            }
            this.elements.mainInterface.style.display = 'none';
        } else {
            this.elements.loadingScreen.style.display = 'none';
            this.elements.mainInterface.style.display = 'block';
        }
    }

    /**
     * 顯示錯誤訊息
     */
    showError(message) {
        console.error(message);
        alert(message); // 簡單的錯誤顯示，可以改進
    }
}

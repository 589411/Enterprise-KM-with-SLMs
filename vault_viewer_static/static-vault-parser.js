/**
 * 靜態 Vault 解析器
 * 用於處理靜態數據而非 API 調用
 */
class StaticVaultParser {
    constructor() {
        this.data = window.VAULT_DATA || {};
        this.searchIndex = window.SEARCH_INDEX || {};
    }

    /**
     * 載入專案資訊
     */
    async loadProject() {
        return {
            success: true,
            data: this.data.project || {
                name: "企業知識庫",
                description: "靜態知識庫檢視器",
                lastUpdated: new Date().toISOString().split('T')[0]
            }
        };
    }

    /**
     * 載入檔案結構
     */
    async loadVaultStructure() {
        try {
            const files = this.data.files || [];
            
            // 建立檔案樹結構
            const structure = this.buildFileTree(files);
            
            return {
                success: true,
                data: {
                    structure: structure,
                    files: files,
                    totalFiles: files.length
                }
            };
        } catch (error) {
            console.error('載入檔案結構失敗:', error);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 建立檔案樹結構
     */
    buildFileTree(files) {
        const tree = {};
        
        files.forEach(file => {
            const pathParts = file.path.split('/');
            let current = tree;
            
            // 建立目錄結構
            for (let i = 0; i < pathParts.length - 1; i++) {
                const part = pathParts[i];
                if (!current[part]) {
                    current[part] = {
                        type: 'directory',
                        children: {},
                        files: []
                    };
                }
                current = current[part].children;
            }
            
            // 加入檔案
            const fileName = pathParts[pathParts.length - 1];
            const dirName = pathParts[pathParts.length - 2] || 'root';
            
            if (!current.files) {
                current.files = [];
            }
            
            // 找到正確的目錄並加入檔案
            let targetDir = tree;
            for (let i = 0; i < pathParts.length - 1; i++) {
                targetDir = targetDir[pathParts[i]];
                if (targetDir && targetDir.children) {
                    targetDir = targetDir.children;
                } else if (targetDir) {
                    break;
                }
            }
            
            if (targetDir && targetDir.files) {
                targetDir.files.push({
                    id: file.id,
                    name: fileName,
                    path: file.path,
                    type: file.type,
                    size: file.size,
                    lastModified: file.lastModified
                });
            }
        });
        
        return tree;
    }

    /**
     * 載入單一檔案內容
     */
    async loadFileContent(fileId) {
        try {
            const file = this.data.files.find(f => f.id === fileId);
            
            if (!file) {
                return {
                    success: false,
                    error: '檔案不存在'
                };
            }
            
            return {
                success: true,
                data: {
                    id: file.id,
                    name: file.name,
                    path: file.path,
                    content: file.content,
                    type: file.type,
                    size: file.size,
                    lastModified: file.lastModified
                }
            };
        } catch (error) {
            console.error('載入檔案內容失敗:', error);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 搜尋檔案
     */
    async searchFiles(query) {
        try {
            if (!query || query.trim() === '') {
                return {
                    success: true,
                    data: []
                };
            }
            
            const searchTerm = query.toLowerCase().trim();
            const results = [];
            
            // 在檔案名稱中搜尋
            this.data.files.forEach(file => {
                if (file.name.toLowerCase().includes(searchTerm) ||
                    file.path.toLowerCase().includes(searchTerm)) {
                    results.push({
                        file: file,
                        type: 'filename',
                        snippet: file.name
                    });
                }
            });
            
            // 在檔案內容中搜尋
            this.data.files.forEach(file => {
                if (file.content && file.content.toLowerCase().includes(searchTerm)) {
                    const content = file.content.toLowerCase();
                    const index = content.indexOf(searchTerm);
                    const start = Math.max(0, index - 50);
                    const end = Math.min(content.length, index + searchTerm.length + 50);
                    const snippet = file.content.substring(start, end);
                    
                    results.push({
                        file: file,
                        type: 'content',
                        snippet: '...' + snippet + '...'
                    });
                }
            });
            
            // 使用預建索引搜尋
            if (this.searchIndex[searchTerm]) {
                this.searchIndex[searchTerm].forEach(fileId => {
                    const file = this.data.files.find(f => f.id === fileId);
                    if (file && !results.some(r => r.file.id === fileId)) {
                        results.push({
                            file: file,
                            type: 'indexed',
                            snippet: file.name
                        });
                    }
                });
            }
            
            return {
                success: true,
                data: results.slice(0, 20) // 限制結果數量
            };
        } catch (error) {
            console.error('搜尋失敗:', error);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 取得知識圖譜數據
     */
    async getGraphData() {
        try {
            const nodes = this.data.files.map(file => ({
                id: file.id,
                name: file.name,
                type: this.getNodeType(file.path),
                path: file.path,
                size: file.size || 100
            }));
            
            const links = this.data.links || [];
            
            return {
                success: true,
                data: {
                    nodes: nodes,
                    links: links
                }
            };
        } catch (error) {
            console.error('載入圖譜數據失敗:', error);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 根據路徑判斷節點類型
     */
    getNodeType(path) {
        if (path.includes('00-索引')) return 'index';
        if (path.includes('01-概念')) return 'concept';
        if (path.includes('02-重點整理')) return 'summary';
        if (path.includes('03-原始文件')) return 'document';
        if (path.includes('04-工具資源')) return 'tool';
        return 'other';
    }

    /**
     * 取得統計資訊
     */
    async getStatistics() {
        try {
            const stats = this.data.statistics || {};
            
            return {
                success: true,
                data: {
                    totalFiles: this.data.files ? this.data.files.length : 0,
                    totalLinks: this.data.links ? this.data.links.length : 0,
                    lastUpdated: stats.lastUpdated || new Date().toISOString().split('T')[0],
                    categories: stats.categories || {}
                }
            };
        } catch (error) {
            console.error('載入統計資訊失敗:', error);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 取得標籤資訊
     */
    async getTags() {
        try {
            return {
                success: true,
                data: this.data.tags || []
            };
        } catch (error) {
            console.error('載入標籤失敗:', error);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 根據標籤篩選檔案
     */
    async getFilesByTag(tagName) {
        try {
            const tag = this.data.tags.find(t => t.name === tagName);
            if (!tag) {
                return {
                    success: false,
                    error: '標籤不存在'
                };
            }
            
            const files = tag.files.map(fileId => 
                this.data.files.find(f => f.id === fileId)
            ).filter(f => f !== undefined);
            
            return {
                success: true,
                data: files
            };
        } catch (error) {
            console.error('載入標籤檔案失敗:', error);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 取得檔案的相關連結
     */
    getFileLinks(fileId) {
        const incomingLinks = this.data.links.filter(link => link.target === fileId);
        const outgoingLinks = this.data.links.filter(link => link.source === fileId);
        
        return {
            incoming: incomingLinks,
            outgoing: outgoingLinks
        };
    }

    /**
     * 解析檔案中的 wiki 連結
     */
    parseWikiLinks(content) {
        const wikiLinkRegex = /\[\[([^\]]+)\]\]/g;
        const links = [];
        let match;
        
        while ((match = wikiLinkRegex.exec(content)) !== null) {
            links.push(match[1]);
        }
        
        return links;
    }
}

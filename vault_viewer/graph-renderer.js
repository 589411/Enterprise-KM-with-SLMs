/**
 * Graph Renderer - 使用 D3.js 渲染知識關聯圖
 */
class GraphRenderer {
    constructor(containerId) {
        this.container = d3.select(`#${containerId}`);
        this.width = 0;
        this.height = 0;
        this.nodes = [];
        this.links = [];
        this.simulation = null;
        this.svg = null;
        this.g = null;
        this.nodeElements = null;
        this.linkElements = null;
        this.labelElements = null;
        this.zoom = null;
        this.selectedNode = null;

        this.colors = {
            index: '#7c3aed',
            concept: '#10b981',
            summary: '#f59e0b',
            original: '#6b7280'
        };

        this.init();
    }

    init() {
        this.updateDimensions();
        this.setupSVG();
        this.setupSimulation();
        this.setupEventListeners();
    }

    updateDimensions() {
        const rect = this.container.node().getBoundingClientRect();
        this.width = rect.width;
        this.height = rect.height;
    }

    setupSVG() {
        // 清除現有內容
        this.container.selectAll('*').remove();

        this.svg = this.container
            .append('svg')
            .attr('width', this.width)
            .attr('height', this.height);

        // 設置縮放
        this.zoom = d3.zoom()
            .scaleExtent([0.1, 4])
            .on('zoom', (event) => {
                this.g.attr('transform', event.transform);
            });

        this.svg.call(this.zoom);

        // 創建主要群組
        this.g = this.svg.append('g');

        // 創建連結群組
        this.g.append('g').attr('class', 'links');
        
        // 創建節點群組
        this.g.append('g').attr('class', 'nodes');
        
        // 創建標籤群組
        this.g.append('g').attr('class', 'labels');
    }

    setupSimulation() {
        this.simulation = d3.forceSimulation()
            .force('link', d3.forceLink().id(d => d.id).distance(100))
            .force('charge', d3.forceManyBody().strength(-300))
            .force('center', d3.forceCenter(this.width / 2, this.height / 2))
            .force('collision', d3.forceCollide().radius(30));
    }

    setupEventListeners() {
        // 監聽視窗大小變化
        window.addEventListener('resize', () => {
            this.updateDimensions();
            this.svg
                .attr('width', this.width)
                .attr('height', this.height);
            
            this.simulation
                .force('center', d3.forceCenter(this.width / 2, this.height / 2))
                .alpha(0.3)
                .restart();
        });
    }

    /**
     * 載入並渲染圖形數據
     */
    loadData(vaultStructure) {
        this.prepareData(vaultStructure);
        this.render();
    }

    prepareData(structure) {
        // 準備節點數據
        this.nodes = [];
        this.links = [];

        const allFiles = [
            ...structure.index.map(f => ({ ...f, category: 'index' })),
            ...structure.concepts.map(f => ({ ...f, category: 'concept' })),
            ...structure.summaries.map(f => ({ ...f, category: 'summary' })),
            ...structure.original.map(f => ({ ...f, category: 'original' }))
        ];

        // 創建節點
        allFiles.forEach(file => {
            this.nodes.push({
                id: file.path,
                title: file.title,
                category: file.category,
                type: file.type,
                tags: file.tags || [],
                size: this.calculateNodeSize(file),
                color: this.colors[file.category] || '#6b7280'
            });
        });

        // 創建連結
        structure.links.forEach((link, linkId) => {
            this.links.push({
                source: link.source,
                target: link.target,
                type: link.type || 'internal'
            });
        });

        // 添加基於標籤的隱含連結
        this.addTagBasedLinks();
    }

    calculateNodeSize(file) {
        let size = 8; // 基礎大小
        
        // 根據類型調整大小
        switch (file.category) {
            case 'index':
                size = 15;
                break;
            case 'concept':
                size = 12;
                break;
            case 'summary':
                size = 10;
                break;
            case 'original':
                size = 8;
                break;
        }

        // 根據標籤數量調整
        if (file.tags && file.tags.length > 0) {
            size += file.tags.length * 2;
        }

        return Math.min(size, 20);
    }

    addTagBasedLinks() {
        // 找出共享標籤的檔案並建立連結
        const tagGroups = {};
        
        this.nodes.forEach(node => {
            if (node.tags && node.tags.length > 0) {
                node.tags.forEach(tag => {
                    if (!tagGroups[tag]) {
                        tagGroups[tag] = [];
                    }
                    tagGroups[tag].push(node.id);
                });
            }
        });

        // 為共享標籤的檔案建立連結
        Object.values(tagGroups).forEach(group => {
            if (group.length > 1) {
                for (let i = 0; i < group.length; i++) {
                    for (let j = i + 1; j < group.length; j++) {
                        // 檢查是否已存在連結
                        const existingLink = this.links.find(link => 
                            (link.source === group[i] && link.target === group[j]) ||
                            (link.source === group[j] && link.target === group[i])
                        );
                        
                        if (!existingLink) {
                            this.links.push({
                                source: group[i],
                                target: group[j],
                                type: 'tag-based'
                            });
                        }
                    }
                }
            }
        });
    }

    render() {
        // 渲染連結
        this.linkElements = this.g.select('.links')
            .selectAll('.link')
            .data(this.links)
            .join('line')
            .attr('class', 'link')
            .attr('stroke-width', d => d.type === 'internal' ? 2 : 1)
            .attr('stroke-opacity', d => d.type === 'internal' ? 0.8 : 0.4)
            .attr('stroke', d => d.type === 'internal' ? '#6366f1' : '#9ca3af');

        // 渲染節點
        this.nodeElements = this.g.select('.nodes')
            .selectAll('.node')
            .data(this.nodes)
            .join('circle')
            .attr('class', 'node')
            .attr('r', d => d.size)
            .attr('fill', d => d.color)
            .attr('stroke', '#fff')
            .attr('stroke-width', 2)
            .style('cursor', 'pointer')
            .call(this.drag());

        // 渲染標籤
        this.labelElements = this.g.select('.labels')
            .selectAll('.label')
            .data(this.nodes)
            .join('text')
            .attr('class', 'node-label')
            .attr('dx', 0)
            .attr('dy', d => d.size + 15)
            .style('font-size', '12px')
            .style('text-anchor', 'middle')
            .style('fill', 'var(--text-primary)')
            .text(d => this.truncateText(d.title, 15));

        // 設置事件處理
        this.setupNodeEvents();

        // 更新模擬
        this.simulation
            .nodes(this.nodes)
            .on('tick', () => this.ticked());

        this.simulation
            .force('link')
            .links(this.links);

        this.simulation.alpha(1).restart();
    }

    setupNodeEvents() {
        this.nodeElements
            .on('click', (event, d) => {
                this.selectNode(d);
                // 觸發自定義事件
                window.dispatchEvent(new CustomEvent('nodeSelected', { 
                    detail: { node: d } 
                }));
            })
            .on('mouseover', (event, d) => {
                this.highlightNode(d);
                this.showTooltip(event, d);
            })
            .on('mouseout', (event, d) => {
                this.unhighlightNode(d);
                this.hideTooltip();
            });
    }

    selectNode(node) {
        // 重設所有節點樣式
        this.nodeElements
            .attr('stroke-width', 2)
            .attr('stroke', '#fff');

        // 高亮選中的節點
        this.nodeElements
            .filter(d => d.id === node.id)
            .attr('stroke-width', 4)
            .attr('stroke', '#7c3aed');

        this.selectedNode = node;

        // 高亮相關連結
        this.highlightConnections(node);
    }

    highlightNode(node) {
        this.nodeElements
            .filter(d => d.id === node.id)
            .attr('stroke-width', 3);
    }

    unhighlightNode(node) {
        if (!this.selectedNode || this.selectedNode.id !== node.id) {
            this.nodeElements
                .filter(d => d.id === node.id)
                .attr('stroke-width', 2);
        }
    }

    highlightConnections(node) {
        // 重設所有連結樣式
        this.linkElements
            .attr('stroke-opacity', 0.2)
            .attr('stroke-width', 1);

        // 高亮相關連結
        this.linkElements
            .filter(d => d.source.id === node.id || d.target.id === node.id)
            .attr('stroke-opacity', 0.8)
            .attr('stroke-width', 2)
            .attr('stroke', '#7c3aed');

        // 高亮相關節點
        const connectedNodeIds = new Set();
        this.links.forEach(link => {
            if (link.source.id === node.id) {
                connectedNodeIds.add(link.target.id);
            } else if (link.target.id === node.id) {
                connectedNodeIds.add(link.source.id);
            }
        });

        this.nodeElements
            .attr('opacity', d => 
                d.id === node.id || connectedNodeIds.has(d.id) ? 1 : 0.3
            );

        this.labelElements
            .attr('opacity', d => 
                d.id === node.id || connectedNodeIds.has(d.id) ? 1 : 0.3
            );
    }

    showTooltip(event, node) {
        const tooltip = d3.select('body')
            .append('div')
            .attr('class', 'graph-tooltip')
            .style('position', 'absolute')
            .style('background', 'var(--secondary-bg)')
            .style('border', '1px solid var(--border-color)')
            .style('border-radius', '6px')
            .style('padding', '8px 12px')
            .style('font-size', '12px')
            .style('color', 'var(--text-primary)')
            .style('box-shadow', '0 4px 6px rgba(0, 0, 0, 0.1)')
            .style('pointer-events', 'none')
            .style('z-index', '1000');

        let content = `<strong>${node.title}</strong><br>`;
        content += `類型: ${node.category}<br>`;
        if (node.tags && node.tags.length > 0) {
            content += `標籤: ${node.tags.join(', ')}`;
        }

        tooltip.html(content)
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px');
    }

    hideTooltip() {
        d3.selectAll('.graph-tooltip').remove();
    }

    ticked() {
        this.linkElements
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        this.nodeElements
            .attr('cx', d => d.x)
            .attr('cy', d => d.y);

        this.labelElements
            .attr('x', d => d.x)
            .attr('y', d => d.y + d.size + 15);
    }

    drag() {
        return d3.drag()
            .on('start', (event, d) => {
                if (!event.active) this.simulation.alphaTarget(0.3).restart();
                d.fx = d.x;
                d.fy = d.y;
            })
            .on('drag', (event, d) => {
                d.fx = event.x;
                d.fy = event.y;
            })
            .on('end', (event, d) => {
                if (!event.active) this.simulation.alphaTarget(0);
                d.fx = null;
                d.fy = null;
            });
    }

    // 工具方法
    truncateText(text, maxLength) {
        return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
    }

    // 縮放控制
    zoomIn() {
        this.svg.transition().call(
            this.zoom.scaleBy, 1.5
        );
    }

    zoomOut() {
        this.svg.transition().call(
            this.zoom.scaleBy, 1 / 1.5
        );
    }

    resetZoom() {
        this.svg.transition().call(
            this.zoom.transform,
            d3.zoomIdentity
        );
    }

    // 搜尋和篩選
    searchNodes(query) {
        const queryLower = query.toLowerCase();
        
        this.nodeElements
            .attr('opacity', d => 
                d.title.toLowerCase().includes(queryLower) ||
                (d.tags && d.tags.some(tag => tag.toLowerCase().includes(queryLower)))
                ? 1 : 0.2
            );

        this.labelElements
            .attr('opacity', d => 
                d.title.toLowerCase().includes(queryLower) ||
                (d.tags && d.tags.some(tag => tag.toLowerCase().includes(queryLower)))
                ? 1 : 0.2
            );
    }

    clearSearch() {
        this.nodeElements.attr('opacity', 1);
        this.labelElements.attr('opacity', 1);
        this.linkElements
            .attr('stroke-opacity', 0.6)
            .attr('stroke-width', 1);
    }

    // 顯示/隐藏元素
    toggleLabels(show) {
        this.labelElements.style('display', show ? 'block' : 'none');
    }

    toggleConnections(show) {
        this.linkElements.style('display', show ? 'block' : 'none');
    }
}

// 創建全域實例
window.graphRenderer = null;

// Add this to a new file: static/js/workflow-agents.js

class WorkflowAgents {
    constructor() {
        this.agents = [];
        this.connections = [];
        this.selectedNode = null;
        this.socket = window.socketHandler?.socket;
        
        // Initialize canvas and layers
        this.canvas = document.getElementById('workflow-canvas');
        this.connectionsLayer = document.getElementById('connections-layer');
        
        this.initializeEventListeners();
        this.loadAgents();
    }

    async loadAgents() {
        try {
            // Load agents from server
            const response = await fetch('/api/agents');
            const data = await response.json();
            
            if (data.status === 'success') {
                this.agents = data.agents;
                this.populateAgentComponents();
            }
        } catch (error) {
            console.error('Error loading agents:', error);
            this.showNotification('Error loading agents', 'error');
        }
    }

    populateAgentComponents() {
        // Group agents by category
        const categories = {
            'Triggers': this.agents.filter(a => a.metadata?.type === 'trigger'),
            'Actions': this.agents.filter(a => a.metadata?.type === 'action'),
            'Logic': this.agents.filter(a => a.metadata?.type === 'logic')
        };

        // Add agents to sidebar
        Object.entries(categories).forEach(([category, agents]) => {
            const container = document.querySelector(`#${category.toLowerCase()} .space-y-3`);
            if (!container) return;

            agents.forEach(agent => {
                const agentEl = this.createAgentElement(agent);
                container.appendChild(agentEl);
            });
        });
    }

    createAgentElement(agent) {
        const el = document.createElement('div');
        el.className = 'component-item';
        el.draggable = true;
        el.dataset.type = agent.name;
        el.dataset.agentId = agent.id;
        el.dataset.version = agent.version;

        // Add connection endpoints
        const topEndpoint = document.createElement('div');
        topEndpoint.className = 'node-endpoint node-endpoint-top';
        
        const bottomEndpoint = document.createElement('div');
        bottomEndpoint.className = 'node-endpoint node-endpoint-bottom';

        // Add agent content
        el.innerHTML = `
            <div class="flex items-center p-2 bg-white rounded-lg shadow-sm">
                <svg class="w-6 h-6 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                          d="${this.getAgentIcon(agent.metadata?.type)}"/>
                </svg>
                <span class="ml-2 text-sm font-medium">${agent.name}</span>
            </div>
        `;

        el.prepend(topEndpoint);
        el.appendChild(bottomEndpoint);

        // Add drag event listeners
        this.addDragListeners(el);

        return el;
    }

    addDragListeners(element) {
        element.addEventListener('dragstart', (e) => {
            e.dataTransfer.setData('text/plain', JSON.stringify({
                type: element.dataset.type,
                agentId: element.dataset.agentId,
                version: element.dataset.version
            }));
            element.classList.add('dragging');
        });

        element.addEventListener('dragend', () => {
            element.classList.remove('dragging');
        });
    }

    initializeEventListeners() {
        // Canvas drop handling
        this.canvas.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'copy';
        });

        this.canvas.addEventListener('drop', (e) => {
            e.preventDefault();
            const data = JSON.parse(e.dataTransfer.getData('text/plain'));
            const bounds = this.canvas.getBoundingClientRect();
            
            // Create node at drop position
            this.createNode(
                data,
                e.clientX - bounds.left,
                e.clientY - bounds.top
            );
        });

        // Connection handling
        this.canvas.addEventListener('mousedown', (e) => {
            const endpoint = e.target.closest('.node-endpoint');
            if (endpoint) {
                this.startConnection(endpoint, e);
            }
        });

        // Node selection
        this.canvas.addEventListener('click', (e) => {
            const node = e.target.closest('.workflow-node');
            if (node) {
                this.selectNode(node);
            }
        });
    }

    createNode(data, x, y) {
        const node = document.createElement('div');
        node.className = 'workflow-node absolute';
        node.dataset.agentId = data.agentId;
        node.dataset.version = data.version;
        node.style.left = `${x}px`;
        node.style.top = `${y}px`;

        const agent = this.agents.find(a => a.id === data.agentId);
        
        node.innerHTML = `
            <div class="node-content p-4 bg-white rounded-lg shadow-lg">
                <div class="flex items-center mb-2">
                    <svg class="w-6 h-6 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="${this.getAgentIcon(agent.metadata?.type)}"/>
                    </svg>
                    <span class="ml-2 font-medium">${agent.name}</span>
                </div>
                <div class="text-sm text-gray-500">${agent.metadata?.description || ''}</div>
            </div>
            <div class="node-endpoint node-endpoint-top"></div>
            <div class="node-endpoint node-endpoint-bottom"></div>
        `;

        this.canvas.appendChild(node);
        this.makeNodeDraggable(node);

        // Notify server
        if (this.socket) {
            this.socket.emit('workflow_update', {
                type: 'node_added',
                node: {
                    id: data.agentId,
                    position: { x, y },
                    data: {
                        type: data.type,
                        version: data.version
                    }
                }
            });
        }
    }

    makeNodeDraggable(node) {
        let isDragging = false;
        let startPos = { x: 0, y: 0 };

        node.addEventListener('mousedown', (e) => {
            if (e.target.closest('.node-endpoint')) return;
            
            isDragging = true;
            startPos = {
                x: e.clientX - node.offsetLeft,
                y: e.clientY - node.offsetTop
            };
            node.classList.add('dragging');
        });

        document.addEventListener('mousemove', (e) => {
            if (!isDragging) return;

            const x = e.clientX - startPos.x;
            const y = e.clientY - startPos.y;
            
            node.style.left = `${x}px`;
            node.style.top = `${y}px`;
            
            this.updateConnections(node);
        });

        document.addEventListener('mouseup', () => {
            if (!isDragging) return;
            
            isDragging = false;
            node.classList.remove('dragging');

            // Notify position update
            if (this.socket) {
                this.socket.emit('workflow_update', {
                    type: 'node_moved',
                    nodeId: node.dataset.agentId,
                    position: {
                        x: parseInt(node.style.left),
                        y: parseInt(node.style.top)
                    }
                });
            }
        });
    }

    startConnection(endpoint, event) {
        const connection = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        connection.setAttribute('class', 'workflow-connection-preview');
        this.connectionsLayer.appendChild(connection);

        const startPos = this.getEndpointPosition(endpoint);
        
        const updateConnection = (e) => {
            const endPos = {
                x: e.clientX - this.canvas.getBoundingClientRect().left,
                y: e.clientY - this.canvas.getBoundingClientRect().top
            };
            
            connection.setAttribute('d', this.generatePath(startPos, endPos));
        };

        const finishConnection = (e) => {
            const targetEndpoint = e.target.closest('.node-endpoint');
            
            if (targetEndpoint && targetEndpoint !== endpoint) {
                this.createConnection(endpoint, targetEndpoint);
            }
            
            connection.remove();
            document.removeEventListener('mousemove', updateConnection);
            document.removeEventListener('mouseup', finishConnection);
        };

        document.addEventListener('mousemove', updateConnection);
        document.addEventListener('mouseup', finishConnection);
    }

    createConnection(sourceEndpoint, targetEndpoint) {
        const sourceNode = sourceEndpoint.closest('.workflow-node');
        const targetNode = targetEndpoint.closest('.workflow-node');
        
        if (!sourceNode || !targetNode) return;

        const connection = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        connection.setAttribute('class', 'workflow-connection');
        connection.dataset.source = sourceNode.dataset.agentId;
        connection.dataset.target = targetNode.dataset.agentId;

        this.connectionsLayer.appendChild(connection);
        this.updateConnection(connection);

        // Notify server
        if (this.socket) {
            this.socket.emit('workflow_update', {
                type: 'connection_added',
                connection: {
                    source: sourceNode.dataset.agentId,
                    target: targetNode.dataset.agentId
                }
            });
        }
    }

    updateConnections(node) {
        const connections = Array.from(this.connectionsLayer.children);
        connections.forEach(conn => {
            if (conn.dataset.source === node.dataset.agentId || 
                conn.dataset.target === node.dataset.agentId) {
                this.updateConnection(conn);
            }
        });
    }

    updateConnection(connection) {
        const sourceNode = document.querySelector(`.workflow-node[data-agent-id="${connection.dataset.source}"]`);
        const targetNode = document.querySelector(`.workflow-node[data-agent-id="${connection.dataset.target}"]`);
        
        if (!sourceNode || !targetNode) return;

        const sourcePos = this.getEndpointPosition(sourceNode.querySelector('.node-endpoint-bottom'));
        const targetPos = this.getEndpointPosition(targetNode.querySelector('.node-endpoint-top'));
        
        connection.setAttribute('d', this.generatePath(sourcePos, targetPos));
    }

    getEndpointPosition(endpoint) {
        const rect = endpoint.getBoundingClientRect();
        const canvasRect = this.canvas.getBoundingClientRect();
        
        return {
            x: rect.left + rect.width / 2 - canvasRect.left,
            y: rect.top + rect.height / 2 - canvasRect.top
        };
    }

    generatePath(start, end) {
        const controlPoint1 = {
            x: start.x,
            y: start.y + (end.y - start.y) / 2
        };
        
        const controlPoint2 = {
            x: end.x,
            y: start.y + (end.y - start.y) / 2
        };

        return `M ${start.x} ${start.y} C ${controlPoint1.x} ${controlPoint1.y}, ${controlPoint2.x} ${controlPoint2.y}, ${end.x} ${end.y}`;
    }

    getAgentIcon(type) {
        const icons = {
            'trigger': 'M13 10V3L4 14h7v7l9-11h-7z',
            'action': 'M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4',
            'logic': 'M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z',
            'default': 'M13 10V3L4 14h7v7l9-11h-7z'
        };
        
        return icons[type] || icons.default;
    }

    showNotification(message, type) {
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        
        document.getElementById('notification-container').appendChild(notification);
        
        setTimeout(() => {
            notification.classList.add('hiding');
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
}

// Initialize when document is ready
document.addEventListener('DOMContentLoaded', () => {
    window.workflowAgents = new WorkflowAgents();
});
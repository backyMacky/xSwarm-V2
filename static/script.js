// jQuery example: On document ready
$(document).ready(() => {
  console.log("jQuery is ready!");

  // Toastr example
  toastr.success("Welcome! All scripts loaded successfully.");
});


async function fetchAgents() {
  try {
    const response = await fetch('agents/agents.json');
    if (!response.ok) {
      throw new Error('Failed to fetch agents.json');
    }
    const agents = await response.json();
    return agents;
  } catch (error) {
    console.error('Error fetching agents:', error);
    toastr.error('Failed to load agents');
    return [];
  }
}

class PipelineBuilder {
    constructor(agentDefinitions) {
        this.jsPlumbInstance = jsPlumb.getInstance();
        this.agentDefinitions = agentDefinitions;
        this.agents = new Map();
        this.initJsPlumb();
        this.initAgentLibrary();
        this.setupEventListeners();
    }

    initJsPlumb() {
        this.jsPlumbInstance.setContainer('pipelineCanvas');
        this.jsPlumbInstance.importDefaults({
            Connector: ['Bezier', { curviness: 50 }],
            Endpoint: 'Dot',
            EndpointStyle: { fill: '#3b82f6', width: 8, height: 8 },
            PaintStyle: { stroke: '#3b82f6', strokeWidth: 2 },
            HoverPaintStyle: { stroke: '#1d4ed8', strokeWidth: 3 },
        });
    }

    initAgentLibrary() {
        const agentLibrary = document.getElementById('agentLibrary');
        agentLibrary.innerHTML = '';

        this.agentDefinitions.forEach(agent => {
            const agentElement = this.createAgentElement(agent);
            agentLibrary.appendChild(agentElement);
        });

        interact('.agent-template')
            .draggable({
                inertia: true,
                autoScroll: true,
                onstart: event => {
                    event.target.classList.add('dragging', 'border-blue-500', 'shadow-lg');
                },
                onmove: event => {
                    const target = event.target;
                    const x = (parseFloat(target.getAttribute('data-x') || 0) + event.dx);
                    const y = (parseFloat(target.getAttribute('data-y') || 0) + event.dy);
                    target.style.transform = `translate(${x}px, ${y}px)`;
                    target.setAttribute('data-x', x);
                    target.setAttribute('data-y', y);
                },
                onend: event => {
                    event.target.classList.remove('dragging', 'border-blue-500', 'shadow-lg');
                    event.target.removeAttribute('data-x');
                    event.target.removeAttribute('data-y');
                    event.target.style.transform = '';

                    const pipelineCanvas = document.getElementById('pipelineCanvas');
                    const pipelineCanvasRect = pipelineCanvas.getBoundingClientRect();
                    const agentX = event.clientX - pipelineCanvasRect.left;
                    const agentY = event.clientY - pipelineCanvasRect.top;

                    if (agentX >= 0 && agentX <= pipelineCanvasRect.width && agentY >= 0 && agentY <= pipelineCanvasRect.height) {
                        const agentType = event.target.getAttribute('data-agent-type');
                        this.addAgentToPipeline(agentType, agentX, agentY);
                    }
                }
            });
    }

    createAgentElement(agent) {
        const agentElement = document.createElement('div');
        agentElement.classList.add('agent-template', 'p-4', 'bg-white', 'rounded-lg', 'shadow-md', 'mb-4', 'cursor-grab', 'border-2', 'border-transparent', 'hover:border-gray-300', 'transition', 'duration-200');
        agentElement.setAttribute('data-agent-type', agent.name);
        agentElement.innerHTML = `
            <h3 class="text-lg font-semibold mb-2">${agent.name}</h3>
            <p class="text-gray-600 text-sm">${agent.metadata.description}</p>
            <div class="mt-2">
                ${agent.metadata.tags.map(tag => `<span class="inline-block bg-gray-200 rounded-full px-2 py-1 text-xs font-semibold text-gray-700 mr-2">${tag}</span>`).join('')}
            </div>
        `;
        return agentElement;
    }

    addAgentToPipeline(agentType, x, y) {
        const agentId = `agent-${Date.now()}`;
        const agentElement = this.createPipelineAgentElement(agentType, agentId);
        agentElement.style.left = `${x}px`;
        agentElement.style.top = `${y}px`;

        const pipelineCanvas = document.getElementById('pipelineCanvas');
        pipelineCanvas.appendChild(agentElement);

        this.agents.set(agentId, { type: agentType, id: agentId });

        this.jsPlumbInstance.draggable(agentElement, {
            containment: 'parent',
            stop: (params) => {
                this.agents.get(agentId).position = params.pos;
            }
        });

        this.jsPlumbInstance.makeSource(agentElement, {
            filter: '.output',
            anchor: 'Right',
            connectorStyle: { stroke: '#3b82f6', strokeWidth: 2 },
            connectionType: 'basic'
        });

        this.jsPlumbInstance.makeTarget(agentElement, {
            dropOptions: { hoverClass: 'hover' },
            anchor: 'Left',
            allowLoopback: false
        });

        this.updateAgentCount();
        this.flashElement(agentElement);
    }

    createPipelineAgentElement(agentType, agentId) {
        const agentConfig = this.getAgentConfig(agentType);

        const agentElement = document.createElement('div');
        agentElement.id = agentId;
        agentElement.classList.add('agent', 'p-4', 'rounded-lg', 'shadow-md', 'bg-white', 'border-2', 'border-blue-500', 'relative');
        agentElement.setAttribute('data-agent-type', agentType);
        agentElement.innerHTML = `
            <button class="remove-button absolute top-2 right-2 text-gray-400 hover:text-gray-700">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" class="h-4 w-4">
                    <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd" />
                </svg>
            </button>
            <h3 class="text-lg font-semibold mb-2">${agentConfig.name}</h3>
            <p class="text-gray-600 text-sm">${agentConfig.metadata.description}</p>
            <div class="mt-2 flex justify-between">
                <div class="input bg-blue-100 text-blue-800 text-sm font-medium px-2.5 py-0.5 rounded-full">Input</div>
                <div class="output bg-green-100 text-green-800 text-sm font-medium px-2.5 py-0.5 rounded-full cursor-pointer">Output</div>
            </div>
        `;

        agentElement.querySelector('.remove-button').addEventListener('click', () => {
            this.removeAgent(agentId);
        });

        return agentElement;
    }

    getAgentConfig(agentType) {
        return this.agentDefinitions.find(agent => agent.name === agentType);
    }

    setupEventListeners() {
        this.jsPlumbInstance.bind('connection', info => {
            const sourceAgentId = info.source.id;
            const targetAgentId = info.target.id;
            this.agents.get(sourceAgentId).outputs = this.agents.get(sourceAgentId).outputs || [];
            this.agents.get(sourceAgentId).outputs.push(targetAgentId);
            this.agents.get(targetAgentId).inputs = this.agents.get(targetAgentId).inputs || [];
            this.agents.get(targetAgentId).inputs.push(sourceAgentId);
        });

        this.jsPlumbInstance.bind('connectionDetached', info => {
            const sourceAgentId = info.source.id;
            const targetAgentId = info.target.id;
            this.agents.get(sourceAgentId).outputs = this.agents.get(sourceAgentId).outputs.filter(id => id !== targetAgentId);
            this.agents.get(targetAgentId).inputs = this.agents.get(targetAgentId).inputs.filter(id => id !== sourceAgentId);
        });

        document.getElementById('saveButton').addEventListener('click', () => {
            this.savePipeline();
        });

        document.getElementById('clearButton').addEventListener('click', () => {
            this.clearPipeline();
        });

        document.getElementById('exportButton').addEventListener('click', () => {
            this.exportPipeline();
        });

        document.getElementById('importButton').addEventListener('click', () => {
            document.getElementById('importInput').click();
        });

        document.getElementById('importInput').addEventListener('change', (event) => {
            this.importPipeline(event.target.files[0]);
        });
    }

    updateAgentCount() {
        const agentCount = document.getElementById('agentCount');
        agentCount.textContent = this.agents.size;
    }

    flashElement(element) {
        element.classList.add('bg-green-100');
        setTimeout(() => {
            element.classList.remove('bg-green-100');
        }, 1000);
    }

    removeAgent(agentId) {
        if (confirm('Are you sure you want to remove this agent?')) {
            this.jsPlumbInstance.remove(agentId);
            this.agents.delete(agentId);
            this.updateAgentCount();
        }
    }

    async savePipeline() {
        const pipelineData = {
            agents: Array.from(this.agents.values()),
            connections: this.jsPlumbInstance.getAllConnections().map(conn => ({
                source: conn.source.id,
                target: conn.target.id
            }))
        };

        try {
            const response = await fetch('/save-pipeline', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(pipelineData)
            });

            if (response.ok) {
                toastr.success('Pipeline saved successfully');
            } else {
                toastr.error('Failed to save pipeline');
            }
        } catch (error) {
            console.error('Error saving pipeline:', error);
            toastr.error('An error occurred while saving the pipeline');
        }
    }

    clearPipeline() {
        if (confirm('Are you sure you want to clear the pipeline?')) {
            this.jsPlumbInstance.reset();
            this.agents.clear();
            this.updateAgentCount();
        }
    }

    exportPipeline() {
        const pipelineData = {
            agents: Array.from(this.agents.values()),
            connections: this.jsPlumbInstance.getAllConnections().map(conn => ({
                source: conn.source.id,
                target: conn.target.id
            }))
        };

        const dataStr = JSON.stringify(pipelineData, null, 2);
        const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
        const exportFileDefaultName = 'pipeline.json';

        const linkElement = document.createElement('a');
        linkElement.setAttribute('href', dataUri);
        linkElement.setAttribute('download', exportFileDefaultName);
        linkElement.click();

        toastr.success('Pipeline exported successfully');
    }

    importPipeline(file) {
        const reader = new FileReader();
        reader.onload = (event) => {
            const pipelineData = JSON.parse(event.target.result);
            this.loadPipeline(pipelineData);
            toastr.success('Pipeline imported successfully');
        };
        reader.readAsText(file);
    }

    loadPipeline(pipelineData) {
        this.clearPipeline();

        pipelineData.agents.forEach(agent => {
            const agentElement = this.createPipelineAgentElement(agent.type, agent.id);
            agentElement.style.left = `${agent.position[0]}px`;
            agentElement.style.top = `${agent.position[1]}px`;
            document.getElementById('pipelineCanvas').appendChild(agentElement);
            this.agents.set(agent.id, agent);
        });

        pipelineData.connections.forEach(connection => {
            this.jsPlumbInstance.connect({
                source: connection.source,
                target: connection.target
            });
        });

        this.updateAgentCount();
    }
}

document.addEventListener('DOMContentLoaded', async () => {
    const agentDefinitions = await fetchAgents();
    new PipelineBuilder(agentDefinitions);

    toastr.options = {
        positionClass: 'toast-top-right',
        preventDuplicates: true,
        progressBar: true
    };
});
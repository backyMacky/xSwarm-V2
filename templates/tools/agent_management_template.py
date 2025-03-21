AGENT_MANAGEMENT_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>AI Business Analyzer - Agent Management</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css" rel="stylesheet">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/jquery/3.6.0/jquery.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/lodash.js/4.17.21/lodash.min.js"></script>
    <style>
        /* Reuse existing styles from your main template */
        .gradient-bg {
            background: linear-gradient(120deg, #84fab0 0%, #8fd3f4 100%);
            min-height: 100vh;
        }

        .animate-fade-in {
            animation: fadeIn 0.3s ease-out forwards;
        }

        .animate-fade-out {
            animation: fadeOut 0.3s ease-out forwards;
        }

        .animate-slide-up {
            animation: slideUp 0.3s ease-out forwards;
        }

        @keyframes fadeIn {
            from {
                opacity: 0;
                transform: translateY(10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes fadeOut {
            from {
                opacity: 1;
                transform: translateY(0);
            }
            to {
                opacity: 0;
                transform: translateY(10px);
            }
        }

        @keyframes slideUp {
            from {
                transform: translateY(20px);
                opacity: 0;
            }
            to {
                transform: translateY(0);
                opacity: 1;
            }
        }

        .sticky-header {
            position: sticky;
            top: 0;
            z-index: 40;
            backdrop-filter: blur(8px);
            background: rgba(255, 255, 255, 0.9);
            padding: 1rem 0;
            transition: all 0.3s ease;
            border-bottom: 1px solid rgba(209, 213, 219, 0.3);
        }

        .header-container {
            max-width: 1280px;
            margin: 0 auto;
            padding: 0 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .glass-card {
            background: rgba(255, 255, 255, 0.95);
            border: 1px solid rgba(255, 255, 255, 0.2);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }

        .glass-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
        }

        /* Function Map Entry Animations */
        .function-entry {
            transition: all 0.3s ease;
        }

        .function-entry.removing {
            transform: translateX(100%);
            opacity: 0;
        }

        /* Form Validation Styles */
        .invalid-input {
            border-color: #EF4444;
        }

        .invalid-input:focus {
            box-shadow: 0 0 0 1px #EF4444;
        }

        /* Notification Styles */
        .notification {
            transition: all 0.3s ease;
        }

        .notification.success {
            background-color: #10B981;
        }

        .notification.error {
            background-color: #EF4444;
        }
    </style>
</head>
<body class="gradient-bg min-h-screen">
    <!-- Header Section -->
    <header class="sticky-header">
    <div class="header-container">
        <div class="logo-section flex items-center space-x-4">
            <h1 class="text-3xl font-bold text-gray-800">AI Business Analyzer</h1>
            <span class="px-2 py-1 text-sm bg-blue-100 text-blue-800 rounded-full">Pro</span>
        </div>
        <nav class="flex items-center space-x-6">
            <a href="/" class="nav-link {{ 'active' if request.path == '/' }}">Dashboard</a>
            <a href="/monitor" class="nav-link {{ 'active' if request.path == '/monitor' }}">Monitor</a>
            <a href="/manage/agents" class="nav-link {{ 'active' if request.path == '/manage/agents' }}">Agents</a>
            <a href="/domains" class="nav-link {{ 'active' if request.path == '/domains' }}">Domains</a>
            <div class="relative" id="helpDropdown">
                <button class="text-gray-600 hover:text-gray-900 flex items-center space-x-1">
                    <span>Help</span>
                    <svg class="w-4 h-4 transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/>
                    </svg>
                </button>
                <div class="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg hidden py-2">
                    <a href="#" class="block px-4 py-2 text-gray-700 hover:bg-gray-100">Documentation</a>
                    <a href="#" class="block px-4 py-2 text-gray-700 hover:bg-gray-100">API Reference</a>
                    <a href="#" class="block px-4 py-2 text-gray-700 hover:bg-gray-100">Best Practices</a>
                </div>
            </div>
        </nav>
    </div>
</header>

    <main class="container mx-auto px-4 py-8">
        <!-- Overview Section -->
        <div class="mb-8 glass-card p-6 rounded-xl">
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h2 class="text-2xl font-semibold text-gray-800">Agent Directory</h2>
                    <p class="text-gray-600">Manage and configure AI business analysis agents</p>
                </div>
                <button onclick="showAddAgentForm()" class="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 flex items-center gap-2">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6"/>
                    </svg>
                    Add New Agent
                </button>
            </div>

            <!-- Quick Stats -->
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                <div class="bg-white rounded-lg p-4 shadow-sm">
                    <div class="flex items-center justify-between">
                        <div>
                            <p class="text-gray-500 text-sm">Total Agents</p>
                            <h3 class="text-2xl font-bold text-gray-900">{{ agents|length }}</h3>
                        </div>
                        <div class="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                            <svg class="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"/>
                            </svg>
                        </div>
                    </div>
                </div>
                
                <div class="bg-white rounded-lg p-4 shadow-sm">
                    <div class="flex items-center justify-between">
                        <div>
                            <p class="text-gray-500 text-sm">Active Types</p>
                            <h3 class="text-2xl font-bold text-gray-900">
                                {{ agents|map(attribute='metadata.type')|unique|list|length }}
                            </h3>
                        </div>
                        <div class="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center">
                            <svg class="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
                            </svg>
                        </div>
                    </div>
                </div>

                <div class="bg-white rounded-lg p-4 shadow-sm">
                    <div class="flex items-center justify-between">
                        <div>
                            <p class="text-gray-500 text-sm">Latest Version</p>
                            <h3 class="text-2xl font-bold text-gray-900">{{ agents|map(attribute='version')|max }}</h3>
                        </div>
                        <div class="w-10 h-10 bg-purple-100 rounded-full flex items-center justify-center">
                            <svg class="w-6 h-6 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>
                            </svg>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Search and Filter Bar -->
        <div class="mb-6 flex items-center justify-between">
            <div class="flex-1 max-w-md">
                <div class="relative">
                    <input type="text" 
                           id="agentSearch" 
                           placeholder="Search agents..."
                           class="w-full pl-10 pr-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-blue-400 focus:border-transparent">
                    <div class="absolute left-3 top-2.5">
                        <svg class="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
                        </svg>
                    </div>
                </div>
            </div>
            
            <div class="flex items-center space-x-4">
                <select id="filterType" class="rounded-lg border border-gray-300 py-2 px-4 focus:ring-2 focus:ring-blue-400 focus:border-transparent">
                    <option value="">All Types</option>
                    {% for type in agents|map(attribute='metadata.type')|unique %}
                        <option value="{{ type }}">{{ type|title }}</option>
                    {% endfor %}
                </select>
                
                <select id="sortOrder" class="rounded-lg border border-gray-300 py-2 px-4 focus:ring-2 focus:ring-blue-400 focus:border-transparent">
                    <option value="name-asc">Name (A-Z)</option>
                    <option value="name-desc">Name (Z-A)</option>
                    <option value="version-desc">Latest Version</option>
                    <option value="version-asc">Oldest Version</option>
                </select>
            </div>
        </div>

            <!-- Replace the Agent Grid section in your template -->
            <div id="agentGrid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {% for agent in agents %}
                <div class="agent-card bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-all duration-300" 
                     data-agent-name="{{ agent.name }}"
                     data-agent-data='{{ agent|tojson }}'
                     data-agent-type="{{ agent.metadata.type if agent.metadata.type else '' }}">
                    <div class="flex justify-between items-start mb-4">
                        <div class="flex items-center">
                            <div class="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center">
                                <svg class="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                          d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
                                </svg>
                            </div>
                            <div class="ml-3">
                                <h3 class="text-lg font-semibold text-gray-800">{{ agent.name|title }}</h3>
                                <p class="text-sm text-gray-500">v{{ agent.version }}</p>
                            </div>
                        </div>
                        <div class="flex space-x-2">
                            <button onclick="editAgent('{{ agent.name }}')" 
                                    class="edit-agent-btn text-blue-600 hover:text-blue-800"
                                    data-agent-name="{{ agent.name }}">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                          d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>
                                </svg>
                            </button>
                            <button onclick="confirmDeleteAgent('{{ agent.name }}')" class="text-red-600 hover:text-red-800">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>
                                </svg>
                            </button>
                        </div>
                    </div>
                    <div class="space-y-2">
                        <p class="text-sm text-gray-600 line-clamp-2">{{ agent.metadata.description }}</p>
                        <div class="flex flex-wrap gap-2">
                            {% for tag in agent.metadata.tags[:3] %}
                            <span class="text-xs px-2 py-1 bg-blue-50 text-blue-600 rounded-full">{{ tag }}</span>
                            {% endfor %}
                            {% if agent.metadata.tags|length > 3 %}
                            <span class="text-xs px-2 py-1 bg-gray-50 text-gray-500 rounded-full">
                                +{{ agent.metadata.tags|length - 3 }} more
                            </span>
                            {% endif %}
                        </div>
                    </div>
                </div>
                {% endfor %}
            </div>

        <div id="agentFormModal" class="fixed inset-0 bg-black bg-opacity-50 backdrop-blur-sm z-50 hidden">
            <div class="absolute inset-0 flex items-center justify-center p-4">
                <!-- Main Modal Container -->
                <div class="bg-white rounded-xl max-w-5xl w-full max-h-[90vh] overflow-hidden shadow-xl">
                    <!-- Enhanced Form Container -->
                    <form id="agentForm" class="flex h-full max-h-[90vh]">
                    <input type="hidden" id="agentId" name="agentId">
                        <!-- Left Sidebar - Form Sections Navigation -->
                        <div class="w-64 bg-gray-50 p-4 border-r border-gray-200">
                            <div class="sticky top-0">
                                <h4 class="text-sm font-medium text-gray-500 mb-4">Form Sections</h4>
                                <nav class="space-y-2">
                                    <button type="button" class="w-full text-left px-4 py-2 rounded-lg transition-colors section-nav active" data-section="basic">
                                        <div class="flex items-center">
                                            <svg class="w-5 h-5 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 12h14M12 5l7 7-7 7"/>
                                            </svg>
                                            Basic Information
                                        </div>
                                    </button>
                                    <button type="button" class="w-full text-left px-4 py-2 rounded-lg transition-colors section-nav" data-section="metadata">
                                        <div class="flex items-center">
                                            <svg class="w-5 h-5 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                                            </svg>
                                            Metadata & Tags
                                        </div>
                                    </button>
                                    <button type="button" class="w-full text-left px-4 py-2 rounded-lg transition-colors section-nav" data-section="functions">
                                        <div class="flex items-center">
                                            <svg class="w-5 h-5 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"/>
                                            </svg>
                                            Functions
                                        </div>
                                    </button>
                                    <button type="button" class="w-full text-left px-4 py-2 rounded-lg transition-colors section-nav" data-section="system">
                                        <div class="flex items-center">
                                            <svg class="w-5 h-5 mr-2 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"/>
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
                                            </svg>
                                            System Message
                                        </div>
                                    </button>
                                </nav>

                                <!-- Help Section -->
                                <div class="mt-8 p-4 bg-blue-50 rounded-lg">
                                    <h5 class="text-sm font-medium text-blue-800 mb-2">Need Help?</h5>
                                    <div class="text-sm text-blue-600">
                                        <button type="button" class="help-button" data-help-type="docs" class="block hover:text-blue-800 mb-2">
                                            📚 Documentation
                                        </button>
                                        <button type="button" class="help-button" data-help-type="examples" class="block hover:text-blue-800 mb-2">
                                            💡 Examples
                                        </button>
                                        <button type="button" class="help-button" data-help-type="tips" class="block hover:text-blue-800">
                                            ✨ Best Practices
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Main Form Content -->
                        <div class="flex-1 flex flex-col max-h-[90vh]">
                            <!-- Header -->
                            <div class="sticky top-0 bg-white px-6 py-4 border-b border-gray-200 flex justify-between items-center z-10">
                                <h3 class="text-xl font-semibold text-gray-800" id="modalTitle">Add New Agent</h3>
                                <div class="flex items-center space-x-4">
                                    <span class="text-sm text-gray-500" id="formProgress">Step 1 of 4</span>
                                    <button type="button" onclick="closeAgentForm()" class="text-gray-500 hover:text-gray-700">
                                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                                        </svg>
                                    </button>
                                </div>
                            </div>

                            <!-- Scrollable Form Sections -->
                            <div class="flex-1 overflow-y-auto p-6">
                                <div class="space-y-8">
                                    <!-- Basic Information Section -->
                                    <div id="section-basic" class="form-section">
                                        <div class="grid grid-cols-2 gap-6">
                                            <div class="col-span-2 md:col-span-1">
                                                <label class="block text-sm font-medium text-gray-700 mb-2">Agent Name</label>
                                                <input type="hidden" id="agentId" name="agentId">
                                                <input type="text" id="agentName" name="name" required
                                                       class="w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500"
                                                       placeholder="e.g., research_assistant">
                                                <p class="mt-1 text-sm text-gray-500">Use lowercase with underscores</p>
                                            </div>
                                            <div class="col-span-2 md:col-span-1">
                                                <label class="block text-sm font-medium text-gray-700 mb-2">Version</label>
                                                <input type="text" id="agentVersion" name="version" required
                                                       pattern="[0-9]+.[0-9]+"
                                                       class="w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500"
                                                       placeholder="e.g., 1.0">
                                                <p class="mt-1 text-sm text-gray-500">Format: major.minor (e.g., 1.0)</p>
                                            </div>
                                        </div>
                                    </div>

                                    <!-- Metadata Section -->
                                    <div id="section-metadata" class="form-section hidden">
                                        <div class="space-y-6">
                                            <div>
                                                <label class="block text-sm font-medium text-gray-700 mb-2">Description</label>
                                                <textarea id="agentDescription" name="metadata.description" required rows="3"
                                                          class="w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500"
                                                          placeholder="Describe the agent's purpose and capabilities..."></textarea>
                                            </div>
                                            
                                            <div>
                                                <label class="block text-sm font-medium text-gray-700 mb-2">Tasks</label>
                                                <textarea id="agentTasks" name="metadata.tasks" rows="5"
                                                          class="w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500"
                                                          placeholder="Enter tasks, one per line"></textarea>
                                            </div>
                                            <div>
                                                <label class="block text-sm font-medium text-gray-700 mb-2">Tags</label>
                                                <div class="relative">
                                                    <input type="text" id="agentTags" name="metadata.tags"
                                                           class="w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500"
                                                           placeholder="Type and press Enter to add tags">
                                                    <div id="tagContainer" class="mt-2 flex flex-wrap gap-2"></div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    <!-- Functions Section -->
                                    <div id="section-functions" class="form-section hidden">
                                        <div class="space-y-4">
                                            <div class="flex justify-between items-center">
                                                <h4 class="text-lg font-medium text-gray-900">Function Map</h4>
                                                <button type="button" onclick="addFunctionMapEntry()" 
                                                        class="px-4 py-2 bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 flex items-center gap-2">
                                                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6"/>
                                                    </svg>
                                                    Add Function
                                                </button>
                                            </div>
                                            <div id="functionMapContainer" class="space-y-4">
                                                <!-- Function entries will be added here -->
                                            </div>
                                        </div>
                                    </div>

                                    <!-- System Message Section -->
                                    <div id="section-system" class="form-section hidden">
                                        <div>
                                            <label class="block text-sm font-medium text-gray-700 mb-2">System Message</label>
                                            <textarea id="systemMessage" name="system_message" required rows="8"
                                                      class="w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500"
                                                      placeholder="Define the agent's behavior and capabilities..."></textarea>
                                            <p class="mt-2 text-sm text-gray-500">Use clear, specific instructions to define the agent's role and behavior</p>
                                        </div>
                                         <div>
                                                <label class="block text-sm font-medium text-gray-700 mb-2">Capabilities</label>
                                                <textarea id="agentCapabilities" name="metadata.capabilities" rows="3"
                                                          class="w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500"
                                                          placeholder="Enter capabilities, one per line"></textarea>
                                            </div>
                                        <div>
                                                <label class="block text-sm font-medium text-gray-700 mb-2">Restricted Access</label>
                                                <div class="flex items-center">
                                                    <input type="checkbox" id="agentRestricted" name="metadata.restricted"
                                                           class="h-5 w-5 text-blue-600 border-gray-300 rounded focus:ring-blue-500">
                                                    <span class="ml-3 text-sm text-gray-600">Enable restricted access for this agent</span>
                                                </div>
                                            </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Footer -->
                            <div class="sticky bottom-0 bg-white px-6 py-4 border-t border-gray-200 flex justify-between items-center">
                                <button type="button" class="text-gray-600 hover:text-gray-900 px-4 py-2 rounded-lg" onclick="closeAgentForm()">
                                    Cancel
                                </button>
                                <div class="flex items-center space-x-4">
                                    <button type="button" id="prevSection" class="text-blue-600 hover:text-blue-800 px-4 py-2 rounded-lg" onclick="navigateSection(-1)">
                                        Previous
                                    </button>
                                    <button type="button" id="nextSection" class="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700" onclick="navigateSection(1)">
                                        Next
                                    </button>
                                    <button type="submit" id="submitForm" class="bg-green-600 text-white px-6 py-2 rounded-lg hover:bg-green-700 hidden">
                                        Save Agent
                                    </button>
                                </div>
                            </div>
                        </div>
                    </form>
                </div>
            </div>
        </div>

        <div id="helpModal" class="fixed inset-0 bg-black bg-opacity-50 backdrop-blur-sm z-50 hidden">
            <div class="absolute inset-0 flex items-center justify-center p-4">
                <div class="bg-white rounded-xl max-w-2xl w-full max-h-[80vh] overflow-hidden shadow-xl">
                    <div class="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
                        <h3 class="text-xl font-semibold text-gray-800" id="helpTitle">Help & Documentation</h3>
                        <button type="button" onclick="closeHelp()" class="text-gray-500 hover:text-gray-700">
                            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                            </svg>
                        </button>
                    </div>
                    <div class="p-6 overflow-y-auto max-h-[60vh]" id="helpContent">
                        <!-- Help content will be dynamically inserted here -->
                    </div>
                </div>
            </div>
        </div>

    </main>
    {% raw %}
            
    <script>
// Global variables for form navigation
let currentSection = 0;
const sections = ['basic', 'metadata', 'functions', 'system'];

// Event Listener for DOMContentLoaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize all functionalities
    initializeEventListeners();
    initializeFormNavigation();
    initializeTagSystem();
    initializeHelpSystem();
    initializeFormValidation();
    initializeTooltips();

    // Attach event listeners to help buttons
    document.querySelectorAll('.help-button').forEach(button => {
        button.addEventListener('click', function() {
            const helpType = this.dataset.helpType;
            showHelp(helpType);
        });
    });

    // Close help modal
    const closeHelpButton = document.getElementById('closeHelpButton');
    if (closeHelpButton) {
        closeHelpButton.addEventListener('click', closeHelp);
    }

    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' || e.keyCode === 27) {
            const helpModal = document.getElementById('helpModal');
            if (helpModal && !helpModal.classList.contains('hidden')) {
                closeHelp();
            }
        }
    });

    // Handle clicks outside the modal
    document.addEventListener('click', function(e) {
        const helpModal = document.getElementById('helpModal');
        const modalContent = document.querySelector('.help-modal-content');
        
        if (helpModal && !helpModal.classList.contains('hidden')) {
            // Check if click is outside the modal content
            if (e.target === helpModal) {
                closeHelp();
            }
        }
    });

});

// Initialize Event Listeners
function initializeEventListeners() {
    // Click handlers for edit buttons
    document.querySelectorAll('.edit-agent-btn').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            const agentName = this.dataset.agentName;
            editAgent(agentName);
        });
    });

    // "Add New Agent" button
    const addButton = document.getElementById('addAgentButton');
    if (addButton) {
        addButton.addEventListener('click', showAddAgentForm);
    }

    // Sorting and filtering
    document.getElementById('sortOrder').addEventListener('change', sortAgents);
    document.getElementById('filterType').addEventListener('change', filterAgents);

    // Search functionality with debounce
    const searchInput = document.getElementById('agentSearch');
    if (searchInput) {
        searchInput.addEventListener('input', _.debounce(filterAgents, 300));
    }

    // Close agent form modal
    const closeFormButton = document.getElementById('closeAgentFormButton');
    if (closeFormButton) {
        closeFormButton.addEventListener('click', closeAgentForm);
    }

    // Form submission
    const form = document.getElementById('agentForm');
    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            if (validateAllSections()) {
                submitFormData();
            }
        });
    }

    // Navigation buttons
    document.getElementById('prevSection').addEventListener('click', () => navigateSection(-1));
    document.getElementById('nextSection').addEventListener('click', () => navigateSection(1));

    // Help system buttons
    document.querySelectorAll('.help-button').forEach(button => {
        button.addEventListener('click', function() {
            const helpType = this.dataset.helpType;
            showHelp(helpType);
        });
    });

    // Close help modal
    const closeHelpButton = document.getElementById('closeHelpButton');
    if (closeHelpButton) {
        closeHelpButton.addEventListener('click', closeHelp);
    }
}

const helpContents = {
    docs: {
        title: 'Agent Building Documentation',
        content: `
            <div class="space-y-8">
                <!-- Quick Navigation -->
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <a href="#basics" class="p-4 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors">
                        <h4 class="font-semibold text-blue-800">Basic Setup</h4>
                        <p class="text-sm text-blue-600">Getting started with agent creation</p>
                    </a>
                    <a href="#functions" class="p-4 bg-green-50 rounded-lg hover:bg-green-100 transition-colors">
                        <h4 class="font-semibold text-green-800">Function Setup</h4>
                        <p class="text-sm text-green-600">Configuring agent capabilities</p>
                    </a>
                    <a href="#advanced" class="p-4 bg-purple-50 rounded-lg hover:bg-purple-100 transition-colors">
                        <h4 class="font-semibold text-purple-800">Advanced Topics</h4>
                        <p class="text-sm text-purple-600">Advanced configurations & tips</p>
                    </a>
                </div>

                <!-- Basic Setup -->
                <section id="basics" class="space-y-4">
                    <h2 class="text-2xl font-semibold text-gray-800">Basic Setup</h2>
                    <div class="bg-white rounded-lg border border-gray-200 p-6 space-y-4">
                        <h3 class="text-lg font-medium text-gray-800">Step 1: Define Agent Purpose</h3>
                        <ul class="space-y-2 text-gray-600">
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span><strong>Identify User Needs:</strong> Determine what problem your agent will solve</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span><strong>Set Clear Objectives:</strong> Define specific goals and outcomes</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span><strong>Understand Scope:</strong> Determine required functionalities</span>
                            </li>
                        </ul>
                    </div>

                    <div class="bg-white rounded-lg border border-gray-200 p-6 space-y-4">
                        <h3 class="text-lg font-medium text-gray-800">Step 2: Configure Basic Information</h3>
                        <ul class="space-y-2 text-gray-600">
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <div>
                                    <strong>Agent Name:</strong>
                                    <p class="text-sm text-gray-500">Use descriptive, snake_case names (e.g., data_analyzer)</p>
                                </div>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <div>
                                    <strong>Version:</strong>
                                    <p class="text-sm text-gray-500">Follow semantic versioning (e.g., 1.0)</p>
                                </div>
                            </li>
                        </ul>
                    </div>
                </section>

                <!-- Function Setup -->
                <section id="functions" class="space-y-4">
                    <h2 class="text-2xl font-semibold text-gray-800">Function Setup</h2>
                    <div class="bg-white rounded-lg border border-gray-200 p-6">
                        <div class="space-y-4">
                            <h3 class="text-lg font-medium text-gray-800">Defining Functions</h3>
                            <div class="bg-gray-50 p-4 rounded-lg">
                                <pre class="text-sm text-gray-600">
function_name: analyze_data
parameters: 
    - dataset: str
    - algorithm: str = 'linear_regression'
return: Dict[str, Any]
description: Performs data analysis using specified algorithm
implementation: self.data_analyzer.run_analysis</pre>
                            </div>
                            <ul class="space-y-2 text-gray-600">
                                <li class="flex items-start gap-2">
                                    <svg class="w-5 h-5 text-green-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                    </svg>
                                    <span><strong>Function Name:</strong> Use descriptive names that reflect the action</span>
                                </li>
                                <li class="flex items-start gap-2">
                                    <svg class="w-5 h-5 text-green-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                    </svg>
                                    <span><strong>Parameters:</strong> Define input parameters with types and defaults</span>
                                </li>
                            </ul>
                        </div>
                    </div>
                </section>
            </div>
        `
    },
    examples: {
        title: 'Agent Configuration Examples',
        content: `
            <div class="space-y-6">
                <!-- Example Cards -->
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <!-- Customer Support Agent -->
                    <div class="bg-white rounded-lg border border-gray-200 p-6">
                        <div class="flex items-center gap-2 mb-4">
                            <div class="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-4 4v-4z"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-medium text-gray-800">Customer Support Agent</h3>
                        </div>
                        <div class="bg-gray-50 rounded-lg p-4">
                            <pre class="text-sm text-gray-600">
name: customer_support
version: 1.0
metadata:
    description: Assists customers with inquiries
    tags: [support, customer_service]
    tasks:
        - Answer FAQs
        - Process returns
        - Handle complaints
system_message: |
    You are a helpful customer service agent.
    Focus on resolving customer issues quickly
    and professionally.</pre>
                        </div>
                    </div>

                    <!-- Data Analysis Agent -->
                    <div class="bg-white rounded-lg border border-gray-200 p-6">
                        <div class="flex items-center gap-2 mb-4">
                            <div class="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-medium text-gray-800">Data Analysis Agent</h3>
                        </div>
                        <div class="bg-gray-50 rounded-lg p-4">
                            <pre class="text-sm text-gray-600">
name: data_analyzer
version: 1.0
metadata:
    description: Analyzes data and generates insights
    tags: [analysis, data_science]
    tasks:
        - Process datasets
        - Generate visualizations
        - Provide insights
system_message: |
    You are a data analysis assistant.
    Help users understand their data through
    statistical analysis and visualization.</pre>
                        </div>
                    </div>
                </div>
            </div>
        `
    },
    tips: {
        title: 'Best Practices & Tips',
        content: `
            <div class="space-y-6">
                <!-- Best Practices Categories -->
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <!-- Naming & Organization -->
                    <div class="bg-white rounded-lg border border-gray-200 p-6">
                        <div class="flex items-center gap-2 mb-4">
                            <div class="w-8 h-8 rounded-full bg-yellow-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-medium text-gray-800">Naming & Organization</h3>
                        </div>
                        <ul class="space-y-3 text-gray-600">
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-yellow-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Use clear, descriptive names for agents and functions</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-yellow-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Group related functions together</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-yellow-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Maintain consistent naming conventions across projects</span>
                            </li>
                        </ul>
                    </div>

                    <!-- Performance & Security -->
                    <div class="bg-white rounded-lg border border-gray-200 p-6">
                        <div class="flex items-center gap-2 mb-4">
                            <div class="w-8 h-8 rounded-full bg-red-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-medium text-<!-- Continuing from Performance & Security section -->
                            <h3 class="text-lg font-medium text-gray-800">Performance & Security</h3>
                        </div>
                        <ul class="space-y-3 text-gray-600">
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-red-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Implement proper error handling and validation</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-red-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Use secure authentication methods</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-red-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Optimize function calls for better performance</span>
                            </li>
                        </ul>
                    </div>

                    <!-- Testing & Deployment -->
                    <div class="bg-white rounded-lg border border-gray-200 p-6">
                        <div class="flex items-center gap-2 mb-4">
                            <div class="w-8 h-8 rounded-full bg-purple-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-medium text-gray-800">Testing & Deployment</h3>
                        </div>
                        <ul class="space-y-3 text-gray-600">
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-purple-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Test all functions thoroughly before deployment</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-purple-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Implement versioning for smooth updates</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-purple-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Monitor agent performance in production</span>
                            </li>
                        </ul>
                    </div>

                    <!-- Documentation -->
                    <div class="bg-white rounded-lg border border-gray-200 p-6">
                        <div class="flex items-center gap-2 mb-4">
                            <div class="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-medium text-gray-800">Documentation</h3>
                        </div>
                        <ul class="space-y-3 text-gray-600">
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Maintain clear and comprehensive documentation</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Include usage examples for all functions</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <svg class="w-5 h-5 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4"/>
                                </svg>
                                <span>Keep documentation up-to-date with changes</span>
                            </li>
                        </ul>
                    </div>
                </div>

                <!-- Quick Tips Alert -->
                <div class="bg-yellow-50 border-l-4 border-yellow-400 p-4">
                    <div class="flex">
                        <div class="flex-shrink-0">
                            <svg class="h-5 w-5 text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
                                <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
                            </svg>
                        </div>
                        <div class="ml-3">
                            <h3 class="text-sm font-medium text-yellow-800">Pro Tips</h3>
                            <div class="mt-2 text-sm text-yellow-700">
                                <ul class="list-disc list-inside space-y-1">
                                    <li>Keep agent names descriptive and consistent</li>
                                    <li>Follow semantic versioning (MAJOR.MINOR)</li>
                                    <li>Test thoroughly before deployment</li>
                                    <li>Monitor agent performance regularly</li>
                                    <li>Update documentation with each change</li>
                                </ul>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `
    }
};


// Form Navigation System
function initializeFormNavigation() {
    const sectionButtons = document.querySelectorAll('.section-nav');

    // Add click handlers to section buttons
    sectionButtons.forEach(button => {
        button.addEventListener('click', () => {
            const sectionName = button.dataset.section;
            showSection(sections.indexOf(sectionName));
        });
    });

    // Initial setup
    updateNavigationState();
    showSection(0); // Show the first section by default
}

function showSection(index) {
    if (index < 0 || index >= sections.length) return;

    // Hide all sections
    document.querySelectorAll('.form-section').forEach(section => {
        section.classList.add('hidden');
    });

    // Show selected section
    document.getElementById(`section-${sections[index]}`).classList.remove('hidden');

    // Update navigation
    document.querySelectorAll('.section-nav').forEach(btn => {
        btn.classList.remove('bg-blue-50', 'text-blue-700');
    });
    document.querySelector(`[data-section="${sections[index]}"]`).classList.add('bg-blue-50', 'text-blue-700');

    // Update progress indicator
    document.getElementById('formProgress').textContent = `Step ${index + 1} of ${sections.length}`;

    currentSection = index;
    updateNavigationState();
}

function updateNavigationState() {
    const prevButton = document.getElementById('prevSection');
    const nextButton = document.getElementById('nextSection');
    const submitButton = document.getElementById('submitForm');

    // Show/hide previous button
    prevButton.style.visibility = currentSection > 0 ? 'visible' : 'hidden';

    // Show next or submit button
    if (currentSection === sections.length - 1) {
        nextButton.classList.add('hidden');
        submitButton.classList.remove('hidden');
    } else {
        nextButton.classList.remove('hidden');
        submitButton.classList.add('hidden');
    }
}

function navigateSection(delta) {
    // Validate current section before moving forward
    if (delta > 0 && !validateSection(sections[currentSection])) {
        showNotification('Please fill in all required fields in this section', 'error');
        return;
    }

    showSection(currentSection + delta);
}

// Tag System
function initializeTagSystem() {
    const tagInput = document.getElementById('agentTags');
    const tagContainer = document.getElementById('tagContainer');

    tagInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ',') {
            e.preventDefault();
            const tagText = tagInput.value.trim();
            if (tagText) {
                addTag(tagText);
                tagInput.value = '';
            }
        }
    });
}

function addTag(text) {
    const tagContainer = document.getElementById('tagContainer');
    const tag = document.createElement('div');
    tag.className = 'inline-flex items-center bg-blue-100 text-blue-700 px-3 py-1 rounded-full text-sm mr-2 mb-2';
    tag.innerHTML = `
        ${text}
        <button type="button" class="ml-2 focus:outline-none" onclick="this.parentElement.remove()">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
        </button>
    `;
    tagContainer.appendChild(tag);
}

// Help System
function initializeHelpSystem() {
    // Help content templates
    const helpContents = {
        docs: {
            title: 'Documentation',
            content: `<div class="space-y-6">
                <!-- Documentation content -->
            </div>`
        },
        examples: {
            title: 'Examples',
            content: `<div class="space-y-6">
                <!-- Examples content -->
            </div>`
        },
        tips: {
            title: 'Best Practices',
            content: `<div class="space-y-6">
                <!-- Tips content -->
            </div>`
        }
    };


    
}

// Define showHelp in the global scope
function showHelp(type) {
    const helpModal = document.getElementById('helpModal');
    const helpTitle = document.getElementById('helpTitle');
    const helpContentElement = document.getElementById('helpContent');

    if (!helpContents[type]) {
        console.error(`Help content for type "${type}" not found.`);
        return;
    }

    // Update content
    helpTitle.textContent = helpContents[type].title;
    helpContentElement.innerHTML = helpContents[type].content;

    // Show modal with fade-in animation
    helpModal.classList.remove('hidden');
    helpModal.classList.add('animate-fade-in');

    // Remove animation class after it completes
    setTimeout(() => {
        helpModal.classList.remove('animate-fade-in');
    }, 200);
}
const styles = `
@keyframes fadeIn {
    from {
        opacity: 0;
        transform: scale(0.95);
    }
    to {
        opacity: 1;
        transform: scale(1);
    }
}

@keyframes fadeOut {
    from {
        opacity: 1;
        transform: scale(1);
    }
    to {
        opacity: 0;
        transform: scale(0.95);
    }
}

.animate-fade-in {
    animation: fadeIn 0.2s ease-out forwards;
}

.animate-fade-out {
    animation: fadeOut 0.2s ease-out forwards;
}
`;

function closeHelp() {
    const helpModal = document.getElementById('helpModal');
    if (!helpModal) return;

    // Add fade-out animation
    helpModal.classList.add('animate-fade-out');
    
    // Wait for animation to complete before hiding
    setTimeout(() => {
        helpModal.classList.add('hidden');
        helpModal.classList.remove('animate-fade-out');
    }, 200);
}

// Form Validation
function initializeFormValidation() {
    // Form submission is already handled in initializeEventListeners
}

function validateSection(sectionName) {
    const section = document.getElementById(`section-${sectionName}`);
    const requiredFields = section.querySelectorAll('[required]');
    let isValid = true;

    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            field.classList.add('border-red-500');
            isValid = false;
        } else {
            field.classList.remove('border-red-500');
        }
    });

    return isValid;
}

function validateAllSections() {
    return sections.every(validateSection);
}

// Function Map Entry Management
function addFunctionMapEntry(name = '', func = {}) {
    const container = document.getElementById('functionMapContainer');
    const entryId = Date.now();

    const entryHtml = `
        <div class="function-entry bg-gray-50 p-4 rounded-lg mb-4" data-entry-id="${entryId}">
            <div class="flex justify-between items-start mb-4">
                <div class="flex-1 mr-4">
                    <label class="block text-sm font-medium text-gray-700 mb-1">Function Name</label>
                    <input type="text" value="${name}" class="function-name w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500">
                </div>
                <button type="button" onclick="removeFunctionEntry(${entryId})" class="text-red-600 hover:text-red-800 p-1">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                    </svg>
                </button>
            </div>
            <div class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Description</label>
                    <textarea class="function-description w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500">${func.description || ''}</textarea>
                </div>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">Parameters</label>
                        <input type="text" value="${func.parameters || ''}" class="function-params w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500">
                    </div>
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">Return Type</label>
                        <input type="text" value="${func.return || ''}" class="function-return w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500">
                    </div>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Implementation</label>
                    <input type="text" value="${func.implementation || ''}" class="function-implementation w-full rounded-lg border-gray-300 focus:border-blue-500 focus:ring-blue-500">
                </div>
            </div>
        </div>
    `;

    container.insertAdjacentHTML('beforeend', entryHtml);
}

function removeFunctionEntry(entryId) {
    const entry = document.querySelector(`[data-entry-id="${entryId}"]`);
    if (entry) {
        entry.classList.add('removing');
        setTimeout(() => entry.remove(), 300);
    }
}

// Agent Form Handling Functions
function showAddAgentForm() {
    document.getElementById('modalTitle').textContent = 'Add New Agent';
    document.getElementById('agentId').value = '';
    document.getElementById('agentForm').reset();
    document.getElementById('functionMapContainer').innerHTML = '';
    document.getElementById('agentFormModal').classList.remove('hidden');

    // Reset form navigation
    currentSection = 0;
    showSection(0);
}

function closeAgentForm() {
    document.getElementById('agentFormModal').classList.add('hidden');
}

function editAgent(agentName) {
    // Find the agent card
    const agentCard = document.querySelector(`[data-agent-name="${agentName}"]`);
    if (!agentCard) {
        showNotification('Agent not found', 'error');
        return;
    }

    try {
        // Parse the agent data from the data attribute
        const agent = JSON.parse(agentCard.dataset.agentData);

        // Populate form
        populateEditForm(agent);
    } catch (error) {
        console.error('Error parsing agent data:', error);
        showNotification('Error loading agent data', 'error');
    }
}

function populateEditForm(agent) {
    // Set form title
    document.getElementById('modalTitle').textContent = 'Edit Agent';

    // Populate basic fields
    document.getElementById('agentId').value = agent.name;
    document.getElementById('agentName').value = agent.name;
    document.getElementById('agentVersion').value = agent.version;
    document.getElementById('systemMessage').value = agent.system_message || '';

    // Populate metadata fields
    if (agent.metadata) {
        element = document.getElementById('agentDescription');
        if (!element) console.error('Element with ID "agentDescription" not found');
        else element.value = agent.metadata.description || '';

        // Reset tag container
        const tagContainer = document.getElementById('tagContainer');
        if (!tagContainer) console.error('Element with ID "tagContainer" not found');
        else {
            tagContainer.innerHTML = '';
            (agent.metadata.tags || []).forEach(tag => addTag(tag));
        }

        element = document.getElementById('agentTasks');
        if (!element) console.error('Element with ID "agentTasks" not found');
        else element.value = (agent.metadata.tasks || []).join(`\n`);

        element = document.getElementById('agentCapabilities');
        if (!element) console.error('Element with ID "agentCapabilities" not found');
        else element.value = (agent.metadata.capabilities || []).join(', ');

        element = document.getElementById('agentRestricted');
        if (!element) console.error('Element with ID "agentRestricted" not found');
        else element.checked = agent.metadata.restricted || false;
    }

    // Clear and populate function map
    const container = document.getElementById('functionMapContainer');
    if (!container) console.error('Element with ID "functionMapContainer" not found');
    else {
        container.innerHTML = '';
        if (agent.function_map) {
            Object.entries(agent.function_map).forEach(([name, func]) => {
                addFunctionMapEntry(name, func);
            });
        }
    }

    // Show the modal
    element = document.getElementById('agentFormModal');
    if (!element) console.error('Element with ID "agentFormModal" not found');
    else element.classList.remove('hidden');

    // Reset form navigation
    currentSection = 0;
    showSection(0);
}

// Form Submission
function submitFormData() {
    // Collect form data
    const formData = {
        name: document.getElementById('agentName').value,
        version: document.getElementById('agentVersion').value,
        metadata: {
            description: document.getElementById('agentDescription').value,
            tags: Array.from(document.getElementById('tagContainer').children).map(tagElem => tagElem.firstChild.textContent.trim()),
            tasks: document.getElementById('agentTasks').value.split(`\n`).filter(task => task.trim()),
            capabilities: document.getElementById('agentCapabilities').value.split(',').map(cap => cap.trim()),
            restricted: document.getElementById('agentRestricted').checked
        },
        system_message: document.getElementById('systemMessage').value,
        function_map: {}
    };

    // Collect function map data
    const functionEntries = document.querySelectorAll('.function-entry');
    functionEntries.forEach(entry => {
        const functionName = entry.querySelector('.function-name').value;
        if (functionName) {
            formData.function_map[functionName] = {
                description: entry.querySelector('.function-description').value,
                parameters: entry.querySelector('.function-params').value,
                return: entry.querySelector('.function-return').value,
                implementation: entry.querySelector('.function-implementation').value
            };
        }
    });

    // Determine if this is an update or create operation
    const agentId = document.getElementById('agentId').value;
    const method = agentId ? 'PUT' : 'POST';
    const url = agentId ? `/api/agents/${agentId}` : '/api/agents';

    // Send request to server
    fetch(url, {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showNotification(`Agent ${agentId ? 'updated' : 'created'} successfully`, 'success');
            closeAgentForm();
            // Reload the agent grid
            location.reload();
        } else {
            showNotification(data.message || `Error ${agentId ? 'updating' : 'creating'} agent`, 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification(`Error ${agentId ? 'updating' : 'creating'} agent`, 'error');
    });
}

// Confirm Delete Agent
function confirmDeleteAgent(agentName) {
    if (confirm(`Are you sure you want to delete agent "${agentName}"? This action cannot be undone.`)) {
        fetch(`/api/agents/${agentName}`, {
            method: 'DELETE',
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                // Remove the agent card from the UI
                const agentCard = document.querySelector(`[data-agent-name="${agentName}"]`);
                agentCard.classList.add('animate-fade-out');
                setTimeout(() => agentCard.remove(), 300);
                showNotification('Agent deleted successfully', 'success');
            } else {
                showNotification(data.message || 'Error deleting agent', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showNotification('Error deleting agent', 'error');
        });
    }
}

// Notifications
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg animate-fade-in notification ${
        type === 'success' ? 'bg-green-500 text-white' :
        type === 'error' ? 'bg-red-500 text-white' :
        'bg-blue-500 text-white'
    }`;
    notification.textContent = message;
    document.body.appendChild(notification);

    setTimeout(() => {
        notification.classList.add('animate-fade-out');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Agent Filtering
function filterAgents() {
    const searchTerm = document.getElementById('agentSearch').value.toLowerCase();
    const filterType = document.getElementById('filterType').value.toLowerCase();
    const cards = document.querySelectorAll('.agent-card');

    cards.forEach(card => {
        const cardData = JSON.parse(card.dataset.agentData);
        const matchesSearch = cardData.name.toLowerCase().includes(searchTerm) ||
                            cardData.metadata.description.toLowerCase().includes(searchTerm) ||
                            (cardData.metadata.tags || []).some(tag => tag.toLowerCase().includes(searchTerm));

        const matchesType = !filterType ||
                           (cardData.metadata.type &&
                            cardData.metadata.type.toLowerCase() === filterType);

        if (matchesSearch && matchesType) {
            card.classList.remove('hidden');
        } else {
            card.classList.add('hidden');
        }
    });
}

// Agent Sorting
function sortAgents() {
    const sortOrder = document.getElementById('sortOrder').value;
    const agentGrid = document.getElementById('agentGrid');
    const cards = Array.from(agentGrid.getElementsByClassName('agent-card'));

    cards.sort((a, b) => {
        const dataA = JSON.parse(a.dataset.agentData);
        const dataB = JSON.parse(b.dataset.agentData);

        switch (sortOrder) {
            case 'name-asc':
                return dataA.name.localeCompare(dataB.name);
            case 'name-desc':
                return dataB.name.localeCompare(dataA.name);
            case 'version-asc':
                return parseFloat(dataA.version) - parseFloat(dataB.version);
            case 'version-desc':
                return parseFloat(dataB.version) - parseFloat(dataA.version);
            default:
                return 0;
        }
    });

    // Remove existing cards and re-append them in sorted order
    agentGrid.innerHTML = '';
    cards.forEach(card => agentGrid.appendChild(card));
}

// Initialize Tooltips
function initializeTooltips() {
    // Initialize tooltips
    const tooltips = document.querySelectorAll('[data-tooltip]');
    tooltips.forEach(element => {
        element.addEventListener('mouseenter', e => {
            const tooltip = document.createElement('div');
            tooltip.className = 'absolute z-50 p-2 bg-gray-900 text-white text-sm rounded-lg';
            tooltip.textContent = e.target.dataset.tooltip;
            document.body.appendChild(tooltip);

            const rect = e.target.getBoundingClientRect();
            tooltip.style.left = `${rect.left}px`;
            tooltip.style.top = `${rect.bottom + 5}px`;

            e.target.addEventListener('mouseleave', () => tooltip.remove());
        });
    });
}

// Export any necessary functions to the global scope
window.addFunctionMapEntry = addFunctionMapEntry;
window.removeFunctionEntry = removeFunctionEntry;
window.showHelp = showHelp;
window.closeHelp = closeHelp;
window.confirmDeleteAgent = confirmDeleteAgent;

</script>


{% endraw %}

</body>
</html>
'''
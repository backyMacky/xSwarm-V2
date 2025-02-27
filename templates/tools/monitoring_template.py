MONITORING_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>AI Business Analyzer - Monitoring Dashboard</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css" rel="stylesheet">
    <style>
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

.sticky-header.scrolled {
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.header-container {
    max-width: 1280px;
    margin: 0 auto;
    padding: 0 1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.nav-link {
    @apply relative text-gray-600 hover:text-gray-900 transition-colors duration-200;
}

.nav-link.active {
    @apply text-blue-600 font-medium;
}

#helpDropdown button:hover svg {
    @apply rotate-180;
}
    </style>
</head>
<body class="bg-gray-100">

    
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
    <main class="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <!-- System Overview -->
        <div class="mb-8">
            <h2 class="text-lg font-semibold text-gray-900 mb-4">System Overview</h2>
            <div class="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
                <div class="bg-white overflow-hidden shadow rounded-lg">
                    <div class="p-5">
                        <div class="flex items-center">
                            <div class="ml-5 w-0 flex-1">
                                <dl>
                                    <dt class="text-sm font-medium text-gray-500 truncate">Active Agents</dt>
                                    <dd class="text-2xl font-semibold text-gray-900">{{ active_agents }}</dd>
                                </dl>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="bg-white overflow-hidden shadow rounded-lg">
                    <div class="p-5">
                        <div class="flex items-center">
                            <div class="ml-5 w-0 flex-1">
                                <dl>
                                    <dt class="text-sm font-medium text-gray-500 truncate">Recent Analyses</dt>
                                    <dd class="text-2xl font-semibold text-gray-900">{{ recent_analyses }}</dd>
                                </dl>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="bg-white overflow-hidden shadow rounded-lg">
                    <div class="p-5">
                        <div class="flex items-center">
                            <div class="ml-5 w-0 flex-1">
                                <dl>
                                    <dt class="text-sm font-medium text-gray-500 truncate">Success Rate</dt>
                                    <dd class="text-2xl font-semibold text-gray-900">{{ success_rate }}%</dd>
                                </dl>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="bg-white overflow-hidden shadow rounded-lg">
                    <div class="p-5">
                        <div class="flex items-center">
                            <div class="ml-5 w-0 flex-1">
                                <dl>
                                    <dt class="text-sm font-medium text-gray-500 truncate">Cache Hit Rate</dt>
                                    <dd class="text-2xl font-semibold text-gray-900">{{ cache_hit_rate }}%</dd>
                                </dl>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

         <!-- Recent Logs -->
        <div class="mb-8">
            <h2 class="text-lg font-semibold text-gray-900 mb-4">Recent Logs</h2>
            <div class="bg-white shadow overflow-hidden sm:rounded-lg">
                <div class="px-4 py-5 sm:p-6">
                    <div class="overflow-x-auto">
                        <table class="min-w-full divide-y divide-gray-200">
                            <thead class="bg-gray-50">
                                <tr>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Timestamp</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Log File</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Size</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
                                </tr>
                            </thead>
                            <tbody class="bg-white divide-y divide-gray-200">
                                {% for log in log_files %}
                                <tr class="hover:bg-gray-50">
                                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                                        {{ log.timestamp.strftime('%Y-%m-%d %H:%M:%S') }}
                                    </td>
                                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                                        {{ log.name }}
                                    </td>
                                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                                        {{ '{:.2f}'.format(log.size / 1024) }} KB
                                    </td>
                                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                                        <a href="/logs/{{ log.name }}" 
                                           target="_blank"
                                           class="text-blue-600 hover:text-blue-900 mr-4">
                                            View Log
                                        </a>
                                        <a href="/logs/{{ log.name[:-4] }}.html" 
                                           target="_blank"
                                           class="text-green-600 hover:text-green-900">
                                            View Results
                                        </a>
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>

        <!-- Agent Status -->
        <div class="mb-8">
            <h2 class="text-lg font-semibold text-gray-900 mb-4">Agent Status</h2>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {% for agent in agents %}
                <div class="bg-white overflow-hidden shadow rounded-lg">
                    <div class="px-4 py-5 sm:p-6">
                        <h3 class="text-lg leading-6 font-medium text-gray-900">{{ agent.name }}</h3>
                        <div class="mt-2">
                            <p class="text-sm text-gray-500">Version: {{ agent.version }}</p>
                            <p class="text-sm text-gray-500">Status: 
                                <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800">
                                    Active
                                </span>
                            </p>
                        </div>
                    </div>
                </div>
                {% endfor %}
            </div>
        </div>
    </main>
    
    <script>
document.addEventListener('DOMContentLoaded', function() {
    const header = document.querySelector('.sticky-header');
    const helpBtn = document.querySelector('#helpDropdown button');
    const helpMenu = document.querySelector('#helpDropdown div');
    
    window.addEventListener('scroll', () => {
        if (window.scrollY > 0) {
            header.classList.add('scrolled');
        } else {
            header.classList.remove('scrolled');
        }
    });

    helpBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        helpMenu.classList.toggle('hidden');
        helpBtn.querySelector('svg').classList.toggle('rotate-180');
    });

    document.addEventListener('click', () => {
        helpMenu.classList.add('hidden');
        helpBtn.querySelector('svg').classList.remove('rotate-180');
    });
});
</script>

</body>
</html>
'''
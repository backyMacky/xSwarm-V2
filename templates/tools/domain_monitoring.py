DOMAIN_MONITORING_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Domain Management - AI Business Analyzer</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css" rel="stylesheet">
    <style>
    .sticky-header {
    position: sticky;
    top: 0;
    z-index: 40;
<<<<<<< HEAD
    backdrop-filter: bluAGr(8px);
=======
    backdrop-filter: blur(8px);
>>>>>>> 8b34bc632d27bc3c2d9b4376aa14f4ef276072df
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
        <!-- Domain Statistics -->
        <div class="mb-8 grid grid-cols-1 gap-5 sm:grid-cols-3">
            <div class="bg-white overflow-hidden shadow rounded-lg">
                <div class="p-5">
                    <div class="flex items-center">
                        <div class="ml-5 w-0 flex-1">
                            <dl>
                                <dt class="text-sm font-medium text-gray-500 truncate">Trusted Domains</dt>
                                <dd class="text-2xl font-semibold text-green-600">{{ trusted_count }}</dd>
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
                                <dt class="text-sm font-medium text-gray-500 truncate">Blocked Domains</dt>
                                <dd class="text-2xl font-semibold text-red-600">{{ blocked_count }}</dd>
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
                                <dt class="text-sm font-medium text-gray-500 truncate">Cached Domains</dt>
                                <dd class="text-2xl font-semibold text-blue-600">{{ cached_count }}</dd>
                            </dl>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Domain Lists -->
        <div class="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <!-- Trusted Domains -->
            <div class="bg-white shadow overflow-hidden sm:rounded-lg">
                <div class="px-4 py-5 sm:px-6 bg-green-50">
                    <h3 class="text-lg leading-6 font-medium text-gray-900">Trusted Domains</h3>
                    <p class="mt-1 max-w-2xl text-sm text-gray-500">Domains marked as reliable sources</p>
                </div>
                <div class="max-h-96 overflow-y-auto">
                    <ul class="divide-y divide-gray-200">
                        {% for domain in trusted_domains %}
                        <li class="px-4 py-3 hover:bg-gray-50">
                            <div class="flex items-center justify-between">
                                <span class="text-sm text-gray-900">{{ domain }}</span>
                                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">trusted</span>
                            </div>
                        </li>
                        {% endfor %}
                    </ul>
                </div>
            </div>

            <!-- Blocked Domains -->
            <div class="bg-white shadow overflow-hidden sm:rounded-lg">
                <div class="px-4 py-5 sm:px-6 bg-red-50">
                    <h3 class="text-lg leading-6 font-medium text-gray-900">Blocked Domains</h3>
                    <p class="mt-1 max-w-2xl text-sm text-gray-500">Domains excluded from scraping</p>
                </div>
                <div class="max-h-96 overflow-y-auto">
                    <ul class="divide-y divide-gray-200">
                        {% for domain in blocked_domains %}
                        <li class="px-4 py-3 hover:bg-gray-50">
                            <div class="flex items-center justify-between">
                                <span class="text-sm text-gray-900">{{ domain }}</span>
                                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">blocked</span>
                            </div>
                        </li>
                        {% endfor %}
                    </ul>
                </div>
            </div>

            <!-- Cached Domains -->
            <div class="bg-white shadow overflow-hidden sm:rounded-lg">
                <div class="px-4 py-5 sm:px-6 bg-blue-50">
                    <h3 class="text-lg leading-6 font-medium text-gray-900">Cached Domains</h3>
                    <p class="mt-1 max-w-2xl text-sm text-gray-500">Domains with cached content</p>
                </div>
                <div class="max-h-96 overflow-y-auto">
                    <ul class="divide-y divide-gray-200">
                        {% for domain, stats in cached_domains.items() %}
                        <li class="px-4 py-3 hover:bg-gray-50">
                            <div class="flex items-center justify-between">
                                <div>
                                    <span class="text-sm text-gray-900">{{ domain }}</span>
                                    <p class="text-xs text-gray-500">Last accessed: {{ stats.last_accessed }}</p>
                                    <p class="text-xs text-gray-500">Pages cached: {{ stats.page_count }}</p>
                                </div>
                                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">cached</span>
                            </div>
                        </li>
                        {% endfor %}
                    </ul>
                </div>
            </div>
        </div>
    </main>
</body>
</html>
'''
"""
Redis Health Check and Dashboard

Add these routes to monitor Redis cache performance and health.
"""

# Add these imports if needed
from logging import config
from flask import jsonify, render_template_string, session

import app
from backend.app import login_required

# Add to backend/routes/core.py or your main routes file

@app.route('/api/redis/health')
@login_required
def redis_health():
    """API endpoint to check Redis health status."""
    if not hasattr(config, 'redis') or not config.redis:
        return jsonify({
            'status': 'disabled',
            'message': 'Redis is not enabled'
        })
    
    try:
        is_healthy = config.redis.ping()
        metrics = config.redis.get_metrics()
        
        return jsonify({
            'status': 'healthy' if is_healthy else 'unhealthy',
            'metrics': metrics
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/redis/metrics')
@login_required
def redis_metrics():
    """API endpoint to get Redis cache metrics."""
    if not hasattr(config, 'redis') or not config.redis:
        return jsonify({
            'status': 'disabled',
            'message': 'Redis is not enabled'
        })
    
    try:
        metrics = config.redis.get_metrics()
        
        # Calculate cache efficacy
        hit_rate = metrics.get('hit_rate', 0)
        
        # Get component-specific metrics
        component_metrics = {
            'web_content': 0,
            'financial_data': 0,
            'domain_info': 0,
            'user_settings': 0
        }
        
        for component in component_metrics.keys():
            # Using invalidate_pattern with COUNT to get keys count per pattern
            keys_count = config.redis.invalidate_pattern(f"*{component}*") or 0
            component_metrics[component] = keys_count
        
        # Add derived metrics
        metrics['component_metrics'] = component_metrics
        metrics['cache_efficacy'] = 'Good' if hit_rate >= 40 else 'Fair' if hit_rate >= 20 else 'Poor'
        
        return jsonify({
            'status': 'success',
            'metrics': metrics
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/redis/clear')
@login_required
def redis_clear():
    """API endpoint to clear Redis cache (admin only)."""
    if not hasattr(config, 'redis') or not config.redis:
        return jsonify({
            'status': 'disabled',
            'message': 'Redis is not enabled'
        })
    
    try:
        # Check if user is admin
        if not session.get('is_admin', False):
            return jsonify({
                'status': 'error',
                'message': 'Admin privileges required'
            }), 403
        
        success = config.redis.clear_all()
        
        return jsonify({
            'status': 'success' if success else 'error',
            'message': 'Cache cleared successfully' if success else 'Failed to clear cache'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# Add Redis dashboard route
@app.route('/redis-dashboard')
@login_required
def redis_dashboard():
    """Redis dashboard to monitor cache performance."""
    REDIS_DASHBOARD_TEMPLATE = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Redis Cache Dashboard</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css">
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    </head>
    <body class="bg-gray-100 min-h-screen">
        <div class="container mx-auto px-4 py-8">
            <div class="flex items-center justify-between mb-8">
                <h1 class="text-3xl font-bold text-gray-800">Redis Cache Dashboard</h1>
                <div class="flex space-x-4">
                    <button id="refreshBtn" class="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
                        Refresh
                    </button>
                    <button id="clearBtn" class="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700">
                        Clear Cache
                    </button>
                </div>
            </div>
            
            <!-- Status Card -->
            <div id="statusCard" class="bg-white rounded-lg shadow-md p-6 mb-6">
                <div class="flex items-center justify-between mb-4">
                    <h2 class="text-xl font-semibold text-gray-800">Cache Status</h2>
                    <div id="statusBadge" class="px-3 py-1 rounded text-white text-sm">...</div>
                </div>
                <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div class="bg-gray-50 p-4 rounded">
                        <h3 class="text-sm font-medium text-gray-500 mb-2">Hit Rate</h3>
                        <div class="flex items-end">
                            <span id="hitRate" class="text-2xl font-bold text-gray-800">0%</span>
                            <span class="text-gray-500 ml-1 mb-1">(target: 40%+)</span>
                        </div>
                    </div>
                    <div class="bg-gray-50 p-4 rounded">
                        <h3 class="text-sm font-medium text-gray-500 mb-2">Cache Requests</h3>
                        <div class="flex justify-between">
                            <div>
                                <span id="totalRequests" class="text-2xl font-bold text-gray-800">0</span>
                                <span class="text-gray-500 ml-1">total</span>
                            </div>
                            <div>
                                <span id="hits" class="text-2xl font-bold text-green-600">0</span>
                                <span class="text-gray-500 ml-1">hits</span>
                            </div>
                            <div>
                                <span id="misses" class="text-2xl font-bold text-red-600">0</span>
                                <span class="text-gray-500 ml-1">misses</span>
                            </div>
                        </div>
                    </div>
                    <div class="bg-gray-50 p-4 rounded">
                        <h3 class="text-sm font-medium text-gray-500 mb-2">Error Rate</h3>
                        <div class="flex items-end">
                            <span id="errorRate" class="text-2xl font-bold text-gray-800">0%</span>
                            <div id="lastError" class="text-xs text-red-600 ml-2 truncate max-w-xs"></div>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Charts Section -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                <!-- Hit/Miss Ratio Chart -->
                <div class="bg-white rounded-lg shadow-md p-6">
                    <h2 class="text-xl font-semibold text-gray-800 mb-4">Cache Performance</h2>
                    <div class="w-full h-64">
                        <canvas id="hitMissChart"></canvas>
                    </div>
                </div>
                
                <!-- Cache Distribution Chart -->
                <div class="bg-white rounded-lg shadow-md p-6">
                    <h2 class="text-xl font-semibold text-gray-800 mb-4">Cache Distribution</h2>
                    <div class="w-full h-64">
                        <canvas id="distributionChart"></canvas>
                    </div>
                </div>
            </div>
            
            <!-- Component Performance -->
            <div class="bg-white rounded-lg shadow-md p-6 mb-6">
                <h2 class="text-xl font-semibold text-gray-800 mb-4">Component Performance</h2>
                <div class="overflow-x-auto">
                    <table class="min-w-full bg-white">
                        <thead>
                            <tr>
                                <th class="py-2 px-4 bg-gray-50 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Component</th>
                                <th class="py-2 px-4 bg-gray-50 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Entries</th>
                                <th class="py-2 px-4 bg-gray-50 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">TTL Policy</th>
                                <th class="py-2 px-4 bg-gray-50 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                            </tr>
                        </thead>
                        <tbody id="componentTable">
                            <tr><td colspan="4" class="text-center py-4">Loading...</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
            
            <!-- Connection Info -->
            <div class="bg-white rounded-lg shadow-md p-6">
                <h2 class="text-xl font-semibold text-gray-800 mb-4">Connection Information</h2>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                        <h3 class="text-sm font-medium text-gray-500 mb-2">Status</h3>
                        <div id="connectionStatus" class="text-lg font-medium">Checking...</div>
                    </div>
                    <div>
                        <h3 class="text-sm font-medium text-gray-500 mb-2">Last Connection Attempt</h3>
                        <div id="lastConnectionAttempt" class="text-lg">-</div>
                    </div>
                    <div>
                        <h3 class="text-sm font-medium text-gray-500 mb-2">Connection Failures</h3>
                        <div id="connectionFailures" class="text-lg">0</div>
                    </div>
                    <div>
                        <h3 class="text-sm font-medium text-gray-500 mb-2">Connection Pool</h3>
                        <div id="connectionPool" class="text-lg">-</div>
                    </div>
                </div>
            </div>
        </div>
        
        <script>
            // Charts
            let hitMissChart;
            let distributionChart;
            
            // TTL policies
            const ttlPolicies = {
                'web_content': '24 hours',
                'financial_data': '1 hour',
                'keyword_analysis': '12 hours',
                'domain_info': '7 days',
                'system_settings': '24 hours',
                'user_settings': '30 days'
            };
            
            // Initialize charts
            function initCharts() {
                // Hit/Miss Chart
                const hitMissCtx = document.getElementById('hitMissChart').getContext('2d');
                hitMissChart = new Chart(hitMissCtx, {
                    type: 'doughnut',
                    data: {
                        labels: ['Hits', 'Misses'],
                        datasets: [{
                            data: [0, 0],
                            backgroundColor: [
                                'rgba(34, 197, 94, 0.6)',  // green
                                'rgba(239, 68, 68, 0.6)'   // red
                            ],
                            borderColor: [
                                'rgb(34, 197, 94)',
                                'rgb(239, 68, 68)'
                            ],
                            borderWidth: 1
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'bottom'
                            }
                        }
                    }
                });
                
                // Distribution Chart
                const distCtx = document.getElementById('distributionChart').getContext('2d');
                distributionChart = new Chart(distCtx, {
                    type: 'bar',
                    data: {
                        labels: ['Web Content', 'Financial Data', 'Domain Info', 'User Settings'],
                        datasets: [{
                            label: 'Cache Entries',
                            data: [0, 0, 0, 0],
                            backgroundColor: [
                                'rgba(59, 130, 246, 0.6)',  // blue
                                'rgba(139, 92, 246, 0.6)',  // purple
                                'rgba(245, 158, 11, 0.6)',  // amber
                                'rgba(16, 185, 129, 0.6)'   // green
                            ],
                            borderColor: [
                                'rgb(59, 130, 246)',
                                'rgb(139, 92, 246)',
                                'rgb(245, 158, 11)',
                                'rgb(16, 185, 129)'
                            ],
                            borderWidth: 1
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: {
                                beginAtZero: true
                            }
                        },
                        plugins: {
                            legend: {
                                display: false
                            }
                        }
                    }
                });
            }
            
            // Fetch and update metrics
            async function updateMetrics() {
                try {
                    const response = await fetch('/api/redis/metrics');
                    const data = await response.json();
                    
                    if (data.status === 'success') {
                        const metrics = data.metrics;
                        
                        // Update status badge
                        const statusBadge = document.getElementById('statusBadge');
                        statusBadge.textContent = metrics.healthy ? 'Healthy' : 'Unhealthy';
                        statusBadge.className = `px-3 py-1 rounded text-white text-sm ${metrics.healthy ? 'bg-green-600' : 'bg-red-600'}`;
                        
                        // Update key metrics
                        document.getElementById('hitRate').textContent = `${metrics.hit_rate}%`;
                        document.getElementById('totalRequests').textContent = metrics.total_requests;
                        document.getElementById('hits').textContent = metrics.hits;
                        document.getElementById('misses').textContent = metrics.misses;
                        
                        // Calculate and update error rate
                        const errorRate = metrics.total_requests > 0 
                            ? ((metrics.errors / metrics.total_requests) * 100).toFixed(1) 
                            : '0.0';
                        document.getElementById('errorRate').textContent = `${errorRate}%`;
                        
                        // Show last error if any
                        const lastErrorEl = document.getElementById('lastError');
                        if (metrics.last_error) {
                            lastErrorEl.textContent = metrics.last_error;
                            lastErrorEl.classList.remove('hidden');
                        } else {
                            lastErrorEl.classList.add('hidden');
                        }
                        
                        // Update connection info
                        document.getElementById('connectionStatus').textContent = metrics.healthy ? 'Connected' : 'Disconnected';
                        document.getElementById('connectionFailures').textContent = metrics.connection_failures;
                        document.getElementById('lastConnectionAttempt').textContent = metrics.last_connection_attempt || 'N/A';
                        document.getElementById('connectionPool').textContent = metrics.connection_pool_active ? 'Active' : 'Inactive';
                        
                        // Update charts
                        if (hitMissChart) {
                            hitMissChart.data.datasets[0].data = [metrics.hits, metrics.misses];
                            hitMissChart.update();
                        }
                        
                        // Update distribution chart
                        if (distributionChart && metrics.component_metrics) {
                            const componentData = [
                                metrics.component_metrics.web_content || 0,
                                metrics.component_metrics.financial_data || 0,
                                metrics.component_metrics.domain_info || 0,
                                metrics.component_metrics.user_settings || 0
                            ];
                            distributionChart.data.datasets[0].data = componentData;
                            distributionChart.update();
                        }
                        
                        // Update component table
                        updateComponentTable(metrics.component_metrics || {});
                    } else {
                        console.error('Error fetching metrics:', data.message);
                    }
                } catch (error) {
                    console.error('Error updating metrics:', error);
                }
            }
            
            // Update component table
            function updateComponentTable(componentMetrics) {
                const tableBody = document.getElementById('componentTable');
                tableBody.innerHTML = '';
                
                const components = [
                    { key: 'web_content', name: 'Web Content' },
                    { key: 'financial_data', name: 'Financial Data' },
                    { key: 'domain_info', name: 'Domain Info' },
                    { key: 'user_settings', name: 'User Settings' }
                ];
                
                components.forEach(component => {
                    const entries = componentMetrics[component.key] || 0;
                    const row = document.createElement('tr');
                    row.className = 'border-b';
                    
                    const nameCell = document.createElement('td');
                    nameCell.className = 'py-2 px-4 text-sm';
                    nameCell.textContent = component.name;
                    row.appendChild(nameCell);
                    
                    const entriesCell = document.createElement('td');
                    entriesCell.className = 'py-2 px-4 text-sm font-medium';
                    entriesCell.textContent = entries;
                    row.appendChild(entriesCell);
                    
                    const ttlCell = document.createElement('td');
                    ttlCell.className = 'py-2 px-4 text-sm';
                    ttlCell.textContent = ttlPolicies[component.key] || 'Default (1 hour)';
                    row.appendChild(ttlCell);
                    
                    const statusCell = document.createElement('td');
                    statusCell.className = 'py-2 px-4 text-sm';
                    const statusText = entries > 0 ? 'Active' : 'Inactive';
                    const statusClass = entries > 0 ? 'text-green-600' : 'text-gray-500';
                    statusCell.innerHTML = `<span class="${statusClass}">${statusText}</span>`;
                    row.appendChild(statusCell);
                    
                    tableBody.appendChild(row);
                });
            }
            
            // Handle refresh button
            document.getElementById('refreshBtn').addEventListener('click', () => {
                updateMetrics();
            });
            
            // Handle clear cache button
            document.getElementById('clearBtn').addEventListener('click', async () => {
                if (confirm('Are you sure you want to clear all Redis cache?')) {
                    try {
                        const response = await fetch('/api/redis/clear');
                        const data = await response.json();
                        
                        if (data.status === 'success') {
                            alert('Cache cleared successfully');
                            updateMetrics();
                        } else {
                            alert(`Failed to clear cache: ${data.message}`);
                        }
                    } catch (error) {
                        console.error('Error clearing cache:', error);
                        alert('Error clearing cache. See console for details.');
                    }
                }
            });
            
            // Initialize on load
            document.addEventListener('DOMContentLoaded', () => {
                initCharts();
                updateMetrics();
                
                // Set up auto-refresh (every 30 seconds)
                setInterval(updateMetrics, 30000);
            });
        </script>
    </body>
    </html>
    """
    
    # Check if Redis is enabled
    redis_enabled = hasattr(config, 'redis') and config.redis and config.redis.ping()
    
    if not redis_enabled:
        # Show a simplified version if Redis is not enabled
        return render_template_string("""
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Redis Cache Dashboard</title>
                <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css">
            </head>
            <body class="bg-gray-100 min-h-screen">
                <div class="container mx-auto px-4 py-8">
                    <h1 class="text-3xl font-bold text-gray-800 mb-8">Redis Cache Dashboard</h1>
                    <div class="bg-white rounded-lg shadow-md p-8">
                        <div class="flex items-center justify-center">
                            <div class="text-center">
                                <svg class="w-16 h-16 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                                </svg>
                                <h2 class="text-xl font-semibold text-gray-700 mb-2">Redis is not enabled</h2>
                                <p class="text-gray-500 mb-6">Redis caching is currently not configured or is unavailable.</p>
                                <div class="space-y-4">
                                    <div class="bg-blue-50 p-4 rounded-lg">
                                        <h3 class="font-medium text-blue-800 mb-2">How to enable Redis</h3>
                                        <ol class="list-decimal list-inside text-blue-700 space-y-2">
                                            <li>Install Redis server on your machine or use a cloud Redis service</li>
                                            <li>Set the following environment variables:
                                                <ul class="list-disc list-inside ml-4 mt-1">
                                                    <li>REDIS_HOST (default: localhost)</li>
                                                    <li>REDIS_PORT (default: 6379)</li>
                                                    <li>REDIS_DB (default: 0)</li>
                                                    <li>REDIS_PASSWORD (if needed)</li>
                                                </ul>
                                            </li>
                                            <li>Restart the application</li>
                                        </ol>
                                    </div>
                                    <div class="bg-yellow-50 p-4 rounded-lg">
                                        <h3 class="font-medium text-yellow-800">Note</h3>
                                        <p class="text-yellow-700">The application will continue to use file-based caching until Redis is enabled.</p>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </body>
            </html>
        """)
    
    return render_template_string(REDIS_DASHBOARD_TEMPLATE)
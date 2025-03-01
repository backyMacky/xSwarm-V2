HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>AI Business Analyzer Pro</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css" rel="stylesheet">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/jquery/3.6.0/jquery.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap" rel="stylesheet">
	<script src="https://cdnjs.cloudflare.com/ajax/libs/lodash.js/4.17.21/lodash.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.8.1/socket.io.min.js"></script>

<style>
    /* Global Styles */
    body {
        font-family: 'Roboto', sans-serif;
    }

    h1, h2, h3 {
        font-family: 'Roboto', sans-serif;
        font-weight: 700;
    }

    /* Buttons */
    .btn-primary {
        background-color: #3B82F6;
        color: white;
        border-radius: 0.375rem;
        padding: 0.5rem 1rem;
        transition: background-color 0.3s ease;
    }

    .btn-primary:hover {
        background-color: #2563EB;
    }

    .btn-primary:active {
        background-color: #1D4ED8;
    }

    /* Backgrounds */
    .gradient-bg {
        background: linear-gradient(120deg, #84fab0 0%, #8fd3f4 100%);
        min-height: 100vh;
    }

    /* Glass Morphism Card */
    .glass-card {
        background: rgba(255, 255, 255, 0.95);
        border: 1px solid rgba(255, 255, 255, 0.2);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
		overflow: visible;
    }

    .glass-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
    }

    /* Animations */
    .animate-fade-in {
        animation: fadeIn 0.3s ease-out forwards;
    }

    .animate-slide-up {
        animation: slideUp 0.3s ease-out forwards;
    }

    .animate-pulse {
        animation: pulse 2s infinite;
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

    @keyframes pulse {
        0%,
        100% {
            transform: scale(1);
        }
        50% {
            transform: scale(1.05);
        }
    }

    /* Agent Card Styling */
    .agent-card {
        background: white;
        cursor: pointer;
        position: relative;
        overflow: visible;
		z-index: 1;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .agent-card:hover {
        transform: translateY(-5px) scale(1.02);
        box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
    }

    .agent-card.selected {
        border: 2px solid #4CAF50;
        background-color: #f0fff4;
    }


    .version-dropdown.show {
        display: block;
    }

    /* Word Counter */
    .word-counter {
        transition: color 0.3s ease;
    }

    .word-counter.warning {
        color: #f59e0b;
    }

    .word-counter.error {
        color: #ef4444;
    }

    /* Loader Animation */
    .loader {
        width: 48px;
        height: 48px;
        border: 5px solid #FFF;
        border-bottom-color: #3B82F6;
        border-radius: 50%;
        animation: spin 1s linear infinite;
    }

    @keyframes spin {
        to {
            transform: rotate(360deg);
        }
    }

    /* Preloader Styles */
    .preloader {
        position: fixed;
        inset: 0;
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(5px);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 9999;
    }

    .preloader-content {
        text-align: center;
    }

    /* Progress Tracker Overlay */
    #progressTracker {
        display: none;
        justify-content: center;
        align-items: center;
        position: fixed;
        inset: 0;
        background: rgba(0, 0, 0, 0.5);
        z-index: 1000;
        padding: 2rem;
        backdrop-filter: blur(8px);
        transition: opacity 0.3s ease-in-out;
    }

    #progressTracker.active {
        display: flex;
        opacity: 1;
    }

    #progressTracker.hidden {
        display: none !important;
    }

    /* Progress Tracker Card */
    #progressTracker .glass-card {
        width: 800px !important;
        max-width: 90vw;
        min-height: 600px;
        margin: auto;
        padding: 2rem;
        background: rgba(255, 255, 255, 0.98);
        border-radius: 1rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
    }

    /* Ensure the overlay covers the entire viewport */
    .progress-overlay {
        position: fixed;
        inset: 0;
        background: rgba(0, 0, 0, 0.5);
        z-index: 999;
        display: none;
    }

    /* Tooltip */
    .tooltip {
        position: absolute;
        z-index: 50;
        padding: 0.5rem 1rem;
        background-color: rgba(0, 0, 0, 0.8);
        color: white;
        border-radius: 0.375rem;
        font-size: 0.875rem;
        pointer-events: none;
        white-space: nowrap;
        transform: translateY(-100%) translateX(-50%);
        opacity: 0;
        visibility: hidden;
        transition: opacity 0.2s ease-in-out, visibility 0.2s ease-in-out;
    }

    .tooltip.show {
        opacity: 1;
        visibility: visible;
    }

    /* AI Facts Carousel */
    .ai-facts-carousel {
        height: 4rem;
        display: flex;
        align-items: center;
        justify-content: center;
        position: relative;
        overflow: hidden;
    }

    .ai-facts-carousel .fact {
        position: absolute;
        opacity: 1;
        transition: opacity 0.5s ease-in-out;
    }

    .ai-facts-carousel .fact.active {
        opacity: 1;
    }

    /* Hide Scrollbar */
    .hide-scrollbar {
        scrollbar-width: none; /* Firefox */
        -ms-overflow-style: none; /* IE 10+ */
    }

    .hide-scrollbar::-webkit-scrollbar {
        display: none; /* Chrome, Safari, Opera */
    }

    /* Activity Feed */
    #activityList {
        max-height: 160px;
        overflow-y: auto;
        padding-right: 8px;
        margin-right: -8px;
    }

    #activityList .activity-feed-item {
        height: 70px;
        margin-bottom: 8px;
        padding: 12px;
    }

    #activityList .activity-feed-item:last-child {
        margin-bottom: 0;
    }

    /* Custom Scrollbar */
    #activityList::-webkit-scrollbar {
        width: 6px;
    }

    #activityList::-webkit-scrollbar-track {
        background: rgba(0, 0, 0, 0.05);
        border-radius: 3px;
    }

    #activityList::-webkit-scrollbar-thumb {
        background: rgba(59, 130, 246, 0.3);
        border-radius: 3px;
    }

    #activityList::-webkit-scrollbar-thumb:hover {
        background: rgba(59, 130, 246, 0.5);
    }

    /* Responsive Adjustments */
    @media (max-width: 640px) {
        .stage-indicator span {
            display: none;
        }

        .activity-feed {
            max-height: 120px;
        }

        .progress-container {
            padding: 1rem;
        }
    }

    /* Transition Utilities */
    .transition-all {
        transition: all 0.3s ease-in-out;
    }

    .transition-transform {
        transition: transform 0.3s ease-in-out;
    }

    .transition-opacity {
        transition: opacity 0.3s ease-in-out;
    }

    /* Focus States */
    .focus-within-ring:focus-within {
        box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.5);
    }

    /* Active States */
    .active-scale:active {
        transform: scale(0.98);
    }

    /* Additional Styles */
    /* Shine Effect */
    .shine-effect {
        background: linear-gradient(
            90deg,
            #3B82F6 0%,
            #60A5FA 25%,
            #3B82F6 50%,
            #60A5FA 75%,
            #3B82F6 100%
        );
        background-size: 200% auto;
        animation: shine 3s linear infinite;
    }

    @keyframes shine {
        to {
            background-position: 200% center;
        }
    }

    /* Animations */
    .animate-spin {
        animation: spin 1s linear infinite;
    }

    .animate-soft-pulse {
        animation: softPulse 2s ease-in-out infinite;
    }

    @keyframes softPulse {
        0%,
        100% {
            transform: scale(1);
        }
        50% {
            transform: scale(1.02);
        }
    }
	
	.version-dropdown {
        display: none;
        position: absolute;
        right: 0;
        top: 100%;
        margin-top: 0.5rem;
        min-width: 120px;
        background: white;
        border-radius: 0.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        z-index: 999; /* Increased z-index */
		transition: opacity 0.2s ease-in-out, transform 0.2s ease-in-out;
        opacity: 0;
        transform: translateY(-10px);		
    }
	
	.version-dropdown.show {
        display: block;
        opacity: 1;
        transform: translateY(0);
    }

    /* Hover effect for version options */
    .version-option:hover {
        background-color: #f0f9ff;
    }

.focus-area-tag {
    transition: background-color 0.3s ease;
}

.focus-area-tag.highlight {
    background-color: #c6f6d5;
}

.focus-area-tag .remove-tag {
    cursor: pointer;
    transition: color 0.3s ease;
}

.focus-area-tag .remove-tag:hover {
    color: #e53e3e;
}

/* Custom max-height for #grid-agents */
    @media (min-width: 1024px) { /* lg screens and up */
        #grid-agents {
            max-height: 464px; /* 2 rows of agents */
			scroll-behavior: smooth;
        }
    }

    @media (min-width: 768px) and (max-width: 1023px) { /* md screens */
        #grid-agents {
            max-height: 696px; /* 3 rows of agents */
			scroll-behavior: smooth;
        }
    }

    @media (max-width: 767px) { /* sm screens */
        #grid-agents {
            max-height: 1440px; /* 6 rows of agents */
			scroll-behavior: smooth;
        }
    }
	
	    /* Adjust the agent card height if necessary */
    .agent-card {
        height: 210px; /* Adjust based on actual agent card height */
		scroll-behavior: smooth;
		transition: transform 0.5s ease, box-shadow 0.5s ease;
    }

    /* Optional: Custom scrollbar for #grid-agents */
    #grid-agents::-webkit-scrollbar {
        width: 8px;
    }

    #grid-agents::-webkit-scrollbar-track {
        background: #f0f0f0;
    }

    #grid-agents::-webkit-scrollbar-thumb {
        background-color: #cbd5e1;
        border-radius: 4px;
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

        .sticky-header.scrolled {
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        }

        .header-container {
            max-width: 1280px;
            margin: 0 auto;
            padding: 0 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .logo-section {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .button-glow {
            animation: glow 2s ease-in-out infinite;
        }

        @keyframes glow {
            0%, 100% {
                box-shadow: 0 0 5px rgba(59, 130, 246, 0.5);
            }
            50% {
                box-shadow: 0 0 20px rgba(59, 130, 246, 0.8);
            }
        }
        
        /* Toggle Switch Styles */
.toggle-checkbox:checked {
    right: 0;
    border-color: #2563eb;
}
.toggle-checkbox:checked + .toggle-label {
    background-color: #3b82f6;
}
.toggle-label {
    transition: background-color 0.2s ease-in-out;
}
        
   @keyframes steam {
        0% {
            transform: translateY(0) scale(1);
            opacity: 0;
        }
        50% {
            transform: translateY(-10px) scale(1.2);
            opacity: 0.5;
        }
        100% {
            transform: translateY(-20px) scale(1);
            opacity: 0;
        }
    }

    @keyframes float-slow {
        0%, 100% {
            transform: translateY(0);
        }
        50% {
            transform: translateY(-3px);
        }
    }

    .animate-steam path {
        animation: steam 2s infinite ease-out;
    }

    .animate-float-slow {
        animation: float-slow 3s infinite ease-in-out;
    }

    #coffee-support:hover .tooltip {
        opacity: 1;
        transform: translateY(0) scale(1);
    }

    /* Responsive adjustments */
    @media (max-width: 640px) {
        #coffee-support {
            bottom: 4rem;
            right: 1rem;
        }
    }

    /* When scrolling down, make button more compact */
    .scrolled #coffee-support a {
        padding: 0.5rem 1rem;
    }

    /* Scroll-triggered animations */
    .scroll-hide {
        opacity: 0;
        transform: translateY(20px);
        transition: all 0.3s ease-out;
    }

    .scroll-show {
        opacity: 1;
        transform: translateY(0);
    }
    
.notification {
    padding: 1rem 1.5rem;
    border-radius: 0.5rem;
    color: white;
    margin-bottom: 0.5rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    max-width: 24rem;
    animation: slideIn 0.3s ease-out forwards;
    position: relative;
}

.notification.success { background-color: #10B981; }
.notification.error { background-color: #EF4444; }
.notification.warning { background-color: #F59E0B; }
.notification.info { background-color: #3B82F6; }

.notification.hiding {
    animation: slideOut 0.3s ease-in forwards;
}

@keyframes slideIn {
    from {
        opacity: 0;
        transform: translateX(100%);
    }
    to {
        opacity: 1;
        transform: translateX(0);
    }
}

@keyframes slideOut {
    from {
        opacity: 1;
        transform: translateX(0);
    }
    to {
        opacity: 0;
        transform: translateX(100%);
    }
}

.notification-icon {
    width: 20px;
    height: 20px;
    flex-shrink: 0;
}
</style>

	
</head>
<body class="gradient-bg min-h-screen">
<div id="notification-container" class="fixed top-4 right-4 z-50 flex flex-col gap-2"></div>

    <!-- Initial Preloader (Visible on Site Load Only) -->
    {% if not result %}
    <div id="initialPreloader" class="preloader">
        <div class="preloader-content">
            <div class="w-24 h-24 mx-auto mb-6 relative">
                <!-- Orbital Loading Animation -->
                <div class="absolute inset-0 animate-spin">
                    <svg viewBox="0 0 100 100" class="w-full h-full">
                        <circle cx="50" cy="50" r="45" fill="none" stroke="#3B82F6" stroke-width="8" stroke-dasharray="70 30" />
                    </svg>
                </div>
                <!-- Central AI Icon -->
                <div class="absolute inset-0 flex items-center justify-center">
                    <svg class="w-12 h-12 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                </div>
            </div>
            <h2 id="initialLoadingStage" class="text-2xl font-bold text-gray-800 mb-2 animate-pulse">Loading Site...</h2>
            <p id="initialLoadingSubtext" class="text-gray-600 mb-6">Please wait while we prepare the application for you.</p>
        </div>
    </div>
    {% endif %}

    <!-- Header Section -->
    <header class="sticky-header">
        <div class="header-container">
            <!-- Logo and Title Section -->
            <div class="logo-section flex items-center space-x-6">
                <div class="flex items-center">
                    <h1 class="text-3xl font-bold text-gray-800">AI Business Analyzer</h1>
                    <span class="ml-2 px-2 py-1 text-sm bg-blue-100 text-blue-800 rounded-full">Pro</span>
                </div>
                
            </div>

            <!-- Action Buttons -->
            <div class="flex items-center space-x-4">
                <!-- Help Button -->
                <button type="button" onclick="toggleHelp()" 
                        class="p-2 rounded-lg hover:bg-gray-100 transition-colors duration-200">
                    <svg class="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                    </svg>
                </button>

                <!-- Settings Button -->
                <button type="button" onclick="toggleSettings()" 
                        class="p-2 rounded-lg hover:bg-gray-100 transition-colors duration-200">
                    <svg class="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"/>
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
                    </svg>
                </button>

                <!-- Run Analysis Button -->
                <button type="submit" form="analysisForm" id="run-analysis" 
                        class="bg-blue-600 text-white px-8 py-3 rounded-lg hover:bg-blue-700 transform hover:scale-105 transition-all duration-200 button-glow flex items-center gap-2">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M13 10V3L4 14h7v7l9-11h-7z"/>
                    </svg>
                    Run Analysis
                </button>
            </div>
        </div>
    </header>

    <!-- Help Overlay -->
    <div id="helpOverlay" class="fixed inset-0 bg-black/40 backdrop-blur-md hidden z-50 items-center justify-center">
        <div class="bg-white rounded-2xl shadow-2xl w-[450px] p-8 transform opacity-0 transition-all duration-300">
            <!-- Help Content Header -->
            <div class="flex items-center justify-between mb-6">
                <div class="flex items-center">
                    <div class="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center">
                        <svg class="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                  d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                        </svg>
                    </div>
                    <h2 class="text-2xl font-bold text-gray-800 ml-4">Help & Documentation</h2>
                </div>
                <button onclick="toggleHelp()" class="p-2 hover:bg-gray-100 rounded-lg transition-colors duration-200">
                    <svg class="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                    </svg>
                </button>
            </div>

            <!-- Help Content -->
            <div class="space-y-6">
                <!-- Quick Start -->
                <div>
                    <h3 class="text-lg font-semibold text-gray-800 mb-3">Quick Start Guide</h3>
                    <div class="bg-gray-50 rounded-lg p-4 space-y-3">
                        <p class="flex items-center text-gray-700">
                            <span class="w-6 h-6 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center mr-3">1</span>
                            Enter your project brief in the text area
                        </p>
                        <p class="flex items-center text-gray-700">
                            <span class="w-6 h-6 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center mr-3">2</span>
                            Select AI agents to assist with your analysis
                        </p>
                        <p class="flex items-center text-gray-700">
                            <span class="w-6 h-6 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center mr-3">3</span>
                            Add focus areas to guide the analysis
                        </p>
                        <p class="flex items-center text-gray-700">
                            <span class="w-6 h-6 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center mr-3">4</span>
                            Click "Run Analysis" to start
                        </p>
                    </div>
                </div>

                <!-- Agent Descriptions -->
                <div>
                    <h3 class="text-lg font-semibold text-gray-800 mb-3">Available Agents</h3>
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {% for agent_name, versions in agents_dict.items() %}
                        <div class="bg-gray-50 rounded-lg p-4">
                            <h4 class="font-medium text-gray-800">{{ agent_name|replace('_', ' ')|title }}</h4>
                            <p class="text-sm text-gray-600">{{ versions[0].metadata.description }}</p>
                        </div>
                        {% endfor %}
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Settings Overlay -->
    <div id="settingsOverlay" class="fixed inset-0 bg-black/40 backdrop-blur-md hidden z-50 items-center justify-center">
        <div class="bg-white rounded-2xl shadow-2xl w-[800px] max-w-[95vw] p-8 transform scale-95 opacity-0 transition-all duration-300">
            <!-- Settings Header -->
            <div class="flex items-center justify-between mb-6">
                <div class="flex items-center">
                    <div class="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center">
                        <svg class="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                  d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"/>
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                  d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
                        </svg>
                    </div>
                    <h2 class="text-2xl font-bold text-gray-800 ml-4">Settings</h2>
                </div>
                <button onclick="toggleSettings()" class="p-2 hover:bg-gray-100 rounded-lg transition-colors duration-200">
                    <svg class="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                    </svg>
                </button>
            </div>
        
    <!-- Settings Content -->
        <div class="space-y-6">
    <!-- API Features -->
    <div>
        <h3 class="text-lg font-semibold text-gray-800 mb-4">Data Sources</h3>
        <div class="space-y-4">
            <!-- Web Search -->
            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div>
                    <div class="flex items-center space-x-2">
                        <label class="font-medium text-gray-700">Web Search</label>
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gradient-to-r from-green-100 to-green-200 text-green-800">
                            Basic
                        </span>
                    </div>
                    <p class="text-sm text-gray-500">Include relevant web data in analysis</p>
                </div>
                <div class="relative inline-block w-12 h-6 transition duration-200 ease-in-out">
                    <input type="checkbox" id="webSearch" {% if client_settings.web_search_enabled %}checked{% endif %} class="toggle-checkbox absolute block w-6 h-6 rounded-full bg-white border-4 appearance-none cursor-pointer"/>
                    <label for="webSearch" class="toggle-label block overflow-hidden h-6 rounded-full bg-gray-300 cursor-pointer"></label>
                </div>
            </div>

            <!-- Financial API -->
            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div>
                    <div class="flex items-center space-x-2">
                        <label class="font-medium text-gray-700">Financial Data</label>
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gradient-to-r from-green-100 to-green-200 text-green-800">
                            Basic
                        </span>
                    </div>
                    <p class="text-sm text-gray-500">Access financial metrics and market data</p>
                </div>
                <div class="relative inline-block w-12 h-6 transition duration-200 ease-in-out">
                    <input type="checkbox" id="financialApi" checked class="toggle-checkbox absolute block w-6 h-6 rounded-full bg-white border-4 appearance-none cursor-pointer"/>
                    <label for="financialApi" class="toggle-label block overflow-hidden h-6 rounded-full bg-gray-300 cursor-pointer"></label>
                </div>
            </div>

            <!-- Source Citations -->
            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div>
                    <div class="flex items-center space-x-2">
                        <label class="font-medium text-gray-700">Include Source Citations</label>
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gradient-to-r from-green-100 to-green-200 text-green-800">
                            Basic
                        </span>
                    </div>
                    <p class="text-sm text-gray-500">Add references to data sources</p>
                </div>
                <div class="relative inline-block w-12 h-6 transition duration-200 ease-in-out">
                    <input type="checkbox" id="includeCitations" {% if client_settings.include_citations %}checked{% endif %} class="toggle-checkbox absolute block w-6 h-6 rounded-full bg-white border-4 appearance-none cursor-pointer"/>
                    <label for="includeCitations" class="toggle-label block overflow-hidden h-6 rounded-full bg-gray-300 cursor-pointer"></label>
                </div>
            </div>
            
            <!-- Librarian -->
            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div>
                    <div class="flex items-center space-x-2">
                        <label class="font-medium text-gray-700">Include Expert Librarian</label>
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gradient-to-r from-green-100 to-green-200 text-green-800">
                            PRO
                        </span>
                    </div>
                    <p class="text-sm text-gray-500">Add expert insights from library</p>
                </div>
                <div class="relative inline-block w-12 h-6 transition duration-200 ease-in-out">
                    <input type="checkbox" id="librarianEnabled" {% if client_settings.librarian_enabled %}checked{% endif %} class="toggle-checkbox absolute block w-6 h-6 rounded-full bg-white border-4 appearance-none cursor-pointer"/>
                    <label for="librarianEnabled" class="toggle-label block overflow-hidden h-6 rounded-full bg-gray-300 cursor-pointer"></label>
                </div>
            </div>

            <!-- Premium APIs (Disabled) -->
            <div class="p-3 bg-gray-50 rounded-lg opacity-50 cursor-not-allowed">
                <div class="flex items-center justify-between mb-2">
                    <div class="flex items-center space-x-2">
                        <label class="font-medium text-gray-700">Premium Data Sources</label>
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800">
                            Pro
                        </span>
                    </div>
                </div>
                <div class="space-y-2 text-sm text-gray-500">
                    <p>Additional data sources including:</p>
                    <div class="flex items-center">
                        <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                        </svg>
                        <span>Real-time market data</span>
                    </div>
                    <div class="flex items-center">
                        <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                        </svg>
                        <span>Industry-specific databases</span>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Model Settings -->
    <div>
        <h3 class="text-lg font-semibold text-gray-800 mb-4">Model Settings</h3>    
        <div class="space-y-4">
            <!-- Model Selection -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div class="space-y-2">
                    <div class="flex items-center space-x-2">
                        <label class="block text-sm font-medium text-gray-700">Model</label>
                    </div>
                    <select name="model" class="w-full p-2 rounded-lg border border-gray-200 focus:ring-2 focus:ring-blue-400">
                        <option value="gpt-3.5-turbo">GPT-3.5 Turbo (Basic)</option>
                        <option value="gpt-3.5-turbo-16k">GPT-3.5 Turbo 16K (Basic)</option>
                        <optgroup label="Pro Models" disabled>
                            <option value="gpt-4">GPT-4 (Pro)</option>
                            <option value="gpt-4-turbo">GPT-4 Turbo (Pro)</option>
                            <option value="gpt-4-32k">GPT-4 32K (Pro+)</option>
                        </optgroup>
                    </select>
                </div>
                
                <!-- Temperature Control -->
                <div class="space-y-2">
                    <div class="flex items-center space-x-2">
                        <label class="block text-sm font-medium text-gray-700">Temperature</label>
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gradient-to-r from-green-100 to-green-200 text-green-800">
                            Basic
                        </span>
                    </div>
                    <div class="flex items-center space-x-4">
                        <input type="range" name="temperature" min="0" max="1" step="0.1" value="0.7"
                               class="flex-1" oninput="updateTemperatureValue(this.value)">
                        <span id="temperatureValue" class="text-sm font-medium text-gray-600 w-12 text-center">{{ client_settings.temperature }}</span>
                    </div>
                </div>
            </div>

            <!-- Max Rounds with Tooltip -->
            <div class="relative">
                <div class="flex items-center space-x-2">
                    <label class="block text-sm font-medium text-gray-700">Maximum Analysis Rounds</label>
                    <div class="relative group">
                        <svg class="w-4 h-4 text-gray-400 cursor-help" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                        </svg>
                        <div class="absolute left-0 bottom-full mb-2 w-64 p-2 bg-gray-800 text-white text-xs rounded-lg 
                                  opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 z-10">
                            Determines how many iterations the AI agents will perform. More rounds can lead to more thorough analysis but will take longer.
                            Basic: Up to 10 rounds
                            Pro: Unlimited rounds
                        </div>
                    </div>
                    <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gradient-to-r from-green-100 to-green-200 text-green-800">
                        Basic
                    </span>
                </div>
                <input type="number" name="max_round" min="1" max="10" value="{{ client_settings.max_round }}"
                       class="mt-1 w-full p-2 rounded-lg border border-gray-200 focus:ring-2 focus:ring-blue-400">
                <p class="mt-1 text-sm text-gray-500">Free tier limited to 10 rounds</p>
            </div>
        </div>

        <!-- Save Settings Button -->
        <div class="mt-8 flex justify-end">
            <button type="button" onclick="saveSettings()" 
                    class="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition-colors duration-200">
                Save Settings
            </button>
        </div>
    </div>
</div>
    </div>
</div>

    <!-- Main Content -->
    <div class="container mx-auto px-4 py-8">
        

        <!-- Main Form -->
        <form method="POST" id="analysisForm" class="space-y-8">
        <input type="hidden" id="analysis_mode_input" name="analysisMode" value="project">
		
            <!-- Project Brief Section -->
            <div class="glass-card rounded-xl p-6 animate-slide-up">
                <div class="flex items-center justify-between mb-6">
                    <div class="flex items-center">
                        <div class="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center">
                            <svg class="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                            </svg>
                        </div>
                        <div class="hidden md:flex items-center space-x-4">
                            <div class="bg-white rounded-lg shadow-sm px-3 py-2">
                                <label class="text-xs text-gray-500 block">Analysis Mode</label>
                                <select id="analysisMode" onchange="updateAnalysisMode()"
                                    class="text-sm font-semibold text-gray-800 bg-transparent border-none focus:ring-0 cursor-pointer">
                                    <option value="project">🤖 Project Brief</option>
                                    <option value="negotiation">🤝 Negotiation Scenario</option>
                                    <option value="report">📋 Report Generation</option>
                                    <option value="life-coach">🧘‍♀️ Life Coaching</option>
                                    <option value="psychologist">🧠 Psychological Therapy</option>
                                    <option value="emotion_strategy">💡 Emotion-Driven Strategy</option>
                                    <option value="ethical_dilemma">🧭 Ethical Dilemma Resolution</option>
                                    <option value="roleplay">🎭 Roleplay Simulation</option>
                                    <option value="health_councel">🍎 Health & Wellness Counseling</option>
                                    <option value="conflict_resolution">🔍 Conflict Resolution</option>
                                    <option value="flow">🔄 Workflow Builder</option>
                                </select>
                            </div>
                        </div>
                    </div>
                    <div class="flex items-center">
                        <div class="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center">
                            <svg class="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                                    d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                            </svg>
                        </div>
                        <h2 class="text-2xl font-semibold text-gray-800 ml-3">Focus Areas</h2>
                    </div>
                </div>

                <div class="flex flex-col lg:flex-row gap-6">
                    <!-- Project Brief Textarea -->
                    <div class="flex-grow">
                        <div class="relative">
                            <textarea
                                class="w-full h-48 p-4 rounded-lg border border-gray-200 focus:ring-2 focus:ring-blue-400 focus:border-transparent"
                                id="project_brief"
                                name="project_brief"
                                placeholder="Describe your business opportunity in detail..."
                                required>{{ form_data.project_brief }}</textarea>
                            <div class="absolute bottom-4 right-4 word-counter">
                                <span id="wordCount">0</span> words
                            </div>
                        </div>
                    </div>

                    <!-- Focus Areas Card -->
                    <div class="lg:w-80">
                        <div class="bg-white rounded-lg shadow-sm p-4">
                            <div class="flex items-center mb-4">
                                <input
                                    class="flex-1 px-4 py-2 rounded-lg border border-gray-200 focus:ring-2 focus:ring-blue-400 focus:border-transparent"
                                    id="focusAreaInput"
                                    name="focusAreaInput"
                                    placeholder="Enter a focus area..."
                                />
                                <button
                                    class="ml-2 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-400"
                                    id="addFocusArea"
                                    type="button">
                                    Add
                                </button>
                            </div>
                            <div class="h-[160px] overflow-y-auto" id="focusAreaTags">
                                <!-- Focus area tags will be dynamically inserted here -->
                            </div>
                            This section is for adding <b>stock tickers</b> or focus areas such as "<b>technology</b>", "<b>economy_macro</b>" or "<b>finance</b>".
                        </div>
                    </div>
                </div>
            </div>

			<!-- Agents Selection Section -->
			<div class="glass-card rounded-xl p-6 animate-slide-up">
				<div class="flex items-center justify-between mb-6">
					<h2 class="text-2xl font-semibold text-gray-800">Select AI Agents</h2>
                    <!-- Workflow Builder Button -->
                    <button type="button" onclick="openWorkflowBuilder()" 
                            class="p-2 rounded-lg hover:bg-gray-100 transition-colors duration-200 relative group">
                        <svg class="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                  d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"/>
                        </svg>
                        <span class="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-2 py-1 text-xs text-white bg-gray-900 rounded opacity-0 group-hover:opacity-100 transition-opacity duration-200">
                            Workflow Builder
                        </span>
                    </button>
					
					<!-- Added Filter and Sort Controls -->
					<div class="flex items-center space-x-4">
						<!-- Search Filter -->
						<div class="relative">
							<input 
								type="text" 
								id="agentFilter"
								class="w-48 pl-10 pr-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-400"
								placeholder="Filter agents..."
							>
							<div class="absolute left-3 top-2.5">
								<svg class="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
										  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
								</svg>
							</div>
						</div>
						
						<!-- Sort Dropdown -->
						<select 
							id="agentSort" 
							class="border rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-400"
						>
							<option value="name-asc">Name (A-Z)</option>
							<option value="name-desc">Name (Z-A)</option>
							<option value="version-desc">Latest Version</option>
							<option value="version-asc">Oldest Version</option>
						</select>
					</div>
				</div>

				<!-- Modified grid container with max-height and scroll -->
				<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 overflow-y-auto px-1"
					id="grid-agents">
					{% for agent_name, versions in agents_dict.items() %}
						<div class="agent-card rounded-xl p-4 shadow-sm hover:shadow-md" data-agent-id="{{ agent_name }}" 
							 data-agent-name="{{ agent_name }}" data-agent-version="{{ versions[0].version }}">
							<!-- Agent Header -->
                        <div class="flex items-start justify-between mb-4">
                            <div class="flex items-center">
                                <div class="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center">
                                    <svg class="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                              d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
                                    </svg>
                                </div>
                                <div class="ml-3">
                                    <h3 class="text-lg font-semibold">{{ agent_name.replace('_', ' ').title() }}</h3>
                                </div>
                            </div>
                            <div class="version-selector relative">
								<button type="button" class="version-button px-2 py-1 text-sm bg-gray-50 rounded-full hover:bg-gray-100 focus:outline-none">
									<span>v{{ versions[0].version }}</span>
									<svg class="w-4 h-4 ml-1 inline-block" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/>
									</svg>
								</button>
								<!-- Version Dropdown -->
								<div class="version-dropdown absolute right-0 mt-2 w-40 bg-white border border-gray-200 rounded-md shadow-lg hidden">
									{% for version_agent in versions %}
										<button type="button" 
												class="version-option w-full text-left px-4 py-2 hover:bg-blue-50 {% if version_agent.version == versions[0].version %}bg-blue-50{% endif %}" 
												data-version="{{ version_agent.version }}"
												data-description="{{ version_agent.metadata.description }}"
												data-tags="{{ version_agent.metadata.tags|join(',') }}">
											v{{ version_agent.version }}
										</button>
									{% endfor %}
								</div>
							</div>
                        </div>

                        <!-- Agent Info -->
                        <div class="agent-info">
                            <p class="text-sm text-gray-600 mb-4">{{ versions[0].metadata.description }}</p>  <!-- Display description of default version -->
                            <div class="flex flex-wrap gap-2">
                                {% for tag in versions[0].metadata.tags[:3] %}
                                <span class="text-xs px-2 py-1 bg-blue-50 text-blue-600 rounded-full">{{ tag }}</span>
                                {% endfor %}
                                {% if versions[0].metadata.tags|length > 3 %}
                                <span class="text-xs px-2 py-1 bg-gray-50 text-gray-500 rounded-full">+{{ versions[0].metadata.tags|length - 3 }} more</span>
                                {% endif %}
                            </div>
                        </div>

                        <!-- Hidden Checkbox -->
                        <input type="checkbox" class="hidden agent-checkbox" name="agents" 
                               value="{{ agent_name }}|{{ versions[0].version }}"
                               {% if agent_name + '|' + versions[0].version in form_data.selected_agents %}checked{% endif %}>
                    </div>
                    {% endfor %}
                </div>
            </div>
            <!-- Workflow Builder Modal -->
            <div id="workflowBuilderModal" class="fixed inset-0 bg-black bg-opacity-50 z-50 hidden">
                <div class="absolute inset-4 bg-white rounded-xl shadow-2xl flex flex-col">
                    <div class="flex items-center justify-between p-4 border-b border-gray-200">
                        <h2 class="text-xl font-semibold text-gray-800">Workflow Builder</h2>
                        <button onclick="closeWorkflowBuilder()" class="p-2 hover:bg-gray-100 rounded-lg transition-colors duration-200">
                            <svg class="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                            </svg>
                        </button>
                    </div>
                    <div id="workflowContent" class="flex-1">
                        <!-- Workflow content will be loaded here -->
                    </div>
                </div>
            </div>
            
        </form>
       
      <div id="progressTracker" class="fixed inset-0 bg-black/60 backdrop-blur-md flex items-center justify-center z-50 opacity-0 transition-opacity duration-300 hidden">
    <div class="bg-white rounded-2xl shadow-2xl w-[800px] max-w-[95vw] p-10 transform scale-95 transition-all duration-300">
        <!-- Header -->
        <div class="text-center mb-12">
            <div class="w-20 h-20 mx-auto mb-6 relative group">
                <div class="absolute inset-0 animate-spin">
                    <svg viewBox="0 0 100 100" class="w-full h-full">
                        <circle cx="50" cy="50" r="45" fill="none" stroke="#3B82F6" stroke-width="6" stroke-dasharray="70 30" />
                    </svg>
                </div>
                <div class="absolute inset-0 flex items-center justify-center animate-pulse">
                    <svg class="w-10 h-10 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                </div>
            </div>
            <h3 class="text-3xl font-bold text-gray-900 mb-3">Analyzing Your Project</h3>
            <p class="text-gray-600 text-lg">Our AI agents are processing your request</p>
        </div>

        <!-- AI Facts Ticker -->
        <div class="bg-gradient-to-r from-blue-50 via-blue-100 to-blue-50 rounded-xl mb-8">
            <div class="relative h-12 flex items-center justify-center overflow-hidden">
                <div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center absolute left-4">
                    <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                    </svg>
                </div>
                <div class="ai-facts-carousel px-16 w-full">
                    <p class="fact text-center text-sm text-gray-600 font-medium animate-slide">
                        <!-- Facts will be dynamically inserted here -->
                    </p>
                </div>
            </div>
        </div>

        <!-- Integrated Stages and Progress -->
        <div class="space-y-6 mb-8">
            <!-- Stage Cards - Each card represents a stage -->
            <div class="stage-cards space-y-4">
                <!-- Initialize Stage -->
                <div class="stage-card bg-white rounded-xl border border-gray-200 p-6 transition-all duration-300 hover:shadow-md">
                    <div class="flex items-start space-x-4">
                        <div class="flex-shrink-0 mt-1">
                            <div class="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
                                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
                                </svg>
                            </div>
                        </div>
                        <div class="flex-1">
                            <div class="flex items-center justify-between mb-2">
                                <h4 class="text-lg font-semibold text-gray-900">Initialize</h4>
                                <span class="text-sm font-medium text-blue-600 bg-blue-50 px-3 py-1 rounded-full">Stage 1/4</span>
                            </div>
                            <p class="text-sm text-gray-600 mb-3">Setting up analysis environment and loading AI models</p>
                            <div class="w-full bg-gray-100 rounded-full h-2">
                                <div class="stage-progress bg-blue-600 h-full rounded-full transition-all duration-300"></div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Process Stage -->
                <div class="stage-card bg-white rounded-xl border border-gray-200 p-6 transition-all duration-300 hover:shadow-md">
                    <div class="flex items-start space-x-4">
                        <div class="flex-shrink-0 mt-1">
                            <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 14l-7 7m0 0l-7-7m7 7V3"/>
                                </svg>
                            </div>
                        </div>
                        <div class="flex-1">
                            <div class="flex items-center justify-between mb-2">
                                <h4 class="text-lg font-semibold text-gray-900">Process</h4>
                                <span class="text-sm font-medium text-gray-600 bg-gray-50 px-3 py-1 rounded-full">Stage 2/4</span>
                            </div>
                            <p class="text-sm text-gray-600 mb-3">Processing data and extracting key insights</p>
                            <div class="w-full bg-gray-100 rounded-full h-2">
                                <div class="stage-progress bg-gray-300 h-full rounded-full transition-all duration-300"></div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Generate Stage -->
                <div class="stage-card bg-white rounded-xl border border-gray-200 p-6 transition-all duration-300 hover:shadow-md">
                    <div class="flex items-start space-x-4">
                        <div class="flex-shrink-0 mt-1">
                            <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                                </svg>
                            </div>
                        </div>
                        <div class="flex-1">
                            <div class="flex items-center justify-between mb-2">
                                <h4 class="text-lg font-semibold text-gray-900">Generate</h4>
                                <span class="text-sm font-medium text-gray-600 bg-gray-50 px-3 py-1 rounded-full">Stage 3/4</span>
                            </div>
                            <p class="text-sm text-gray-600 mb-3">Creating comprehensive analysis and recommendations</p>
                            <div class="w-full bg-gray-100 rounded-full h-2">
                                <div class="stage-progress bg-gray-300 h-full rounded-full transition-all duration-300"></div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Complete Stage -->
                <div class="stage-card bg-white rounded-xl border border-gray-200 p-6 transition-all duration-300 hover:shadow-md">
                    <div class="flex items-start space-x-4">
                        <div class="flex-shrink-0 mt-1">
                            <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                                <svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                                </svg>
                            </div>
                        </div>
                        <div class="flex-1">
                            <div class="flex items-center justify-between mb-2">
                                <h4 class="text-lg font-semibold text-gray-900">Complete</h4>
                                <span class="text-sm font-medium text-gray-600 bg-gray-50 px-3 py-1 rounded-full">Stage 4/4</span>
                            </div>
                            <p class="text-sm text-gray-600 mb-3">Finalizing results and preparing presentation</p>
                            <div class="w-full bg-gray-100 rounded-full h-2">
                                <div class="stage-progress bg-gray-300 h-full rounded-full transition-all duration-300"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Activity Feed - Scrollable Section -->
		<div class="bg-gray-50 rounded-xl p-6 border border-gray-200">
			<div class="flex items-center justify-between mb-4">
				<h5 class="text-lg font-semibold text-gray-800">Activity Log</h5>
				<span id="totalProgress" class="text-sm font-medium text-gray-500 bg-white px-3 py-1 rounded-full shadow-sm"></span>
			</div>
			<div id="activityList" class="space-y-3">
				<!-- Activities will be dynamically inserted here -->
			</div>
		</div>
		
    </div>
</div>

    </div>
    
    <!-- Floating Buy Me Coffee Button -->
<div id="coffee-support" class="fixed bottom-8 right-8 z-50 flex flex-col items-end">
    <!-- Main Button -->
    <a href="https://www.buymeacoffee.com/bloombrine" 
       target="_blank" 
       rel="noopener noreferrer"
       class="group relative flex items-center gap-3 px-6 py-3 bg-gradient-to-r from-yellow-400 to-yellow-500 hover:from-yellow-500 hover:to-yellow-600 text-white rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-1 transition-all duration-300">
        <!-- Coffee Cup Animation -->
        <div class="relative w-6 h-6">
            <svg class="w-6 h-6 absolute animate-steam opacity-0 group-hover:opacity-100" 
                 fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path class="animate-float-slow" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                      d="M5 10c1-1 2.27-1.93 4-2 1.73.07 3 1 4 2" />
            </svg>
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                      d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
            </svg>
        </div>
        <span class="font-medium">Support development 💡</span>
        <!-- Shine Effect -->
        <div class="absolute inset-0 rounded-xl overflow-hidden">
            <div class="absolute inset-0 transform -translate-x-full hover:translate-x-full transition-transform duration-1500 bg-gradient-to-r from-transparent via-white/20 to-transparent group-hover:translate-x-full"></div>
        </div>
    </a>

    <!-- Tooltip that appears on hover -->
    <div class="bg-white rounded-lg shadow-xl p-4 mt-4 max-w-xs transform scale-0 group-hover:scale-100 transition-transform duration-200 origin-bottom-right">
        <p class="text-gray-800 text-sm">If you find this tool helpful, consider supporting its development! ☕️</p>
    </div>
</div>

<script>
/*
    This script block has been refactored and reorganized by a senior developer
    with decades of experience. The goal is to retain all original functionality,
    while improving the structure, robustness, clarity, and maintainability of 
    the code—particularly focusing on the socket handling portion.

    Key Improvements:
    - The SocketHandler class has been redesigned for cleaner, more robust logic.
    - The code is organized into clear sections: configuration, classes, UI logic, 
      event handlers, and initialization.
    - Careful comments and consistent coding style have been applied.
    - All original functionalities and references are retained. Nothing has been removed.
*/

// -------------------------
// Global Configuration & Constants
// -------------------------
const modeConfigs = {
    'project': {
        'title': "Project Brief Analysis",
        'description': "Analyze business opportunities and project feasibility",
        'placeholder': "Describe your business opportunity or project idea in detail...",
        'textareaLabel': "Project Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Analyze this business opportunity with focus on:
            1. Market potential and competitive landscape
            2. Financial viability and resource requirements
            3. Risk assessment and mitigation strategies
            4. Implementation roadmap
            5. Key success factors and metrics

            Provide comprehensive insights for decision-making.
        `
    },
    'negotiation': {
        'title': "Negotiation Scenario Analysis",
        'description': "Strategic analysis for negotiation preparation",
        'placeholder': "Describe the negotiation scenario, parties involved, and objectives...",
        'textareaLabel': "Negotiation Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Analyze this negotiation scenario with focus on:
            1. Stakeholder interests and positions
            2. Bargaining power analysis
            3. Value creation opportunities
            4. BATNA and reservation points
            5. Potential deal structures
            6. Negotiation strategy recommendations

            Provide strategic insights for negotiation preparation.
        `
    },
    'report': {
        'title': "Report Generation",
        'description': "Comprehensive business report generation",
        'placeholder': "Describe the topic and requirements for the report...",
        'textareaLabel': "Report Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Generate a comprehensive business report covering:
            1. Executive Summary
            2. Market/Industry Analysis
            3. Data-Driven Insights
            4. Key Findings
            5. Strategic Recommendations
            6. Implementation Plan
            7. Risk Analysis and Mitigation

            Structure the report professionally with clear sections and actionable insights.
        `
    },
    'life-coach': {
        'title': "Life Coaching",
        'description': "Personal growth and development support",
        'placeholder': "Describe your personal or professional goals...",
        'textareaLabel': "Life Coaching Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Provide life coaching support to help with:
            1. Goal setting and achievement
            2. Motivation and accountability
            3. Time and priority management
            4. Overcoming challenges
            5. Personal development

            Deliver a structured plan or summary to support your growth.
        `
    },
    'psychologist': {
        'title': "Psychological Therapy",
        'description': "Therapeutic analysis and counseling",
        'placeholder': "Describe your emotional or mental health challenges...",
        'textareaLabel': "Psychological Therapy Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Analyze the psychological needs and provide therapeutic recommendations using:
            1. Schema-Focused Therapy
            2. Sensorimotor Psychotherapy
            3. EMDR
            4. Insight-Giving Therapy
            5. Cognitive Behavioral Therapy
            6. Schema-Focused Coaching
            7. Experiential Techniques
            8. Cognitive-Behavioral-Oriented Coaching
            9. Solutions-Focused Coaching
            10. Walking Coaching
            11. Assertiveness Training
            12. Communication-Skills Training

            Deliver a comprehensive therapeutic or coaching plan.
        `
    },
    'emotion_strategy': {
        'title': "Emotion-Driven Strategy",
        'description': "Strategies leveraging emotional insights",
        'placeholder': "Describe your business or project goals and stakeholders...",
        'textareaLabel': "Emotion Strategy Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Analyze and design strategies by leveraging emotional insights to influence:
            1. Emotional Mapping
            2. Emotional Triggers
            3. Narrative Crafting
            4. Persuasion Techniques
            5. Cultural Sensitivity

            Summarize the strategies with actionable recommendations.
        `
    },
    'ethical_dilemma': {
        'title': "Ethical Dilemma Resolution",
        'description': "Ethical analysis and problem-solving",
        'placeholder': "Describe the ethical dilemma you're facing...",
        'textareaLabel': "Ethical Dilemma Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Analyze and propose solutions for the ethical dilemmas, focusing on:
            1. Ethical Frameworks
            2. Stakeholder Impact
            3. Cultural and Legal Contexts
            4. Mitigation Strategies
            5. Transparent Decision-Making

            Conclude with actionable steps and a resolution.
        `
    },
    'roleplay': {
        'title': "Roleplay Simulation",
        'description': "Skill-building and decision-making simulations",
        'placeholder': "Describe the scenario you'd like to roleplay...",
        'textareaLabel': "Roleplay Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Create a roleplay simulation to help refine skills, build empathy, or explore decision-making:
            1. Persona Creation
            2. Scenario Design
            3. Behavioral Feedback
            4. Scenario Variations

            Conclude with insights and areas for improvement.
        `
    },
    'health_councel': {
        'title': "Health & Wellness Counseling",
        'description': "Personalized health and wellness support",
        'placeholder': "Describe your health and wellness goals...",
        'textareaLabel': "Health & Wellness Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Provide personalized health and wellness counseling, addressing:
            1. Physical Health
            2. Mental Wellness
            3. Preventative Care
            4. Family Wellness

            Deliver a detailed and achievable wellness plan.
        `
    },
    'conflict_resolution': {
        'title': "Conflict Resolution",
        'description': "Mediation and dispute resolution",
        'placeholder': "Describe the conflict you'd like to resolve...",
        'textareaLabel': "Conflict Resolution Brief",
        'defaultFocusAreas': [],
        'initialPrompt': `
            Resolve the conflict by fostering understanding, collaboration, and practical solutions:
            1. Root Cause Identification
            2. Empathy and Perspective-Taking
            3. Collaborative Problem-Solving
            4. Long-Term Relationship Building

            Deliver a practical conflict resolution plan.
        `
    }
};

// Notification icons for different notification types
const notificationIcons = {
    success: `<svg class="notification-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>`,
    error: `<svg class="notification-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>`,
    warning: `<svg class="notification-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.6671.732-3L13.732 4c-.77-1.333-2.694-1.333-3.4640L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>`,
    info: `<svg class="notification-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><pathstroke-linecap="round" stroke-linejoin="round" stroke-width="2"d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0118 0z"/></svg>`
};

// -------------------------
// SocketHandler Class
// -------------------------
/**
 * SocketHandler: A robust, improved class for managing Socket.IO connections.
 * It handles connection, reconnection, and communication with the server while 
 * keeping all original functionalities intact.
 */
class SocketHandler {
    static instance = null;

    constructor(url, options = {}) {
        if (SocketHandler.instance) {
            return SocketHandler.instance;
        }

        // Default options and overrides
        this.url = url;
        this.options = {
            transports: ['websocket'],
            reconnection: true,
            reconnectionAttempts: 5,
            reconnectionDelay: 3500,
            timeout: 10000,
            ...options
        };

        this.socket = null;
        this.eventCallbacks = new Map();
        this.pendingRequests = new Map(); // Keep pending requests if needed
        this.lastSessionId = null;

        this.initialize();
        SocketHandler.instance = this;
    }

    initialize() {
        this.socket = io(this.url, this.options);

        // Core connection events
        this.socket.on('connect', () => {
            console.log('Socket connected with ID:', this.socket.id);
            const isSessionChange = this.lastSessionId && this.lastSessionId !== this.socket.id;
            if (isSessionChange) {
                console.log('Session changed from', this.lastSessionId, 'to', this.socket.id);
                this.handleSessionChange();
            }
            this.lastSessionId = this.socket.id;
            this.emitLocalEvent('connect');
            showNotification('Connected to analysis server', 'success');
        });

        this.socket.on('disconnect', (reason) => {
            console.log('Socket disconnected:', reason);
            this.emitLocalEvent('disconnect', reason);
        });

        this.socket.on('error', (error) => {
            console.error('Socket error:', error);
            this.emitLocalEvent('error', error);
            // If needed, handle ping timeout or other errors here
        });

        this.socket.on('reconnect', (attemptNumber) => {
            console.log('Socket reconnected on attempt:', attemptNumber);
            this.emitLocalEvent('reconnect', attemptNumber);
            showNotification('Reconnected to server', 'info');
        });

        // Custom server events
        this.socket.on('form_response', (data) => {
            handleFormResponse(data);
        });

        this.socket.on('analysis_progress', (data) => {
            this.handleProgressUpdate(data);
        });

        // Ping/Pong monitoring
        this.socket.io.on("ping", () => {
            console.log('Ping sent, current session:', this.socket.id);
        });

        this.socket.io.on("pong", () => {
            console.log('Pong received, current session:', this.socket.id);
        });
    }

    /**
     * Private: Called when session changes. Retries pending requests if needed.
     */
    handleSessionChange() {
        console.log('Handling session change');
        // If needed, we can retry pending requests here
        this.pendingRequests.forEach((request, id) => {
            this.retryRequest(request);
        });
        this.emitLocalEvent('sessionChange', this.socket.id);
        showNotification('Reconnected with new session', 'info');
    }

    /**
     * Handle incremental analysis progress updates.
     */
    handleProgressUpdate(data) {
        if (window.tracker) {
            if (data.stage) {
                window.tracker.updateStage(data.stage);
            }
            if (data.activity) {
                window.tracker.addActivity(data.activity.title, data.activity.description);
            }
        }
    }

    /**
     * Method to submit form data through the socket.
     * Returns a promise that resolves when the server acknowledges.
     */
    submitForm(data) {
        return new Promise((resolve, reject) => {
            // Generate a unique request ID
            const requestId = Date.now().toString() + Math.random().toString(36).substring(2);
            this.pendingRequests.set(requestId, { id: requestId, data, resolve, reject });

            // Emit the data to server
            this.socket.emit('submit_form', data, (ack) => {
                // Acknowledgment from server
                if (ack && ack.status === 'ok') {
                    this.pendingRequests.delete(requestId);
                    resolve(ack);
                } else {
                    // Server responded with error or invalid response
                    this.pendingRequests.delete(requestId);
                    reject(new Error(ack ? ack.message : 'No acknowledgment received.'));
                }
            });
        });
    }

    retryRequest(request) {
        console.log('Retrying request:', request.id);
        this.submitForm(request.data)
            .then(request.resolve)
            .catch(request.reject);
    }

    on(event, callback) {
        if (!this.eventCallbacks.has(event)) {
            this.eventCallbacks.set(event, new Set());
        }
        this.eventCallbacks.get(event).add(callback);
    }

    off(event, callback) {
        if (this.eventCallbacks.has(event)) {
            this.eventCallbacks.get(event).delete(callback);
        }
    }

    emitLocalEvent(eventName, data) {
        if (this.eventCallbacks.has(eventName)) {
            this.eventCallbacks.get(eventName).forEach(cb => cb(data));
        }
    }
}

// -------------------------
// EnhancedProgressTracker Class
// -------------------------
class EnhancedProgressTracker {
    constructor(config = {}) {
        this.config = {
            stages: [
                { title: 'Initializing', subtext: 'Setting up analysis...', duration: 35000 },
                { title: 'Processing', subtext: 'Processing your request...', duration: 26000 },
                { title: 'Generating', subtext: 'Generating insights...', duration: 16100 },
                { title: 'Finalizing', subtext: 'Preparing final results...', duration: 21500 }
            ],
            onComplete: null,
            onError: null,
            maxDuration: 9000000,
            showAIFacts: true,
            maxActivities: 50,
            updateInterval: 50,
            ...config
        };

        this.currentStage = 0;
        this.startTime = null;
        this.currentInterval = null;
        this.intervals = [];
        this.activities = [];
        this.isRunning = false;

        this.$container = $('#progressTracker');
        this.$stageCards = this.$container.find('.stage-card');
        this.$progressBars = this.$stageCards.find('.stage-progress');
        this.$activityList = $('#activityList');
        this.$totalProgress = $('#totalProgress');
        this.addStyles();
        this.bindEvents();
    }

    addStyles() {
        // Custom inline styles for transitions if needed
        // Already defined in the CSS above
    }

    bindEvents() {
        $(document).on('keydown.progressTracker', (e) => {
            if (e.key === 'Escape' && this.isRunning) {
                this.handleCancel();
            }
        });
    }

    start() {
        this.startTime = Date.now();
        this.currentStage = 0;
        this.isRunning = true;
        this.resetUI();

        this.$container.removeClass('hidden').css('display', 'flex').animate({ opacity: 1 }, 300);

        this.updateStage(0);
        this.addActivity('Analysis Started', 'Initializing analysis process...');

        this.maxDurationTimeout = setTimeout(() => {
            if (this.isRunning && this.currentStage < this.config.stages.length - 1) {
                this.handleTimeout();
            }
        }, this.config.maxDuration);
    }

    resetUI() {
        this.$stageCards.removeClass('completed current');
        this.$progressBars.css('width', '0%');
        this.$activityList.empty();
        this.$totalProgress.text('0%');
        this.activities = [];

        this.intervals.forEach(interval => clearInterval(interval));
        this.intervals = [];

        if (this.maxDurationTimeout) {
            clearTimeout(this.maxDurationTimeout);
            this.maxDurationTimeout = null;
        }
    }

    updateStage(stageIndex) {
        if (!this.config.stages[stageIndex]) return;

        this.$stageCards.each((index, card) => {
            const $card = $(card);
            const $icon = $card.find('.w-8');
            const $progressBar = $card.find('.stage-progress');
            const $statusBadge = $card.find('.rounded-full');

            if (index < stageIndex) {
                $card.addClass('bg-green-50 border-green-200').removeClass('bg-white');
                $icon.removeClass('bg-gray-100').addClass('bg-green-100');
                $icon.find('svg').removeClass('text-gray-400').addClass('text-green-600');
                $progressBar.css('width', '100%').addClass('bg-green-500').removeClass('bg-blue-600 bg-gray-300');
                $statusBadge.addClass('bg-green-50 text-green-600').removeClass('bg-gray-50 text-gray-600');
            } else if (index === stageIndex) {
                $card.addClass('bg-blue-50 border-blue-200').removeClass('bg-white bg-green-50 border-green-200');
                $icon.removeClass('bg-gray-100 bg-green-100').addClass('bg-blue-100');
                $icon.find('svg').removeClass('text-gray-400 text-green-600').addClass('text-blue-600');
                $progressBar.removeClass('bg-gray-300 bg-green-500').addClass('bg-blue-600');
                $statusBadge.addClass('bg-blue-50 text-blue-600').removeClass('bg-gray-50 text-gray-600 bg-green-50 text-green-600');
                this.startStageProgress(this.config.stages[index].duration, $progressBar);
            } else {
                $card.removeClass('bg-green-50 bg-blue-50 border-green-200 border-blue-200').addClass('bg-white');
                $icon.removeClass('bg-green-100 bg-blue-100').addClass('bg-gray-100');
                $icon.find('svg').removeClass('text-green-600 text-blue-600').addClass('text-gray-400');
                $progressBar.css('width', '0%').removeClass('bg-green-500 bg-blue-600').addClass('bg-gray-300');
                $statusBadge.removeClass('bg-green-50 bg-blue-50 text-green-600 text-blue-600').addClass('bg-gray-50 text-gray-600');
            }
        });

        if (stageIndex > 0) {
            const previousCard = this.$stageCards.eq(stageIndex - 1);
            previousCard[0].scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }

        this.addActivity(
            this.config.stages[stageIndex].title,
            this.config.stages[stageIndex].subtext
        );
    }

    startStageProgress(duration, $progressBar) {
        if (this.currentInterval) {
            clearInterval(this.currentInterval);
        }

        const startTime = Date.now();

        this.currentInterval = setInterval(() => {
            if (!this.isRunning) return;
            const elapsed = Date.now() - startTime;
            const progress = Math.min((elapsed / duration) * 100, 100);

            $progressBar.css('width', `${progress}%`);

            const totalProgress = ((this.currentStage * 100 + progress) /
                (this.config.stages.length * 100) * 100).toFixed(0);
            this.$totalProgress.text(`${totalProgress}%`);

            if (progress >= 100) {
                clearInterval(this.currentInterval);
                if (this.currentStage < this.config.stages.length - 1) {
                    const $currentCard = this.$stageCards.eq(this.currentStage);
                    $currentCard.removeClass('bg-blue-50 border-blue-200').addClass('bg-green-50 border-green-200');
                    $currentCard.find('.w-8').removeClass('bg-blue-100').addClass('bg-green-100');
                    $currentCard.find('.w-8 svg').removeClass('text-blue-600').addClass('text-green-600');

                    this.currentStage++;
                    setTimeout(() => {
                        this.updateStage(this.currentStage);
                    }, 300);
                } else {
                    // all stages completed
                    // call complete once the final stage hits 100%
                }
            }
        }, this.config.updateInterval);

        this.intervals.push(this.currentInterval);
    }

    addActivity(title, description) {
        try {
            const timestamp = new Date().toLocaleTimeString();
            const activityHtml = `
					<div class="activity-feed-item bg-white rounded-lg shadow-sm">
						<div class="flex items-center space-x-3">
							<span class="text-sm text-gray-500">${timestamp}</span>
							<div class="w-2 h-2 bg-blue-500 rounded-full"></div>
							<div class="flex-1">
								<p class="text-sm font-medium text-gray-700">${title}</p>
								<p class="text-xs text-gray-500 mt-1">${description}</p>
							</div>
						</div>
					</div>`;

            const $newActivity = $(activityHtml).hide();
            this.$activityList.prepend($newActivity);
            $newActivity.slideDown(300);

            console.log(`[Activity Added]: ${title} - ${description}`);
            this.$activityList.stop().animate({ scrollTop: 0 }, 300);

            const $activities = this.$activityList.children();
            if ($activities.length > this.config.maxActivities) {
                $activities.last().slideUp(300, function () {
                    $(this).remove();
                    console.log(`[Activity Removed]: Old activity removed`);
                });
            }
        } catch (error) {
            console.error(`[Activity Error]: Failed to add activity. ${error.message}`);
        }
    }

    complete() {
        try {
            const totalTime = ((Date.now() - this.startTime) / 1000).toFixed(1);
            this.addActivity('Analysis Complete', `Completed in ${totalTime} seconds`);
            console.log(`[Progress Complete]: ${totalTime} seconds.`);
            this.cleanup();
            if (this.config.onComplete) {
                this.config.onComplete(totalTime);
            }
            setTimeout(() => {
                this.hide();
            }, 1500);
        } catch (error) {
            console.error(`[Complete Error]: ${error.message}`);
            this.handleError(error);
        }
    }

    cleanup() {
        this.isRunning = false;
        this.intervals.forEach(interval => clearInterval(interval));
        this.intervals = [];
        if (this.maxDurationTimeout) {
            clearTimeout(this.maxDurationTimeout);
            this.maxDurationTimeout = null;
        }
        $(document).off('keydown.progressTracker');
    }

    hide() {
        try {
            this.$container.animate({ opacity: 0 }, 300).promise().done(() => {
                this.$container.addClass('hidden').css('display', 'none');
                $('body').css('overflow', 'auto');
                this.resetUI();
                $('.progress-overlay').remove();
            });
        } catch (error) {
            console.error(`[Hide Error]: ${error.message}`);
        }
    }

    handleError(error) {
        try {
            this.addActivity('Error Occurred', error.message);
            console.error(`[Error]: ${error.message}`);
            this.cleanup();
            if (this.config.onError) {
                this.config.onError(error);
            }
            setTimeout(() => {
                this.hide();
            }, 1500);
        } catch (secondaryError) {
            console.error(`[Secondary Error]: ${secondaryError.message}`);
        }
    }

    handleTimeout() {
        try {
            this.addActivity('Process Timeout', 'Analysis exceeded maximum duration');
            console.warn('[Timeout]: Process exceeded maximum duration.');
            this.cleanup();
            this.complete();
        } catch (error) {
            console.error(`[Timeout Error]: ${error.message}`);
        }
    }

    handleCancel() {
        try {
            this.addActivity('Process Cancelled', 'Analysis cancelled by user');
            console.log('[Cancellation]: Process cancelled by user.');
            this.cleanup();
            this.hide();
        } catch (error) {
            console.error(`[Cancel Error]: ${error.message}`);
        }
    }
}

// -------------------------
// Global Utility Functions
// -------------------------
window.showNotification = (message, type = 'info') => {
    const container = $('#notification-container');
    if (!container.length) return;

    const notification = $(`
        <div class="notification ${type}">
            ${notificationIcons[type] || notificationIcons.info}
            <span>${message}</span>
        </div>
    `);

    container.append(notification);
    setTimeout(() => {
        notification.addClass('hiding');
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);

    notification.on('click', () => {
        notification.addClass('hiding');
        setTimeout(() => {
            notification.remove();
        }, 300);
    });
};

// -------------------------
// Form Response Handling
// -------------------------
function handleFormResponse(response) {
    if (!response || typeof response.status === 'undefined') {
        showNotification('Invalid response format received', 'error');
        return;
    }

    let resultContainer = document.getElementById('results');
    if (!resultContainer) {
        resultContainer = document.createElement('div');
        resultContainer.id = 'results';
        document.querySelector('.container').appendChild(resultContainer);
    }

    switch (response.status) {
        case 'received':
            showNotification('Analysis request received', 'info');
            tracker.start();
            break;
        case 'error':
            showNotification(`Error: ${response.message}`, 'error');
            tracker.handleError(new Error(response.message));
            tracker.cleanup();
            resultContainer.innerHTML = `<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">${response.result || response.message}</div>`;
            break;
        case 'processing':
            showNotification('Processing analysis...', 'info');
            tracker.addActivity('Processing', response.message || 'Data processing ongoing...');
            break;
        case 'partial':
            showNotification('Partial results received', 'info');
            if (response.result) {
                resultContainer.innerHTML = response.result;
            }
            break;
        case 'success':
            showNotification('Analysis completed successfully', 'success');
            tracker.complete();
            tracker.cleanup();
            if (response.result) {
                resultContainer.innerHTML = response.result;
                resultContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
                resultContainer.classList.add('animate-fade-in');
            }
            break;
        default:
            showNotification('Unknown response status', 'warning');
    }
}

// -------------------------
// Initialize Socket and Tracker
// -------------------------
$(document).ready(function() {
    $.getJSON('/api/socket-url', function(data) {
            const socketHandler = new SocketHandler(data.socket_url, {
                reconnectionAttempts: 5,
                reconnectionDelay: 3500,
                pingTimeout: 10000
            });
            window.socketHandler = socketHandler;
        });

    // Initialize EnhancedProgressTracker
    window.tracker = new EnhancedProgressTracker();

    // Restore selected agents if stored
    restoreSelectedAgents();

    // Initialize UI Handlers
    initializeUIHandlers();
    initializeAIFactsRotation();
    filterAndSortAgents();

    $('#initialPreloader').fadeOut(1500);

    // Load saved settings if any
    const savedSettings = JSON.parse(sessionStorage.getItem('analyzerSettings'));
    if (savedSettings) {
        $('select[name="model"]').val(savedSettings.model);
        $('input[name="temperature"]').val(savedSettings.temperature);
        $('input[name="max_round"]').val(savedSettings.maxRound);
        $('#includeCitations').prop('checked', savedSettings.include_citations);
        $('#librarianEnabled').prop('checked', savedSettings.librarian_enabled);
        updateTemperatureValue(savedSettings.temperature);
    }

    // Scroll behavior for coffee-support button
    const coffeeButton = $('#coffee-support');
    let lastScrollY = window.scrollY;
    let ticking = false;

    $(window).on('scroll', () => {
        lastScrollY = window.scrollY;
        if (!ticking) {
            window.requestAnimationFrame(() => {
                if (lastScrollY > 100) {
                    coffeeButton.addClass('scrolled');
                } else {
                    coffeeButton.removeClass('scrolled');
                }
                ticking = false;
            });
            ticking = true;
        }
    });
});

// -------------------------
// UI and Event Handling
// -------------------------
function initializeUIHandlers() {
    // Agent card selection
    $('#grid-agents').on('click', '.agent-card', function(e) {
        if (!$(e.target).closest('.version-selector').length) {
            const $checkbox = $(this).find('input[type="checkbox"]');
            $checkbox.prop('checked', !$checkbox.prop('checked'));
            $(this).toggleClass('selected');
            saveSelectedAgents();
        }
    });

    // Version selection
    $('#grid-agents').on('click', '.version-option', function(e) {
        e.stopPropagation();
        const selectedVersion = $(this).data('version');
        const $agentCard = $(this).closest('.agent-card');
        const agentName = $agentCard.data('agent-id');

        const $button = $(this).closest('.version-dropdown').siblings('.version-button');
        $button.find('span').text(`v${selectedVersion}`);

        const $checkbox = $agentCard.find('input[type="checkbox"]');
        $checkbox.val(`${agentName}|${selectedVersion}`);

        if ($checkbox.is(':checked')) {
            $checkbox.val(`${agentName}|${selectedVersion}`);
        }

        $(this).siblings().removeClass('bg-blue-50');
        $(this).addClass('bg-blue-50');

        const isChecked = $checkbox.prop('checked');
        $agentCard.toggleClass('selected', isChecked);

        $(this).closest('.version-dropdown').removeClass('show');

        saveSelectedAgents();
    });

    // Toggle version dropdown
    $('#grid-agents').on('click', '.version-button', function(e) {
        e.stopPropagation();
        $(this).siblings('.version-dropdown').toggleClass('show');
    });

    $(document).on('click', function(e) {
        if (!$(e.target).closest('.version-selector').length) {
            $('.version-dropdown').removeClass('show');
        }
    });

    // Tag input handling
    $('#addFocusArea').on('click', function(e) {
        e.preventDefault();
        addFocusAreaTag();
    });

    $('#focusAreaInput').on('keydown', function(e) {
        if (e.which === 13) {
            e.preventDefault();
            addFocusAreaTag();
        }
    });

    $('#focusAreaTags').on('click', '.remove-tag', function() {
        $(this).closest('.focus-area-tag').remove();
        saveSelectedAgents();
    });

    // Word counter
    initializeWordCounter();

    // Temperature slider
    $('input[name="temperature"]').on('input', function() {
        $('#temperatureValue').text(parseFloat($(this).val()).toFixed(1));
    });

    // Form submission
    $('#analysisForm').on('submit', function(e) {
        e.preventDefault();
        if ($('input[name="agents"]:checked').length === 0) {
            showNotification('Please select at least one AI agent.', 'error');
            return false;
        }

        tracker.start();

        const mode = this.dataset.mode || 'project';
        const formData = $(this).serializeArray();
        const settings = {
            temperature: parseFloat($('input[name="temperature"]').val()) || 0.7,
            max_round: parseInt($('input[name="max_round"]').val()) || 10,
            web_search_enabled: $('#webSearch').is(':checked'),
            financial_api_enabled: $('#financialApi').is(':checked'),
            include_citations: $('#includeCitations').is(':checked'),
            librarian_enabled: $('#librarianEnabled').is(':checked')
        };

        formData.push(
            { name: 'initial_prompt', value: modeConfigs[mode].initialPrompt },
            { name: 'focus_areas', value: $('#focusAreaTags .focus-area-tag').map(function() {
                return $(this).data('tag');
            }).get().join(',') },
            { name: 'agents', value: $('input[name="agents"]:checked').map(function() {
                return $(this).val();
            }).get().join(',') },
            ...Object.entries(settings).map(([key, value]) => ({
                name: key,
                value: value
            }))
        );

        const formObject = Object.fromEntries(formData.map(item => [item.name, item.value]));
        console.log('Sending form data:', formObject);

        window.socketHandler.submitForm(formObject)
            .then(ack => {
                console.log('Server acknowledged form submission:', ack);
            })
            .catch(error => {
                console.error('Error submitting form:', error);
                tracker.handleError(error);
                showNotification('Error submitting form: ' + error.message, 'error');
            });

        return false;
    });
}

function initializeWordCounter() {
    let wordCountTimeout;
    $('#project_brief').on('input', function() {
        clearTimeout(wordCountTimeout);
        wordCountTimeout = setTimeout(() => {
            const words = this.value.trim().split(/\s+/).filter(word => word.length > 0).length;
            $('#wordCount').text(words);
            const $counter = $('#wordCount').parent();
            $counter.removeClass('warning error');
            if (words > 500) {
                $counter.addClass('error');
            } else if (words > 400) {
                $counter.addClass('warning');
            }
        }, 200);
    });
}

function addFocusAreaTag() {
    const inputValue = $('#focusAreaInput').val().trim();
    if (inputValue !== '') {
        const existingTag = $(`#focusAreaTags .focus-area-tag[data-tag="${inputValue}"]`);
        if (existingTag.length === 0) {
            const tagElement = `
                <span class="inline-block bg-blue-100 text-blue-800 rounded-full px-3 py-1 text-sm font-semibold mr-2 mb-2 focus-area-tag" data-tag="${inputValue}">
                    ${inputValue}
                    <button type="button" class="ml-1 text-blue-800 hover:text-blue-600 focus:outline-none remove-tag">&times;</button>
                </span>
            `;
            $('#focusAreaTags').append(tagElement);
            $('#focusAreaInput').val('').focus();
            saveSelectedAgents();
        } else {
            existingTag.addClass('highlight');
            setTimeout(function() {
                existingTag.removeClass('highlight');
            }, 1000);
            $('#focusAreaInput').val('').focus();
        }
    }
}

function updateTemperatureValue(value) {
    $('#temperatureValue').text(parseFloat(value).toFixed(1));
}

function restoreSelectedAgents() {
    const selectedAgents = JSON.parse(sessionStorage.getItem('selectedAgents')) || [];
    selectedAgents.forEach(agent => {
        const [name, version] = agent.split('|');
        const $agentCard = $(`.agent-card[data-agent-id="${name}"]`);
        $agentCard.addClass('selected');
        const $checkbox = $agentCard.find('input[type="checkbox"]');
        $checkbox.prop('checked', true).val(`${name}|${version}`);
        const $versionButton = $agentCard.find('.version-button span');
        $versionButton.text(`v${version}`);
    });
}

function saveSelectedAgents() {
    const selectedAgents = [];
    $('input[name="agents"]:checked').each(function() {
        selectedAgents.push($(this).val());
    });
    sessionStorage.setItem('selectedAgents', JSON.stringify(selectedAgents));
}

function filterAndSortAgents() {
    const $grid = $('#grid-agents');
    const filterText = $('#agentFilter').val().toLowerCase();
    const [sortKey, sortDir] = $('#agentSort').val().split('-');

    if (!$grid.data('originalCards')) {
        $grid.data('originalCards', $grid.children('.agent-card').toArray());
    }

    const cards = [...$grid.data('originalCards')];
    $(cards).each(function() {
        const $card = $(this);
        if (!$card.hasClass('transition-all')) {
            $card.addClass('transition-all duration-300 transform');
        }
    });

    $grid.children('.agent-card').css({
        'opacity': '0',
        'transform': 'scale(0.95)'
    });

    setTimeout(() => {
        $grid.children('.agent-card, #emptyState').remove();
        const $loader = $(`
            <div id="gridLoader" class="col-span-full flex justify-center items-center py-8">
                <div class="w-8 h-8 rounded-full border-2 border-blue-600 border-t-transparent animate-spin"></div>
            </div>
        `);
        $grid.append($loader);

        setTimeout(() => {
            cards.sort((a, b) => {
                const $a = $(a);
                const $b = $(b);

                let aVal = sortKey === 'name' ?
                    $a.data('agent-id').toLowerCase() :
                    parseFloat($a.find('.version-button span').text().replace('v', ''));

                let bVal = sortKey === 'name' ?
                    $b.data('agent-id').toLowerCase() :
                    parseFloat($b.find('.version-button span').text().replace('v', ''));

                return (sortDir === 'asc' ? 1 : -1) * (aVal > bVal ? 1 : -1);
            });

            const visibleCards = cards.filter(card => {
                const $card = $(card);
                const text = [
                    $card.data('agent-id'),
                    $card.find('.agent-info p').text(),
                    $card.find('.bg-blue-50.text-blue-600').text()
                ].join(' ').toLowerCase();
                return text.includes(filterText);
            });

            $('#gridLoader').remove();

            if (visibleCards.length === 0) {
                const $emptyState = $(`
                    <div id="emptyState" class="col-span-full p-8 text-center text-gray-500 opacity-0 transform translate-y-4">
                        No agents match your search criteria
                    </div>
                `);
                $grid.append($emptyState);
                requestAnimationFrame(() => {
                    $emptyState.css({
                        'transition': 'all 300ms ease-out',
                        'opacity': '1',
                        'transform': 'translateY(0)'
                    });
                });
            } else {
                $(visibleCards).css({
                    'opacity': '0',
                    'transform': 'scale(0.95)'
                }).appendTo($grid);

                visibleCards.forEach((card, index) => {
                    setTimeout(() => {
                        $(card).css({
                            'opacity': '1',
                            'transform': 'scale(1)'
                        });
                    }, index * 50);
                });
            }
        }, 300);
    }, 300);
}

$('#agentFilter').on('input', _.debounce(filterAndSortAgents, 300));
$('#agentSort').on('change', filterAndSortAgents);

function initializeAIFactsRotation() {
    const facts = [
        "AI analyzing patterns in your dataset...",
        "Processing market insights using advanced algorithms...",
        "Applying machine learning to identify trends...",
        "Cross-referencing industry benchmarks...",
        "Generating strategic recommendations...",
        "Evaluating competitive landscape...",
        "Optimizing analysis parameters..."
    ];

    let currentIndex = 0;
    const $fact = $('.fact');

    setInterval(() => {
        $fact.fadeOut(300, function() {
            $(this).text(facts[currentIndex]).fadeIn(300);
            currentIndex = (currentIndex + 1) % facts.length;
        });
    }, 8000);
}

// Update analysis mode UI
$(document).on('change', '#analysisMode', updateAnalysisMode);
function updateAnalysisMode() {
    const selectedMode = document.getElementById('analysisMode').value;
    const config = modeConfigs[selectedMode];
    document.querySelector('.header-container h1').textContent = config.title;
    const textarea = document.getElementById('project_brief');
    textarea.placeholder = config.placeholder;

    const focusAreaTags = document.getElementById('focusAreaTags');
    focusAreaTags.innerHTML = '';

    config.defaultFocusAreas.forEach(area => {
        const tagElement = `
            <span class="inline-block bg-blue-100 text-blue-800 rounded-full px-3 py-1 text-sm font-semibold mr-2 mb-2 focus-area-tag" data-tag="${area}">
                ${area}
                <button type="button" class="ml-1 text-blue-800 hover:text-blue-600 focus:outline-none remove-tag">&times;</button>
            </span>
        `;
        focusAreaTags.insertAdjacentHTML('beforeend', tagElement);
    });

    document.getElementById('analysisForm').dataset.mode = selectedMode;
    document.getElementById('analysisForm').dataset.initialPrompt = config.initialPrompt;
    const briefDescription = document.querySelector('.brief-description');
    if (briefDescription) {
        briefDescription.textContent = config.description;
    }
    document.getElementById('analysis_mode_input').value = selectedMode;
}

// Settings overlay functions
window.showOverlay = function(overlayId) {
    const overlay = $(`#${overlayId}`);
    if (!overlay.length) return;
    overlay.removeClass('hidden').addClass('flex');
    $('.container').addClass('blur-sm');
    setTimeout(() => {
        const content = overlay.find('.transform');
        content.removeClass('scale-95 opacity-0').addClass('scale-100 opacity-100');
    }, 10);
    $('body').css('overflow', 'hidden');
    $(document).on('keydown.overlay', window.handleEscapeKey);
    overlay.on('click.overlay', window.handleOutsideClick);
};

window.hideOverlay = function(overlayId) {
    const overlay = $(`#${overlayId}`);
    if (!overlay.length) return;
    const content = overlay.find('.transform');
    $('.container').removeClass('blur-sm');
    content.removeClass('scale-100 opacity-100').addClass('scale-95 opacity-0');
    setTimeout(() => {
        overlay.removeClass('flex').addClass('hidden');
        $('body').css('overflow', 'auto');
    }, 300);
    $(document).off('keydown.overlay', window.handleEscapeKey);
    overlay.off('click.overlay', window.handleOutsideClick);
};

window.handleEscapeKey = function(e) {
    if (e.key === 'Escape') {
        const visibleOverlay = $('.fixed:not(.hidden)');
        if (visibleOverlay.length) {
            window.hideOverlay(visibleOverlay.attr('id'));
        }
    }
};

window.handleOutsideClick = function(e) {
    const target = $(e.target);
    if (target.hasClass('fixed')) {
        window.hideOverlay(target.attr('id'));
    }
};

window.toggleHelp = function() {
    const helpOverlay = $('#helpOverlay');
    if (helpOverlay.hasClass('hidden')) {
        window.showOverlay('helpOverlay');
    } else {
        window.hideOverlay('helpOverlay');
    }
};

window.toggleSettings = function() {
    const settingsOverlay = $('#settingsOverlay');
    if (settingsOverlay.hasClass('hidden')) {
        window.showOverlay('settingsOverlay');
    } else {
        window.hideOverlay('settingsOverlay');
    }
};

function openWorkflowBuilder() {
    event.stopPropagation(); 
    const modal = document.getElementById('workflowBuilderModal');
    const content = document.getElementById('workflowContent');

    // Clear existing content and insert an iframe
    content.innerHTML = `
        <iframe src="/static/workflow.html" class="w-full h-full border-0"></iframe>
    `;

    modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
}

function closeWorkflowBuilder() {
    event.preventDefault(); 
    event.stopPropagation();

    const modal = document.getElementById('workflowBuilderModal');
    modal.classList.add('hidden');
    document.body.style.overflow = '';
    
    const content = document.getElementById('workflowContent');
    content.innerHTML = ''; // Clear the iframe or any other content
}

function initializeWorkflow() {
    const socket = window.socketHandler?.socket;
    if (!socket) {
        console.error('Socket connection not available');
        return;
    }

    setupWorkflowEvents();

    socket.emit('init_workflow', {}, response => {
        if (response.status === 'success') {
            loadWorkflowState(response.data);
        }
    });
}

function setupWorkflowEvents() {
    const canvas = document.getElementById('workflow-canvas');
    if (!canvas) return;

    let isPanning = false;
    let startPoint = { x: 0, y: 0 };
    let scrollPosition = { x: 0, y: 0 };

    canvas.addEventListener('mousedown', e => {
        if (e.button === 1 || (e.button === 0 && e.altKey)) {
            isPanning = true;
            startPoint = { x: e.pageX, y: e.pageY };
            scrollPosition = { x: canvas.scrollLeft, y: canvas.scrollTop };
            canvas.style.cursor = 'grabbing';
        }
    });

    document.addEventListener('mousemove', e => {
        if (!isPanning) return;
        const dx = e.pageX - startPoint.x;
        const dy = e.pageY - startPoint.y;
        canvas.scrollLeft = scrollPosition.x - dx;
        canvas.scrollTop = scrollPosition.y - dy;
    });

    document.addEventListener('mouseup', () => {
        isPanning = false;
        canvas.style.cursor = '';
    });

    canvas.addEventListener('wheel', e => {
        if (e.ctrlKey) {
            e.preventDefault();
            const scale = parseFloat(canvas.style.getPropertyValue('--scale') || '1');
            const delta = e.deltaY > 0 ? 0.9 : 1.1;
            const newScale = Math.min(Math.max(scale * delta, 0.1), 5);
            canvas.style.setProperty('--scale', newScale);
        }
    });
}

function loadWorkflowState(data) {
    if (!data) return;
    const { nodes, connections } = data;
    nodes?.forEach(node => {
        createNode(node);
    });
    connections?.forEach(conn => {
        createConnection(conn);
    });
}

function createNode(nodeData) {
    const nodesContainer = document.getElementById('nodes-container');
    if (!nodesContainer) return;

    const node = document.createElement('div');
    node.className = 'absolute bg-white rounded-lg shadow-lg p-4 cursor-move';
    node.id = nodeData.id;
    node.style.left = nodeData.position.x + 'px';
    node.style.top = nodeData.position.y + 'px';

    node.innerHTML = `
        <div class="text-sm font-medium">${nodeData.type}</div>
        <div class="text-xs text-gray-500">${nodeData.name || ''}</div>
    `;

    makeNodeDraggable(node);
    nodesContainer.appendChild(node);
}

function makeNodeDraggable(node) {
    let isDragging = false;
    let startPos = { x: 0, y: 0 };

    node.addEventListener('mousedown', e => {
        if (e.button !== 0) return;
        isDragging = true;
        startPos = { x: e.clientX - node.offsetLeft, y: e.clientY - node.offsetTop };
        node.style.zIndex = '1000';
    });

    document.addEventListener('mousemove', e => {
        if (!isDragging) return;
        const x = e.clientX - startPos.x;
        const y = e.clientY - startPos.y;
        node.style.left = x + 'px';
        node.style.top = y + 'px';
        updateConnections(node.id, { x, y });
    });

    document.addEventListener('mouseup', () => {
        if (!isDragging) return;
        isDragging = false;
        node.style.zIndex = '';
        const socket = window.socketHandler?.socket;
        if (socket) {
            socket.emit('update_node_position', {
                nodeId: node.id,
                position: {
                    x: parseInt(node.style.left),
                    y: parseInt(node.style.top)
                }
            });
        }
    });
}

function createConnection(connData) {
    const svg = document.getElementById('connections-layer');
    if (!svg) return;
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.id = connData.id;
    path.setAttribute('stroke', '#3B82F6');
    path.setAttribute('stroke-width', '2');
    path.setAttribute('fill', 'none');
    updateConnectionPath(path, connData.source, connData.target);
    svg.appendChild(path);
}

function updateConnections(nodeId, position) {
    const svg = document.getElementById('connections-layer');
    if (!svg) return;
    svg.querySelectorAll('path').forEach(path => {
        const sourceId = path.getAttribute('data-source');
        const targetId = path.getAttribute('data-target');
        if (sourceId === nodeId || targetId === nodeId) {
            updateConnectionPath(path, sourceId, targetId);
        }
    });
}

function updateConnectionPath(path, sourceId, targetId) {
    const sourceNode = document.getElementById(sourceId);
    const targetNode = document.getElementById(targetId);
    if (!sourceNode || !targetNode) return;

    const sourceX = sourceNode.offsetLeft + sourceNode.offsetWidth;
    const sourceY = sourceNode.offsetTop + sourceNode.offsetHeight / 2;
    const targetX = targetNode.offsetLeft;
    const targetY = targetNode.offsetTop + targetNode.offsetHeight / 2;

    const controlPoint1X = sourceX + Math.min(100, (targetX - sourceX) / 2);
    const controlPoint2X = targetX - Math.min(100, (targetX - sourceX) / 2);

    path.setAttribute('d', `M ${sourceX} ${sourceY} C ${controlPoint1X} ${sourceY}, ${controlPoint2X} ${targetY}, ${targetX} ${targetY}`);
    path.setAttribute('data-source', sourceId);
    path.setAttribute('data-target', targetId);
}

if (window.socketHandler) {
    const socket = window.socketHandler.socket;
    socket.on('workflow_update', data => {
        if (data.type === 'node_moved') {
            const node = document.getElementById(data.nodeId);
            if (node) {
                node.style.left = data.position.x + 'px';
                node.style.top = data.position.y + 'px';
                updateConnections(data.nodeId, data.position);
            }
        }
    });
}

function downloadHTML(url, filename) {
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}
</script>



</body>
</html>
"""
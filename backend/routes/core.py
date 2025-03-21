from pydoc import text
from core import *
from backend.app import *
from agents.agent_factory import AgentFactory
from database.connection import get_pool_status
from database.settings_manager import UnifiedSettings
from templates.tools.html_template import *
from services.business_analyzer import BusinessAnalyzer
from services.webscraper import WebScraper
from services.utils.textmanipulation import *
import logging
logger = logging.getLogger(__name__)

@app.route('/', methods=['GET'])
@login_required
def index():
    """Render initial page - handles GET requests only now"""
    logger = logging.getLogger(__name__)
    logger.info(f"GET request received at {datetime.now().isoformat()}")

    try:
        # Load and organize agents using AgentFactory
        agents = AgentFactory.load_and_validate_agents()
        agents_dict = defaultdict(list)
        for agent in agents:
            agents_dict[agent['name']].append(agent)
            
        # Sort versions for each agent
        for agent_list in agents_dict.values():
            agent_list.sort(key=lambda x: float(str(x['version'])), reverse=True)
        
        # Get client-specific settings
        client_ip = request.remote_addr
        client_settings = config.get_client_settings(client_ip)
        
        # Prepare initial state
        analysis_state = {
            'is_test_mode': request.args.get('test', 'false').lower() == 'true',
            'stages': [
                {
                    "title": "Initializing",
                    "subtext": "Preparing analysis environment...",
                    "duration": 13000,
                    "critical": True
                },
                {
                    "title": "Processing",
                    "subtext": "Analyzing project requirements...",
                    "duration": 14000,
                    "critical": True
                },
                {
                    "title": "Generating",
                    "subtext": "Synthesizing expert insights...",
                    "duration": 14500,
                    "critical": True
                },
                {
                    "title": "Finalizing",
                    "subtext": "Compiling comprehensive results...",
                    "duration": 12500,
                    "critical": False
                }
            ]
        }
        
        # Prepare form data
        form_data = {
            'project_brief': '',
            'model': config.MODEL,
            'temperature': client_settings.get('temperature', config.TEMPERATURE),
            'max_round': min(
                client_settings.get('max_round', config.MAX_ROUND),
                config.MAX_ROUND
            ),
            'selected_agents': [],
            'mode': 'project',
            'librarian_enabled': client_settings.get('librarian_enabled', config.LIBRARIAN_ENABLED),
            'web_search_enabled': client_settings.get('web_search_enabled', config.WEB_SEARCH_ENABLED),
            'include_citations': client_settings.get('include_citations', config.INCLUDE_CITATIONS)
        }
        
        return render_template_string(
            HTML_TEMPLATE,
            agents_dict=agents_dict,
            stages=analysis_state['stages'],
            result=None,
            is_test_mode=analysis_state['is_test_mode'],
            form_data=form_data,
            max_round_limit=config.MAX_ROUND,
            client_settings=client_settings
        )
        
    except Exception as e:
        logger.error(f"Error preparing index page: {str(e)}")
        error_html = (
            '<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">'
            f'Error preparing analysis interface: {str(e)}'
            '</div>'
        )
        return render_template_string(
            HTML_TEMPLATE,
            agents_dict={},
            stages=[],
            result=Markup(error_html),
            is_test_mode=False,
            form_data={},
            max_round_limit=config.MAX_ROUND,
            client_settings={}
        )
      
@app.route('/feedback', methods=['POST'])
@login_required
def handle_feedback():
    """
    Handle user feedback by reengaging the analysis agents in discussion.
    Uses the existing BusinessAnalyzer instance to process feedback and generate new insights.
    """
    try:
        feedback = request.json.get('feedback')
        if not feedback:
            return jsonify({
                'status': 'error',
                'result': 'No feedback provided'
            })

        # Initialize analyzer with existing configuration
        analyzer = BusinessAnalyzer(Config())
        
        # Enhanced feedback processing
        if not analyzer.last_groupchat or not analyzer.last_manager:
            return jsonify({
                'status': 'error',
                'result': 'No active analysis session found. Please start a new analysis.'
            })

        # Configure user proxy for active participation
        analyzer.enhance_user_proxy_participation()
        
        # Create feedback message with clear directive
        feedback_message = {
            'role': 'user',
            'content': f"""New feedback received. Please analyze this additional context and provide updated insights:

{feedback}

Focus on:
1. How this new information affects previous conclusions
2. Any new opportunities or risks identified
3. Updated recommendations based on this feedback"""
        }

        # Add feedback to group chat and get response
        analyzer.last_groupchat.messages.append(feedback_message)
        
        # Trigger new discussion round
        analyzer.user_proxy.initiate_chat(
            analyzer.last_manager,
            message=feedback_message['content']
        )

        # Format new responses and add executive summary
        new_insights = analyzer._generate_key_insights()
        new_responses = analyzer._format_agent_responses(
            analyzer.last_groupchat.messages[len(analyzer.last_groupchat.messages) // 2:]  # Only format new messages
        )

        response_html = f"""
        <div class="space-y-6 animate-fade-in">
            <div class="bg-blue-50 rounded-lg p-6 mb-6">
                <h3 class="text-xl font-semibold text-gray-800 mb-4">Updated Executive Summary</h3>
                <div class="prose prose-lg max-w-none text-gray-700">
                    {new_insights}
                </div>
            </div>
            <div class="space-y-4">
                <h3 class="text-xl font-semibold text-gray-800">Agent Responses to Feedback</h3>
                {new_responses}
            </div>
        </div>
        """

        return jsonify({
            'status': 'success',
            'result': response_html
        })

    except Exception as e:
        error_message = f"Error processing feedback: {str(e)}"
        logging.error(error_message)
        return jsonify({
            'status': 'error',
            'result': f'<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">{error_message}</div>'
        })

@app.route('/get_source', methods=['POST'])
@login_required
def get_source():
    """Handle retrieval of source content for citations."""
    try:
        data = request.get_json()
        file_id = data.get('file_id')
        
        if not file_id:
            return jsonify({
                'status': 'error',
                'message': 'No file ID provided'
            }), 400

        # Initialize OpenAI client using existing config
        config = Config()
        openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
        
        # Retrieve file content
        try:
            file_content = openai_client.files.retrieve_content(file_id)
            
            # Process the content (you might want to extract relevant sections)
            processed_content = markdown_to_html(file_content)
            
            return jsonify({
                'status': 'success',
                'content': processed_content
            })
            
        except Exception as e:
            logging.error(f"Error retrieving file content: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'Error retrieving source content'
            }), 500
            
    except Exception as e:
        logging.error(f"Error in get_source route: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500

@app.route('/monitor')
@login_required
def monitor():
    from templates.tools.monitoring_template import MONITORING_TEMPLATE

    """Monitoring dashboard view using existing functionality"""
    # Get agent data using existing AgentFactory
    agents = AgentFactory.load_and_validate_agents()
    
    # Get list of log files from logs directory
    logs_dir = 'logs'
    log_files = []
    if os.path.exists(logs_dir):
        for file in sorted(os.listdir(logs_dir), key=lambda x: os.path.getmtime(os.path.join(logs_dir, x)), reverse=True):
            if file.endswith('.txt'):
                file_path = os.path.join(logs_dir, file)
                # Get file stats
                stats = os.stat(file_path)
                log_files.append({
                    'name': file,
                    'path': file_path,
                    'timestamp': datetime.fromtimestamp(stats.st_mtime),
                    'size': stats.st_size
                })

    # Load the most recent logs for the counter
    recent_logs_count = len(log_files)

    # Calculate stats using existing web scraper cache
    scraper = WebScraper(Config())
    cache_stats = scraper.get_cache_stats()
    
    # Get basic success rate from log contents
    success_count = 0
    total_analyses = 0
    if log_files:
        try:
            with open(log_files[0]['path'], 'r', encoding='utf-8') as f:
                content = f.read()
                success_count = content.count('Analysis completed successfully')
                total_analyses = content.count('Analysis Started')
        except Exception as e:
            logging.error(f"Error reading log file: {str(e)}")

    success_rate = round((success_count / total_analyses * 100) if total_analyses > 0 else 0, 1)

    return render_template_string(
        MONITORING_TEMPLATE,
        log_files=log_files,
        active_agents=len(agents),
        recent_analyses=len(log_files),
        success_rate=success_rate,
        cache_hit_rate=round(cache_stats.get('cache_hits', 0) / max(cache_stats.get('total_requests', 1), 1) * 100, 1),
        agents=agents
    )

@app.route('/api/logs/<filename>')
def get_log_content(filename):
    """API endpoint to get log content"""
    try:
        log_path = os.path.join('logs', filename)
        if not os.path.exists(log_path):
            return "Log file not found", 404
            
        # Basic security check - ensure file is in logs directory
        if not os.path.abspath(log_path).startswith(os.path.abspath('logs')):
            return "Invalid file path", 403
            
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if filename.endswith('.html'):
            # If the file is HTML, return it with the appropriate content type
            return content, 200, {'Content-Type': 'text/html'}
        else:
            # For other file types, return the content as plain text
            return content
    except Exception as e:
        logging.error(f"Error reading log file: {str(e)}")
        return f"Error reading log file: {str(e)}", 500

@app.route('/logs/<filename>')
def view_log(filename):
    """Direct link to view log file"""
    try:
        log_path = os.path.join('logs', filename)
        if not os.path.exists(log_path):
            return "Log file not found", 404
            
        # Basic security check
        if not os.path.abspath(log_path).startswith(os.path.abspath('logs')):
            return "Invalid file path", 403
            
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if filename.endswith('.html'):
            # If the file is HTML, render it directly
            return content
        else:
            # For other file types, render them within the template
            return render_template_string("""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Log View - {{ filename }}</title>
                    <link href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css" rel="stylesheet">
                </head>
                <body class="bg-gray-100 min-h-screen p-8">
                    <div class="max-w-7xl mx-auto">
                        <div class="bg-white rounded-lg shadow-lg p-6">
                            <div class="flex items-center justify-between mb-4">
                                <h1 class="text-xl font-bold text-gray-900">{{ filename }}</h1>
                                <a href="/monitor" class="text-blue-600 hover:text-blue-800">Back to Monitor</a>
                            </div>
                            <pre class="text-sm text-gray-700 whitespace-pre-wrap">{{ content }}</pre>
                        </div>
                    </div>
                </body>
                </html>
            """, filename=filename, content=content)
    except Exception as e:
        logging.error(f"Error viewing log file: {str(e)}")
        return f"Error viewing log file: {str(e)}", 500

@app.route('/api/monitor/stats')
@login_required
def monitor_stats():
    """API endpoint for monitoring stats"""
    try:
        scraper = WebScraper(Config())
        cache_stats = scraper.get_cache_stats()
        return jsonify({
            'status': 'success',
            'cache_stats': cache_stats,
            'agent_count': len(AgentFactory.load_and_validate_agents()),
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/logs/<log_id>')
def get_log_details(log_id):
    log_file_path = os.path.join('logs', f"{log_id}.txt")
    try:
        if os.path.exists(log_file_path):
            with open(log_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                return jsonify({
                    'content': content,
                    'timestamp': datetime.fromtimestamp(os.path.getmtime(log_file_path)).isoformat(),
                    'id': log_id
                })
        return jsonify({'error': 'Log not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/manage/agents')
@login_required
def manage_agents():
    """Render the agent management interface."""
    try:
        # Load current agents using existing AgentFactory
        agents = AgentFactory.load_and_validate_agents()
        
        # Convert agent data for safe JSON serialization in template
        agents_json = json.dumps(agents)
        
        from templates.tools.agent_management_template import AGENT_MANAGEMENT_TEMPLATE

        return render_template_string(
            AGENT_MANAGEMENT_TEMPLATE,
            agents=agents,
            agents_json=agents_json  # Pass serialized agents to template
        )
    except Exception as e:
        logger.error(f"Error loading agent management interface: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error loading agent management interface'
        }), 500

@app.route('/api/agents', methods=['GET'])
@login_required
def list_agents():
    """Get all agents."""
    try:
        agents = AgentFactory.load_and_validate_agents()
        return jsonify({
            'status': 'success',
            'agents': agents
        })
    except Exception as e:
        logger.error(f"Error listing agents: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/agents/', methods=['GET'])
@login_required
def get_agent(agent_name):
    try:
        # Replace entire function with:
        agent = AgentFactory.get_agent(agent_name)
        if not agent:
            return jsonify({
                'status': 'error',
                'message': f'Agent "{agent_name}" not found'
            }), 404
            
        return jsonify({
            'status': 'success',
            'agent': agent
        })
    except Exception as e:
        logger.error(f"Error retrieving agent {agent_name}: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/agents/<agent_name>', methods=['PUT'])
@login_required
def update_agent(agent_name):
    """Update an existing agent."""
    try:
        agent_data = request.get_json()
        
        # Load current agents
        agents = AgentFactory.load_and_validate_agents()
        
        # Find the agent to update
        agent_index = next((i for i, a in enumerate(agents) if a['name'] == agent_name), None)
        if agent_index is None:
            return jsonify({
                'status': 'error',
                'message': f'Agent "{agent_name}" not found'
            }), 404
            
        # Ensure required fields are present
        required_fields = {'name', 'version', 'metadata', 'system_message'}
        missing_fields = required_fields - set(agent_data.keys())
        if missing_fields:
            return jsonify({
                'status': 'error',
                'message': f'Missing required fields: {", ".join(missing_fields)}'
            }), 400

        # Convert tasks from string to list if needed
        if isinstance(agent_data.get('metadata', {}).get('tasks', ''), str):
            agent_data['metadata']['tasks'] = [
                task.strip() for task in agent_data['metadata']['tasks'].split('\n')
                if task.strip()
            ]

        # Convert capabilities from string to list if needed
        if isinstance(agent_data.get('metadata', {}).get('capabilities', ''), str):
            agent_data['metadata']['capabilities'] = [
                cap.strip() for cap in agent_data['metadata']['capabilities'].split(',')
                if cap.strip()
            ]

        # Update the agent
        agents[agent_index] = agent_data
        
        # Save updated agents file
        agent_file_path = os.path.join(os.path.dirname(__file__), AgentFactory.AGENT_FILE)
        with open(agent_file_path, 'w', encoding='utf-8') as f:
            json.dump(agents, f, indent=4)
            
        return jsonify({
            'status': 'success',
            'message': 'Agent updated successfully',
            'agent': agent_data
        })
    except Exception as e:
        logger.error(f"Error updating agent {agent_name}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/agents', methods=['POST'])
@login_required
def create_agent():
    try:
        # Replace function body with:
        agent_data = request.get_json()
        if not AgentFactory.validate_agent(agent_data):
            return jsonify({
                'status': 'error',
                'message': 'Invalid agent definition'
            }), 400
            
        agents = AgentFactory.load_and_validate_agents()
        agents.append(agent_data)
        
        if not AgentFactory.save_agents(agents):
            return jsonify({
                'status': 'error',
                'message': 'Failed to save agent'
            }), 500
            
        return jsonify({
            'status': 'success',
            'message': 'Agent created successfully',
            'agent': agent_data
        })
    except Exception as e:
        logger.error(f"Error creating agent: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500
        
@app.route('/save-pipeline', methods=['POST'])
@login_required
def save_pipeline():
    try:
        pipeline_data = request.get_json()
        with open('pipeline.json', 'w') as f:
            json.dump(pipeline_data, f, indent=4)
        # toastr.success('Pipeline saved successfully')
        return jsonify({'status': 'success'})
    except Exception as e:
        print('Error saving pipeline:', e)
        # toastr.error('Failed to save pipeline')
        return jsonify({'status': 'error', 'message': 'Failed to save pipeline'}), 500
        
@app.route('/import-pipeline', methods=['POST'])
@login_required
def import_pipeline():
    try:
        pipeline_data = request.get_json()
        with open('pipeline.json', 'r') as f:
            pipeline_data = json.load(f)
        return jsonify({'status': 'success', 'pipeline': pipeline_data})
    except Exception as e:
        print('Error importing pipeline:', e)
        # toastr.error('Failed to import pipeline')
        return jsonify({'status': 'error', 'message': 'Failed to import pipeline'}), 500


@app.route('/api/domains/trusted', methods=['POST'])
@login_required
def add_trusted_domain():
    """Add a new trusted domain to the database"""
    try:
        from database.connection import SessionLocal
        from database.models import Domain
        from urllib.parse import urlparse

        domain = request.json.get('domain', '').strip()
        if not domain:
            return jsonify({'status': 'error', 'message': 'Invalid domain'}), 400

        # Clean domain by extracting netloc
        parsed_domain = urlparse(domain)
        clean_domain = parsed_domain.netloc or parsed_domain.path

        db = SessionLocal()
        try:
            # Check if domain already exists
            existing_domain = db.query(Domain).filter(Domain.domain_name == clean_domain).first()
            
            if existing_domain:
                # Update existing domain
                existing_domain.is_trusted = True
                existing_domain.is_blocked = False
            else:
                # Create new domain
                new_domain = Domain(
                    domain_name=clean_domain,
                    is_trusted=True,
                    is_blocked=False,
                    access_count=0,
                    last_accessed=datetime.now(),
                    domain_metadata={'source': 'manual_add'}
                )
                db.add(new_domain)
            
            db.commit()
            return jsonify({'status': 'success', 'domain': clean_domain})
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error adding trusted domain: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"Unexpected error in add_trusted_domain: {str(e)}")
        return jsonify({'status': 'error', 'message': 'Unexpected server error'}), 500


@app.route('/.well-known/acme-challenge/<filename>', methods=['GET'])
def lets_encrypt(filename):
    try:
        return send_from_directory('/var/www/certbot/.well-known/acme-challenge/', filename)
    except Exception as e:
        app.logger.error(f"Error serving ACME challenge file {filename}: {e}", exc_info=True)
        return "Error serving file", 500

@app.route('/api/domains/blocked', methods=['POST'])
@login_required
def add_blocked_domain():
    """Add a new blocked domain to the database"""
    try:
        from database.connection import SessionLocal
        from database.models import Domain
        from urllib.parse import urlparse

        domain = request.json.get('domain', '').strip()
        if not domain:
            return jsonify({'status': 'error', 'message': 'Invalid domain'}), 400

        # Clean domain by extracting netloc
        parsed_domain = urlparse(domain)
        clean_domain = parsed_domain.netloc or parsed_domain.path

        db = SessionLocal()
        try:
            # Check if domain already exists
            existing_domain = db.query(Domain).filter(Domain.domain_name == clean_domain).first()
            
            if existing_domain:
                # Update existing domain
                existing_domain.is_blocked = True
                existing_domain.is_trusted = False
            else:
                # Create new domain
                new_domain = Domain(
                    domain_name=clean_domain,
                    is_blocked=True,
                    is_trusted=False,
                    access_count=0,
                    last_accessed=datetime.now(),
                    domain_metadata={'source': 'manual_add'}
                )
                db.add(new_domain)
            
            db.commit()
            return jsonify({'status': 'success', 'domain': clean_domain})
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error adding blocked domain: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"Unexpected error in add_blocked_domain: {str(e)}")
        return jsonify({'status': 'error', 'message': 'Unexpected server error'}), 500
    

@app.route('/api/agents/', methods=['DELETE'])
def delete_agent(agent_name):
    try:
        # Replace function body with:
        if AgentFactory.delete_agent(agent_name):
            return jsonify({
                'status': 'success',
                'message': f'Agent "{agent_name}" deleted successfully'
            })
        return jsonify({
            'status': 'error',
            'message': f'Agent "{agent_name}" not found'
        }), 404
    except Exception as e:
        logger.error(f"Error deleting agent {agent_name}: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/domains')
@login_required
def domain_management():
    """Domain management interface using database-backed domains"""
    try:
        # Use SQLAlchemy to query domains
        from database.connection import SessionLocal
        from database.models import Domain
        
        db = SessionLocal()
        
        try:
            # Fetch domains grouped by category
            trusted_domains = db.query(Domain).filter(Domain.is_trusted == True).all()
            blocked_domains = db.query(Domain).filter(Domain.is_blocked == True).all()
            
            # Fetch cached domains from domain index (if needed)
            scraper = WebScraper(config)
            cached_domains = scraper.cache_index.get('domains', {})
            
            return render_template_string(
                DOMAIN_MONITORING_TEMPLATE,
                trusted_domains=[domain.domain_name for domain in trusted_domains],
                blocked_domains=[domain.domain_name for domain in blocked_domains],
                cached_domains=cached_domains,
                trusted_count=len(trusted_domains),
                blocked_count=len(blocked_domains),
                cached_count=len(cached_domains)
            )
        
        except Exception as e:
            logger.error(f"Error loading domain data: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'Error loading domain data'
            }), 500
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"Error setting up domain management interface: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error setting up domain management interface'
        }), 500
    

@app.route('/api/settings', methods=['GET', 'POST'])
@login_required
def handle_settings():
    """Single handler for settings to avoid conflicts"""
    config = Config()
    client_ip = request.remote_addr
    
    if request.method == 'POST':
        try:
            settings = request.get_json()
            
            # Don't save if FORCE_DEFAULTS is enabled
            if config.FORCE_DEFAULTS:
                return jsonify({
                    'status': 'success',
                    'message': 'Using default settings (FORCE_DEFAULTS is enabled)',
                    'settings': config._get_default_settings()
                })

            # Use config values as defaults
            settings_to_save = {
                'temperature': float(settings.get('temperature', config.TEMPERATURE)),
                'max_round': min(int(settings.get('max_round', config.MAX_ROUND)), config.MAX_ROUND),
                'web_search_enabled': bool(settings.get('web_search_enabled', config.WEB_SEARCH_ENABLED)),
                'financial_api_enabled': bool(settings.get('financial_api_enabled', config.FINANCIAL_API_ENABLED)),
                'include_citations': bool(settings.get('include_citations', config.INCLUDE_CITATIONS)),
                'librarian_enabled': bool(settings.get('librarian_enabled', config.LIBRARIAN_ENABLED))
            }
            
            # Save to client settings cache
            config.save_client_settings(client_ip, settings_to_save)
            
            return jsonify({
                'status': 'success',
                'message': 'Settings saved successfully',
                'settings': settings_to_save
            })
            
        except Exception as e:
            logger.error(f"Error saving settings: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': f'Error saving settings: {str(e)}'
            }), 500
            
    else:  # GET request
        try:
            # Get settings from config's client cache
            settings = config.get_client_settings(client_ip)
            return jsonify({
                'status': 'success',
                'settings': settings
            })
            
        except Exception as e:
            logger.error(f"Error retrieving settings: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': f'Error retrieving settings: {str(e)}'
            }), 500

@app.route('/agent-builder')
@login_required
def agent_builder():
    return render_template('agent-builder/agent_builder.html')

@app.route('/api/agent-config', methods=['POST'])
@login_required
def save_agent_config():
    config = request.json
    # Save configuration to database or file
    return jsonify({'status': 'success'})

@app.route('/api/agent-config', methods=['GET'])
@login_required
def load_agent_config():
    # Load configuration from database or file
    return jsonify(config)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            # Store the requested URL in the session
            session['next_url'] = request.url
            return redirect(url_for('login'))
            
        # Check session timeout
        last_active = session.get('last_active')
        if last_active and datetime.now() - datetime.fromisoformat(last_active) > timedelta(seconds=Config.LOGIN_TIMEOUT):
            session.clear()
            return redirect(url_for('login'))
            
        # Update last active timestamp
        session['last_active'] = datetime.now().isoformat()
        return f(*args, **kwargs)
    return decorated_function


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    try:
        # Check if user is already logged in
        if session.get('logged_in'):
            if request.is_json:
                return jsonify({"success": True, "redirect_url": url_for('index')}), 200
            return redirect(url_for('index'))

        # Handle POST requests
        if request.method == 'POST':
            # Get password from request
            if request.is_json:
                password = request.json.get('password', '').strip()
            else:
                password = request.form.get('password', '').strip()

            # Validate password presence
            if not password:
                if request.is_json:
                    return jsonify({"success": False, "error": "Password is required"}), 400
                return render_template('login.html', error="Password is required")

            # Get admin password from environment
            import os
            from dotenv import load_dotenv
            
            # Reload .env file to ensure fresh values
            load_dotenv(override=True)
            
            # Get admin password and clean it
            admin_password = os.environ.get('ADMIN_PASSWORD', '')
            admin_password = admin_password.strip('"\'')
            
            # Compare passwords
            if password == admin_password:
                # Set session variables
                session['logged_in'] = True
                session['last_active'] = datetime.now().isoformat()
                session.permanent = True
                app.permanent_session_lifetime = timedelta(seconds=3600)  # 1 hour

                if request.is_json:
                    return jsonify({"success": True, "redirect_url": url_for('index')}), 200
                return redirect(url_for('index'))
            
            # Invalid password
            if request.is_json:
                return jsonify({"success": False, "error": "Invalid password"}), 401
            return render_template('login.html', error="Invalid password")

        # GET request - show login page
        return render_template('login.html')

    except Exception as e:
        # Log exception securely without exposing details to the user
        logger.error(f"Error in login route: {str(e)}")
        
        if request.is_json:
            return jsonify({"success": False, "error": "An unexpected error occurred"}), 500
        return render_template('login.html', error="An unexpected error occurred")

# Enhanced logout route
@app.route('/logout')
def logout():
    # Clear all session data
    session.clear()
    
    # Create response and clear cookies
    response = make_response(redirect(url_for('login')))
    response.delete_cookie('session_valid')
    
    return response
    
@app.route('/progress')
def get_progress():
    """Endpoint to get current progress status"""
    try:
        analyzer = BusinessAnalyzer(Config())
        status = analyzer.progress_monitor.get_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/download/<filename>')
def download_analysis(filename):
    """
    Handle downloading of saved analysis files.
    
    Args:
        filename (str): The name of the analysis file to download
    """
    try:
        # Sanitize filename to prevent path traversal
        safe_filename = re.sub(r'[^a-zA-Z0-9_.-]', '', filename)
        
        # Ensure the file exists in the logs directory
        file_path = os.path.join('logs', safe_filename)
        if not os.path.exists(file_path):
            logger.warning(f"Download requested for non-existent file: {filename}")
            return jsonify({
                'status': 'error',
                'message': 'Analysis file not found'
            }), 404

        # Log the download
        logger.info(f"Downloading analysis file: {safe_filename}")

        # Use Flask's send_file to handle the download
        return send_file(
            file_path,
            mimetype='text/html',
            as_attachment=True,
            download_name=f'analysis-{datetime.now().strftime("%Y%m%d_%H%M%S")}.html'
        )

    except Exception as e:
        logging.error(f"Error downloading analysis file: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error downloading analysis file: {str(e)}'
        }), 500
    
    
@app.route('/api/socket-url')
def get_socket_url():
    socket_url = os.getenv("PRODUCTION_URI")
    return jsonify(socket_url=socket_url)


@app.route('/api/webscrape', methods=['POST'])
def api_webscrape():
    """
    Flexible API endpoint for web scraping with various methods and scrapers.
    
    Expected JSON payload:
    {
        "query": "string or array of strings with keywords",
        "method": "search" or "articles" or "url" (default: "search"),
        "limit": optional int (default: 5),
        "include_content": optional bool (default: true for "search" method),
        "url": required string when method is "url",
        "scraper_method": optional "beautifulsoup" or "selenium" or "playwright" (default: "beautifulsoup")
    }
    
    Returns:
    {
        "status": "success" or "error",
        "results": [array of results] or "articles": [array of articles],
        "metadata": {
            "total_results": int,
            "execution_time": float,
            "method": string,
            "scraper_method": string
        }
    }
    """
    try:
        # Get request data and initialize timer
        start_time = time.time()
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Missing JSON data in request'
            }), 400
            
        # Extract method parameters
        method = data.get('method', 'search').lower()
        valid_methods = ['search', 'articles', 'url']
        
        if method not in valid_methods:
            return jsonify({
                'status': 'error',
                'message': f'Invalid method. Must be one of: {", ".join(valid_methods)}'
            }), 400
            
        # Extract scraper method parameter
        scraper_method = data.get('scraper_method', WebScraper.METHOD_BEAUTIFULSOUP).lower()
        valid_scraper_methods = [
            WebScraper.METHOD_BEAUTIFULSOUP,
            WebScraper.METHOD_SELENIUM,
            WebScraper.METHOD_PLAYWRIGHT
        ]
        
        if scraper_method not in valid_scraper_methods:
            return jsonify({
                'status': 'error',
                'message': f'Invalid scraper_method. Must be one of: {", ".join(valid_scraper_methods)}'
            }), 400
            
        # Initialize the scraper
        scraper = WebScraper(Config())
        
        # Set default scraper method
        if scraper_method != WebScraper.METHOD_BEAUTIFULSOUP:
            scraper.set_default_method(scraper_method)
        
        # Method-specific processing
        if method == 'url':
            # Direct URL scraping
            url = data.get('url')
            if not url:
                return jsonify({
                    'status': 'error',
                    'message': 'URL parameter is required for "url" method'
                }), 400
                
            query = data.get('query', '')  # Optional for url method
            content = scraper.scrape_url(url, query, method=scraper_method)
            
            if not content:
                return jsonify({
                    'status': 'error',
                    'message': 'Failed to scrape content from URL',
                    'url': url
                }), 404
                
            result = {
                'status': 'success',
                'content': content,
                'metadata': {
                    'method': 'url',
                    'scraper_method': scraper_method,
                    'url': url,
                    'execution_time': time.time() - start_time
                }
            }
            
        else:
            # Methods that require a query
            query = data.get('query')
            if not query:
                return jsonify({
                    'status': 'error',
                    'message': 'Query parameter is required'
                }), 400
                
            # Handle both string and array formats for query
            if isinstance(query, list):
                query = ' '.join(query)
            else:
                query = str(query)
                
            # Get optional parameters
            limit = min(int(data.get('limit', 5)), 10)  # Cap at 10 results
            
            if method == 'search':
                # Google search method
                include_content = bool(data.get('include_content', True))
                search_results = scraper.google_search(query, limit=limit)
                
                # Process results into a structured format
                processed_results = []
                
                for result in search_results:
                    item = {
                        'url': result['url'],
                        'domain': result['domain'],
                        'title': result.get('title', ''),
                        'snippet': result.get('snippet', ''),
                        'trusted': result.get('trusted', False)
                    }
                    
                    # Optionally fetch full content
                    if include_content:
                        content = scraper.scrape_url(result['url'], query, method=scraper_method)
                        item['content'] = content
                        
                    processed_results.append(item)
                
                result = {
                    'status': 'success',
                    'results': processed_results,
                    'metadata': {
                        'total_results': len(processed_results),
                        'method': 'search',
                        'scraper_method': scraper_method,
                        'query': query,
                        'execution_time': time.time() - start_time
                    }
                }
                
            elif method == 'articles':
                # Article gathering method
                articles = scraper.gather_articles(query, limit=limit, method=scraper_method)
                
                result = {
                    'status': 'success',
                    'articles': articles,
                    'metadata': {
                        'total_articles': len(articles),
                        'method': 'articles',
                        'scraper_method': scraper_method,
                        'query': query,
                        'execution_time': time.time() - start_time
                    }
                }
        
        # Return the result
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"API WebScrape error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error processing request: {str(e)}',
            'execution_time': time.time() - start_time if 'start_time' in locals() else None
        }), 500

# Add a GET method to provide usage documentation
@app.route('/api/webscrape', methods=['GET'])
def api_webscrape_docs():
    """Return documentation for the webscrape API endpoint"""
    return jsonify({
        'status': 'success',
        'documentation': {
            'description': 'API for web scraping based on keywords or URLs',
            'methods': {
                'search': {
                    'description': 'Search the web for keywords and optionally get content',
                    'required_params': ['query'],
                    'optional_params': ['limit', 'include_content', 'scraper_method']
                },
                'articles': {
                    'description': 'Gather full article content based on keywords',
                    'required_params': ['query'],
                    'optional_params': ['limit', 'scraper_method']
                },
                'url': {
                    'description': 'Scrape a specific URL directly',
                    'required_params': ['url'],
                    'optional_params': ['query', 'scraper_method']
                }
            },
            'scraper_methods': {
                'beautifulsoup': {
                    'description': 'Default method using requests and BeautifulSoup (fastest, works for most sites)'
                },
                'selenium': {
                    'description': 'Uses Selenium WebDriver for JavaScript-heavy sites'
                },
                'playwright': {
                    'description': 'Uses Playwright for modern web scraping with better performance'
                }
            },
            'examples': [
                {
                    'description': 'Search for keywords',
                    'request': {
                        'method': 'search',
                        'query': 'artificial intelligence trends',
                        'limit': 3
                    }
                },
                {
                    'description': 'Gather articles with Selenium for JavaScript-heavy sites',
                    'request': {
                        'method': 'articles',
                        'query': 'blockchain technology',
                        'scraper_method': 'selenium'
                    }
                },
                {
                    'description': 'Scrape specific URL with Playwright',
                    'request': {
                        'method': 'url',
                        'url': 'https://example.com/article',
                        'query': 'optional keywords to extract relevant text',
                        'scraper_method': 'playwright'
                    }
                }
            ]
        }
    })

# View analysis
@app.route('/view/<analysis_id>')
def view_analysis(analysis_id):
    """
    Public endpoint for viewing analysis results via shared link.
    No login required for this endpoint.
    
    Args:
        analysis_id (str): The ID of the analysis to view
    
    Returns:
        Response: The HTML content of the analysis
    """
    try:
        # Sanitize the analysis_id to prevent path traversal
        analysis_id = re.sub(r'[^a-zA-Z0-9_-]', '', analysis_id)
        
        # Try multiple file extensions (.html, .txt)
        possible_paths = [
            os.path.join('logs', f"{analysis_id}.html"),
            os.path.join('logs', f"{analysis_id}.txt")
        ]
        
        html_path = None
        for path in possible_paths:
            if os.path.exists(path):
                html_path = path
                break
                
        if not html_path:
            logger.warning(f"Analysis not found: {analysis_id}")
            return "<h1>Analysis not found</h1><p>The requested analysis does not exist or has been removed.</p>", 404
        
        # Read the HTML file
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
            
        # If this is a text file, convert to HTML
        if html_path.endswith('.txt'):
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Analysis {analysis_id}</title>
                <link href="https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css" rel="stylesheet">
            </head>
            <body class="bg-gray-100 p-8">
                <div class="max-w-7xl mx-auto bg-white p-8 rounded-lg shadow-lg">
                    <h1 class="text-2xl font-bold mb-4">Analysis Results</h1>
                    <pre class="whitespace-pre-wrap bg-gray-50 p-4 rounded">{html_content}</pre>
                </div>
            </body>
            </html>
            """
            
        # Return the HTML content
        return html_content
        
    except Exception as e:
        logging.error(f"Error viewing analysis {analysis_id}: {str(e)}")
        return f"<h1>Error</h1><p>An error occurred while retrieving the analysis: {str(e)}</p>", 500


# database health check
@app.route('/api/db/health')
@login_required
def db_health():
    """API endpoint to check database health."""
    try:
        # Test database connection
        db = get_db()
        db.execute(text("SELECT 1"))
        db.close()
        
        # Get pool stats
        pool_stats = get_pool_status()
        
        return jsonify({
            'status': 'healthy',
            'pool': pool_stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@app.route('/api/settings/sources')
@login_required
def settings_sources():
    """API endpoint to get information about settings sources."""
    settings = UnifiedSettings()
    result = {}
    
    # Get relevant settings
    important_settings = [
        "MODEL", "TEMPERATURE", "MAX_ROUND", "WEB_SEARCH_ENABLED",
        "FINANCIAL_API_ENABLED", "LIBRARIAN_ENABLED"
    ]
    
    for key in important_settings:
        # Get value and source
        value = settings.get(key)
        source = settings.get_source(key)
        
        result[key] = {
            "value": value,
            "source": source.value
        }
    
    return jsonify({
        "status": "success",
        "settings": result
<<<<<<< HEAD
    })


# Workflowbuilder
@app.route('/static/workflow.html')
def workflow_builder():
    """Serve the workflow builder HTML file."""
    try:
        # Look for workflow.html in multiple potential locations
        possible_paths = [
            os.path.join('static', 'workflow.html'),
            os.path.join('templates', 'workflow.html'),
            'workflow.html'  # Try the root directory
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                return content, 200, {'Content-Type': 'text/html'}
        
        # If workflow.html is not found, return the embedded version
        #return render_template_string(workflow_html_content)
    except Exception as e:
        logging.error(f"Error serving workflow builder: {str(e)}")
        return f"<h1>Error loading workflow builder</h1><p>{str(e)}</p>", 500
=======
    })
>>>>>>> 8b34bc632d27bc3c2d9b4376aa14f4ef276072df

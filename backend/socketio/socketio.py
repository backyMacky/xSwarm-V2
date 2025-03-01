from core import *
from backend.app import *
from agents.agent_factory import AgentFactory
from services.business_analyzer import BusinessAnalyzer

logger = logging.getLogger(__name__)

def get_selected_agents(selected_agents_raw):
    """Update function to use new validation"""
    selected_agents = []
    for agent_str in selected_agents_raw:
        parts = agent_str.split('|')
        if len(parts) != 2:
            logger.warning(f"Invalid agent format: {agent_str}")
            continue
            
        agent = AgentFactory.get_agent(parts[0], parts[1])
        if agent:
            selected_agents.append({
                'name': parts[0],
                'version': parts[1]
            })
            
    return selected_agents

def validate_form_data(project_brief, selected_agents, temperature, max_round):
    """
    Validates the form data and returns a list of error messages if any validation fails.
    """
    errors = []
    if not project_brief:
        errors.append("Project brief cannot be empty.")
    if not selected_agents:
        errors.append("Please select at least one agent to run.")
    if not (0 <= temperature <= 1):
        errors.append("Temperature must be between 0 and 1.")
    if max_round <= 0:
        errors.append("Max rounds must be a positive integer.")
    return errors

running_analyses = {}
clients = {}

@socketio.on_error_default
def default_error_handler(e):
    logger = logging.getLogger(__name__)
    logger.error(f"SocketIO default error: {str(e)}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    
    emit('form_response', {
        'status': 'error',
        'result': f'<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">System Error: {str(e)}</div>',
        'request_id': 'error_handler'
    }, room=request.sid)

@socketio.on('submit_form')
def handle_form_submission(data):
    # Initialize logger at the beginning of the function
    logger = logging.getLogger(__name__)
    
    ip = request.remote_addr
    TESTING_WEBSOCKET = os.getenv('TESTING_WEBSOCKET', 'False').lower() == 'true'
    
    if ip in running_analyses and running_analyses[ip]:
        emit('form_response', {'status': 'error', 'message': 'Analysis already in progress'}, room=request.sid)
        return

    logger.info(f"\n{'='*50}\nWebSocket submission received from {request.sid}")

    # Set default value for analysis_state to avoid potential reference errors
    analysis_state = {
        'execution_metadata': {
            'start_time': datetime.now(),
            'client_ip': ip,
            'request_id': os.urandom(8).hex()
        }
    }
    
    running_analyses[ip] = True
    
    try:
        # Parse form data with validation
        analysis_state = {
            'is_test_mode': False,
            'form_data': {
                'project_brief': data.get('project_brief', '').strip(),
                'model': config.MODEL,
                'temperature': float(data.get('temperature', Config.TEMPERATURE)),
                'max_round': int(data.get('max_round', Config.MAX_ROUND)),
                'selected_agents': [agent for agent in data.get('agents', '').split(',') if agent],
                'mode': data.get('analysisMode', 'project'),
                'focus_areas': data.get('focus_areas', '').strip(),
                'settings': {
                    'web_search_enabled': bool(data.get('web_search_enabled')),
                    'financial_api_enabled': bool(data.get('financial_api_enabled')),
                    'include_citations': bool(data.get('include_citations')),
                    'librarian_enabled': bool(data.get('librarian_enabled'))
                }
            },
            'execution_metadata': {
                'start_time': datetime.now(),
                'client_ip': ip,
                'request_id': os.urandom(8).hex()
            }
        }
        
        emit('form_response', {'status': 'received'}, room=request.sid)
        socketio.send({'status': 'ok'})  # Direct acknowledgment

        # Process and validate
        selected_agents = get_selected_agents(analysis_state['form_data']['selected_agents'])
        client_settings = config.get_client_settings(request.remote_addr)
        
        if errors := validate_form_data(
            analysis_state['form_data']['project_brief'],
            selected_agents,
            analysis_state['form_data']['temperature'],
            min(analysis_state['form_data']['max_round'], 10)
        ):
            emit('form_response', {
                'status': 'error',
                'result': '<br>'.join(errors),
                'request_id': analysis_state['execution_metadata']['request_id']
            }, room=request.sid)
            return

        # Initialize and configure analyzer
        analyzer = BusinessAnalyzer(config)

        if not analysis_state['form_data']['settings']['web_search_enabled']:
            analyzer.web_scraper = None
        if not analysis_state['form_data']['settings']['financial_api_enabled']:
            analyzer.financial_data_retriever = None

        emit('analysis_progress', {
            'stage': 'initialize',
            'activity': {'title': 'Starting Analysis', 'description': 'Initializing environment...'}
        }, room=request.sid)

        # Sanitize and validate input
        if sanitization_result := analyzer.apply_sanitization(
            analysis_state['form_data']['project_brief'],
            analysis_state['form_data']['focus_areas'].split(',')
        ):
            if sanitization_result.get('status') == 'error':
                emit('form_response', {
                    'status': 'error',
                    'result': sanitization_result['error_html']
                }, room=request.sid)
                return

        # Setup agents
        if not analyzer.setup_agents(selected_agents):
            emit('form_response', {
                'status': 'error',
                'result': 'Failed to setup agents',
                'request_id': analysis_state['execution_metadata']['request_id']
            }, room=request.sid)
            return

        if TESTING_WEBSOCKET:
           time.sleep(5)  # Simulate processing time
           test_response = {
               'status': 'success',
               'result': f"""
                   <div class="analysis-results glass-card p-6 lg:p-8 rounded-xl shadow-lg my-8 w-full">
                       <div class="relative overflow-hidden rounded-t-xl mb-8 border-b border-gray-200/50 pb-6">
                           <h2 class="text-3xl font-bold text-gray-800">Test Analysis Results</h2>
                           <p class="text-gray-600">Generated in test mode</p>
                       </div>
                       
                       <div class="mb-8">
                           <h3 class="text-xl font-semibold mb-4">Received Data:</h3>
                           <pre class="bg-gray-50 p-4 rounded-lg text-sm">{json.dumps(data, indent=2)}</pre>
                       </div>

                       <div class="mb-8">
                           <h3 class="text-xl font-semibold mb-4">Received Data:</h3>
                           <pre class="bg-gray-50 p-4 rounded-lg text-sm">{data.get('project_brief')}</pre>
                       </div>

                       <section class="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 mb-8">
                           <h3 class="text-xl font-semibold text-gray-800 mb-4">Test Settings</h3>
                           <ul class="list-disc pl-5 space-y-2">
                               <li>Mode: {data.get('analysisMode', 'project')}</li>
                               <li>Temperature: {data.get('temperature', 0.7)}</li>
                               <li>Max Rounds: {data.get('max_round', 10)}</li>
                               <li>Selected Agents: {data.get('agents', '').split(',')}</li>
                               <li>Focus Areas: {data.get('focus_areas', '').split(',')}</li>
                               <li>{config}</li>
                               SID: {request.sid}
                           </ul>
                       </section>
                   </div>
               """,
               'metadata': {
                   'execution_time': 5.0,
                   'request_id': 'test-123'
               }
           }
           emit('form_response', test_response, room=request.sid)
           return 

        # Run analysis
        result = analyzer.run_analysis(
            project_brief=analysis_state['form_data']['project_brief'],
            focus_areas=[area.strip() for area in analysis_state['form_data']['focus_areas'].split(',') if area.strip()],
            mode=analysis_state['form_data']['mode'],
            model=analysis_state['form_data']['model'],
            temperature=analysis_state['form_data']['temperature'],
            max_round=analysis_state['form_data']['max_round']
        )

        # Handle result
        if isinstance(result, dict) and result.get('status') == 'error':
            emit('form_response', {
                'status': 'error',
                'result': f'<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">Analysis Error: {result["error"]}</div>',
                'metadata': result.get('metadata', {})
            }, room=request.sid)
            return

        emit('form_response', {
            'status': 'success',
            'result': Markup(result) if isinstance(result, str) else result,
            'metadata': {
                'execution_time': (datetime.now() - analysis_state['execution_metadata']['start_time']).total_seconds(),
                'request_id': analysis_state['execution_metadata']['request_id']
            }
        }, room=request.sid)

    except Exception as e:
        logger.error(f"WebSocket processing failed: {str(e)}")
        emit('form_response', {
            'status': 'error',
            'result': f'<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">System Error: {str(e)}</div>',
            'request_id': analysis_state['execution_metadata']['request_id']
        }, room=request.sid)
    finally:
        running_analyses[ip] = False

@socketio.on('connect')
def handle_connect():
    """Handle client connection with persistent user ID using cookies"""
    logger = logging.getLogger(__name__)
    
    # Check if the 'user_id' cookie exists
    user_id = request.cookies.get('user_id')
    
    # Generate a new unique ID if the cookie is missing
    if not user_id:
        logger.info(f"Headers: {user_id}")
        user_id = ''.join(random.choices(string.ascii_letters + string.digits, k=32))
    
    # Log connection details
    logger.info(f"\n{'='*50}\nClient connected")
    logger.info(f"Client SID: {request.sid}")
    logger.info(f"Headers: {request.headers}")
    logger.info(f"Persistent User ID: {user_id}")
    
    # Emit a response back to the client
    emit('connect_response', {
        'status': 'connected',
        'sid': request.sid,
        'user_id': user_id,  # Include the user ID in the response
        'timestamp': datetime.now().isoformat()
    }, room=request.sid)
    
    # Add a cookie to the response
    response = make_response()
    response.set_cookie('user_id', user_id, max_age=60*60*24*365, httponly=True, secure=True)
    return response

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection with debug info"""
    logger = logging.getLogger(__name__)
    logger.info(f"\n{'='*50}\nClient disconnected")
    logger.info(f"Client ID: {request.sid}")

@socketio.on('heartbeat')
def handle_heartbeat():
    """Handle heartbeat check"""
    logger = logging.getLogger(__name__)
    logger.info(f"Heartbeat received from {request.sid}")
    return {'status': 'alive', 'timestamp': datetime.now().isoformat()}

# Add error handler
@socketio.on_error()
def error_handler(e):
    logger = logging.getLogger(__name__)
    logger.error(f"SocketIO Error: {str(e)}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    emit('error', {'message': str(e)}, room=request.sid)

# Add catch-all handler for debugging
@socketio.on('*')
def catch_all(event, data):
    logger = logging.getLogger(__name__)
    logger.info(f"Caught event: {event}")
    logger.info(f"Data: {data}")
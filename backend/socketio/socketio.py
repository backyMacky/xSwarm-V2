from core import *  # Ideally, replace with explicit imports for clarity.
from backend.app import *
from agents.agent_factory import AgentFactory
from services.business_analyzer import BusinessAnalyzer
import logging
import os
import random
import string
import time
import json
import traceback
from datetime import datetime
from flask import request, make_response, Response
from markupsafe import Markup
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# Standardized error message template for consistent HTML error responses.
ERROR_MESSAGE_TEMPLATE = (
    '<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">'
    'System Error: {error}</div>'
)

def get_selected_agents(selected_agents_raw: List[str]) -> List[Dict[str, str]]:
    """
    Validate and parse the selected agents list.
    Each agent string is expected in the format "name|version".
    """
    selected_agents: List[Dict[str, str]] = []
    for agent_str in selected_agents_raw:
        parts = agent_str.split('|')
        if len(parts) != 2:
            logger.warning(f"Invalid agent format: {agent_str}")
            continue
        agent = AgentFactory.get_agent(parts[0], parts[1])
        if agent:
            selected_agents.append({'name': parts[0], 'version': parts[1]})
    return selected_agents

def validate_form_data(project_brief: str, selected_agents: List[Any],
                       temperature: float, max_round: int) -> List[str]:
    """
    Validate the form data and return a list of error messages.
    """
    errors: List[str] = []
    if not project_brief:
        errors.append("Project brief cannot be empty.")
    if not selected_agents:
        errors.append("Please select at least one agent to run.")
    if not (0 <= temperature <= 1):
        errors.append("Temperature must be between 0 and 1.")
    if max_round <= 0:
        errors.append("Max rounds must be a positive integer.")
    return errors

def build_execution_metadata(client_ip: str) -> Dict[str, Any]:
    """
    Build and return execution metadata for the current analysis.
    """
    return {
        'start_time': datetime.now(),
        'client_ip': client_ip,
        'request_id': os.urandom(8).hex()
    }

def emit_response(status: str, room: str, **kwargs: Any) -> None:
    """
    Standardize emitting a form response via SocketIO.
    """
    payload = {'status': status}
    payload.update(kwargs)
    emit('form_response', payload, room=room)

# Global dictionaries to track running analyses and client information.
running_analyses: Dict[str, bool] = {}
clients: Dict[str, Any] = {}

@socketio.on_error_default
def default_error_handler(e: Exception) -> None:
    """
    Default error handler for SocketIO errors.
    Logs the full stack trace and emits a standardized error message.
    """
    logger.exception("SocketIO default error:")
    emit('form_response', {
        'status': 'error',
        'result': ERROR_MESSAGE_TEMPLATE.format(error=str(e)),
        'request_id': 'error_handler'
    }, room=request.sid)

@socketio.on('submit_form')
def handle_form_submission(data: Dict[str, Any]) -> None:
    """
    Handle form submission via SocketIO with comprehensive error handling.
    Validates input, sets up analysis, and emits progress/results.
    """
    ip: str = request.remote_addr
    TESTING_WEBSOCKET: bool = os.getenv('TESTING_WEBSOCKET', 'False').lower() == 'true'

    # Prevent multiple concurrent analyses from the same IP.
    if running_analyses.get(ip, False):
        emit('form_response', {'status': 'error', 'message': 'Analysis already in progress'}, room=request.sid)
        return

    logger.info(f"\n{'='*50}\nWebSocket submission received from {request.sid}")

    execution_metadata: Dict[str, Any] = build_execution_metadata(ip)
    running_analyses[ip] = True

    try:
        # --- Parse and standardize form data ---
        form_data: Dict[str, Any] = {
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
        }
        analysis_state: Dict[str, Any] = {
            'is_test_mode': False,
            'form_data': form_data,
            'execution_metadata': execution_metadata
        }

        # --- Acknowledge receipt of the form data ---
        emit_response('received', room=request.sid)
        socketio.send({'status': 'ok'})  # Direct acknowledgment

        # --- Validate agents and form data ---
        selected_agents = get_selected_agents(form_data['selected_agents'])
        client_settings = config.get_client_settings(ip)  # Client-specific settings, if applicable

        errors = validate_form_data(
            form_data['project_brief'],
            selected_agents,
            form_data['temperature'],
            min(form_data['max_round'], 10)
        )
        if errors:
            emit_response('error', room=request.sid,
                          result='<br>'.join(errors),
                          request_id=execution_metadata['request_id'])
            return

        # --- Initialize and configure the analyzer ---
        analyzer = BusinessAnalyzer(config)
        if not form_data['settings']['web_search_enabled']:
            analyzer.web_scraper = None
        if not form_data['settings']['financial_api_enabled']:
            analyzer.financial_data_retriever = None

        emit('analysis_progress', {
            'stage': 'initialize',
            'activity': {'title': 'Starting Analysis', 'description': 'Initializing environment...'}
        }, room=request.sid)

        # --- Sanitize and validate input ---
        focus_areas: List[str] = [area.strip() for area in form_data['focus_areas'].split(',') if area.strip()]
        sanitized_brief, sanitized_focus_areas, warnings = analyzer.sanitize_project_brief(form_data['project_brief'], focus_areas)
        if warnings:
            for warning in warnings:
                emit('warning', {'message': warning})
        
        if not sanitized_brief:
            emit('error', {'message': 'Invalid project brief after sanitization'})
            return
        
        # Update form data with sanitized values
        form_data['project_brief'] = sanitized_brief
        form_data['focus_areas'] = sanitized_focus_areas

        # --- Setup agents ---
        if not analyzer.setup_agents(selected_agents):
            emit_response('error', room=request.sid,
                          result='Failed to setup agents',
                          request_id=execution_metadata['request_id'])
            return

        # --- Testing mode simulation ---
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
                            <h3 class="text-xl font-semibold mb-4">Project Brief:</h3>
                            <pre class="bg-gray-50 p-4 rounded-lg text-sm">{form_data.get('project_brief')}</pre>
                        </div>
                        <section class="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 mb-8">
                            <h3 class="text-xl font-semibold text-gray-800 mb-4">Test Settings</h3>
                            <ul class="list-disc pl-5 space-y-2">
                                <li>Mode: {form_data.get('analysisMode', 'project')}</li>
                                <li>Temperature: {form_data.get('temperature', 0.7)}</li>
                                <li>Max Rounds: {form_data.get('max_round', 10)}</li>
                                <li>Selected Agents: {form_data.get('agents', '').split(',')}</li>
                                <li>Focus Areas: {form_data.get('focus_areas', '').split(',')}</li>
                                <li>Config: {config}</li>
                                <li>SID: {request.sid}</li>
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

        # --- Run analysis with robust error handling ---
        try:
            result = analyzer.run_analysis(
                project_brief=form_data['project_brief'],
                focus_areas=focus_areas,
                mode=form_data['mode'],
                model=form_data['model'],
                temperature=form_data['temperature'],
                max_round=form_data['max_round'],
                use_sync_chat=True  # Use synchronous chat by default
            )
            
            # Check if result is an error dict or a successful HTML string
            if isinstance(result, dict) and result.get('status') == 'error':
                # Format error message with proper HTML
                error_html = result.get('result', '')
                if not error_html:
                    error_html = (
                        f'<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">'
                        f'Analysis Error: {result.get("error", "Unknown error occurred")}</div>'
                    )
                
                emit_response('error', room=request.sid,
                              result=error_html,
                              metadata=result.get('metadata', {}))
                return
            
            # Success case - emit the result
            emit('form_response', {
                'status': 'success',
                'result': Markup(result) if isinstance(result, str) else result,
                'metadata': {
                    'execution_time': (datetime.now() - execution_metadata['start_time']).total_seconds(),
                    'request_id': execution_metadata['request_id']
                }
            }, room=request.sid)
            
        except Exception as analysis_error:
            # Catch any exceptions from run_analysis
            logger.exception(f"Analysis execution failed: {str(analysis_error)}")
            # Create a user-friendly error message with any partial results if available
            error_html = ''
            
            if hasattr(analyzer, 'last_groupchat') and analyzer.last_groupchat:
                # Try to extract and format partial results
                try:
                    partial_results = analyzer._format_agent_responses(analyzer.last_groupchat.messages)
                    if partial_results:
                        error_html = (
                            '<div class="partial-results bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-4">'
                            '<h3 class="text-lg font-medium text-yellow-800">Partial Results Available</h3>'
                            '<p class="text-yellow-700">The analysis encountered an error but some results were generated:</p>'
                            '</div>'
                            f'{partial_results}'
                        )
                except Exception as format_error:
                    logger.error(f"Failed to format partial results: {str(format_error)}")
            
            # Add the error message if no partial results are available
            if not error_html:
                error_html = (
                    '<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">'
                    f'Analysis Error: {str(analysis_error)}</div>'
                )
            
            emit_response('error', room=request.sid,
                          result=error_html,
                          request_id=execution_metadata['request_id'])

    except Exception as e:
        # Global exception handler for any other errors
        logger.exception("WebSocket processing failed:")
        error_html = (
            '<div class="error-message bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">'
            f'System Error: {str(e)}</div>'
        )
        emit_response('error', room=request.sid,
                      result=error_html,
                      request_id=execution_metadata.get('request_id', 'unknown'))
    finally:
        # Always reset the analysis state for this IP to allow future analyses
        running_analyses.pop(ip, None)
        logger.info(f"Completed processing for {ip} - SID: {request.sid}")

@socketio.on('connect')
def handle_connect() -> Response:
    """
    Handle client connection with persistent user ID via cookies.
    """
    # Retrieve the persistent user ID from cookies; generate one if missing.
    user_id: str = request.cookies.get('user_id') or ''.join(random.choices(string.ascii_letters + string.digits, k=32))
    
    logger.info(
        f"\n{'='*50}\nClient connected\nSID: {request.sid}\nHeaders: {request.headers}\nPersistent User ID: {user_id}"
    )
    
    emit('connect_response', {
        'status': 'connected',
        'sid': request.sid,
        'user_id': user_id,
        'timestamp': datetime.now().isoformat()
    }, room=request.sid)
    
    response: Response = make_response()
    response.set_cookie('user_id', user_id, max_age=60*60*24*365, httponly=True, secure=True)
    return response

@socketio.on('disconnect')
def handle_disconnect() -> None:
    """
    Log client disconnection for debugging.
    """
    logger.info(f"\n{'='*50}\nClient disconnected\nSID: {request.sid}")

@socketio.on('heartbeat')
def handle_heartbeat() -> Dict[str, str]:
    """
    Respond to heartbeat checks.
    """
    logger.info(f"Heartbeat received from {request.sid}")
    return {'status': 'alive', 'timestamp': datetime.now().isoformat()}

@socketio.on_error()
def error_handler(e: Exception) -> None:
    """
    Handle SocketIO errors.
    """
    logger.exception("SocketIO Error:")
    emit('error', {'message': str(e)}, room=request.sid)

@socketio.on('*')
def catch_all(event: str, data: Any) -> None:
    """
    Catch-all handler for debugging any unhandled events.
    """
    logger.info(f"Caught event: {event}\nData: {data}")

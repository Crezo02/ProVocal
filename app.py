from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import callman
import psycopg2.extras

app = Flask(__name__)
CORS(app)

# Initialize database on startup
callman.setup_database()

@app.route('/')
def index():
    """Serve the main frontend page."""
    return render_template('index.html')

@app.route('/api/agents', methods=['GET'])
def get_agents():
    """Get all agents from the database."""
    try:
        sql = "SELECT * FROM agents ORDER BY agent_id"
        with callman.get_db_connection() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                cursor.execute(sql)
                agents = cursor.fetchall()
                return jsonify([dict(agent) for agent in agents])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agents', methods=['POST'])
def add_agent():
    """Add a new agent."""
    try:
        data = request.get_json()
        name = data.get('name')
        if not name:
            return jsonify({'error': 'Name is required'}), 400
        age = data.get('age')
        gender = data.get('gender')
        callman.add_agent(name, age, gender)
        return jsonify({'message': f'Agent {name} added successfully'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agents/<int:agent_id>/info', methods=['PUT'])
def update_agent_info(agent_id):
    """Update agent information."""
    try:
        data = request.get_json()
        name = data.get('name')
        age = data.get('age')
        gender = data.get('gender')
        callman.update_agent_info(agent_id, name=name, age=age, gender=gender)
        return jsonify({'message': f'Agent {agent_id} info updated successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agents/<int:agent_id>/status', methods=['PUT'])
def update_agent_status(agent_id):
    """Update an agent's status."""
    try:
        data = request.get_json()
        status = data.get('status')
        if status not in ['offline', 'available', 'on_call']:
            return jsonify({'error': 'Invalid status. Must be: offline, available, or on_call'}), 400
        callman.set_agent_status(agent_id, status)
        return jsonify({'message': f'Agent {agent_id} status updated to {status}'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agents/<int:agent_id>', methods=['DELETE'])
def delete_agent(agent_id):
    """Delete an agent."""
    try:
        success = callman.delete_agent(agent_id)
        if success:
            return jsonify({'message': f'Agent {agent_id} deleted successfully'}), 200
        else:
            return jsonify({'error': f'Agent {agent_id} not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/calls/simulate', methods=['POST'])
def simulate_call():
    """Simulate an incoming call."""
    try:
        agent = callman.get_next_available_agent()
        
        if agent:
            agent_id = agent['agent_id']
            agent_name = agent['name']
            
            callman.log_call(agent_id, 'assigned')
            callman.set_agent_status(agent_id, 'on_call')
            
            return jsonify({
                'message': 'Call assigned',
                'agent': {
                    'id': agent_id,
                    'name': agent_name
                },
                'queued': False
            }), 200
        else:
            # All agents busy, add to queue
            queue_id = callman.add_call_to_queue()
            return jsonify({
                'message': 'No available agents. Call added to queue.',
                'agent': None,
                'queued': True,
                'queue_id': queue_id
            }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/calls/<int:agent_id>/end', methods=['POST'])
def end_call(agent_id):
    """End a call and make agent available."""
    try:
        callman.simulate_end_call(agent_id)
        return jsonify({'message': f'Call ended for agent {agent_id}'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/calls/queue', methods=['GET'])
def get_call_queue():
    """Get all calls waiting in the queue."""
    try:
        queue = callman.get_call_queue()
        return jsonify([dict(call) for call in queue])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/calls/logs', methods=['GET'])
def get_call_logs():
    """Get call logs."""
    try:
        limit = request.args.get('limit', 50, type=int)
        sql = "SELECT * FROM call_logs ORDER BY timestamp DESC LIMIT %s"
        
        with callman.get_db_connection() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                cursor.execute(sql, (limit,))
                logs = cursor.fetchall()
                return jsonify([dict(log) for log in logs])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)


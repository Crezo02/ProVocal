# ProVocal - Call Center Management System

A modern, colorful web frontend for the Call Center Management System with automatic call queue management.

## Features

- ✅ **Agent Management**: Add, delete agents and manage their status (available, on_call, offline)
- ✅ **Call Simulation**: Simulate incoming calls with automatic round-robin assignment
- ✅ **Call Queue**: Automatic queue management - calls are queued when all agents are busy
- ✅ **Auto-Assignment**: Queued calls are automatically assigned when agents become available
- ✅ **Call Logs**: View real-time call logs with timestamps and status
- ✅ **Modern UI**: Beautiful, colorful, professional design with smooth animations
- ✅ **Auto-refresh**: Automatically updates every 10 seconds
- ✅ **ProVocal Branding**: Professional brand identity at the top

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Ensure Database is Running

Make sure your PostgreSQL database is running with the correct credentials (configured in `callman.py`):
- Database: `call_center`
- User: `postgres`
- Password: `SROY`
- Host: `localhost`
- Port: `5432`

### 3. Run the Web Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

### 4. Open in Browser

Navigate to `http://localhost:5000` to access the web interface.

## File Structure

```
├── callman.py          # Backend code with queue and delete functionality
├── app.py              # Flask API server (wraps callman.py functions)
├── templates/
│   └── index.html     # Frontend HTML with ProVocal branding
├── static/
│   ├── style.css      # Colorful professional styling
│   └── script.js      # Frontend JavaScript with event listeners
└── requirements.txt    # Python dependencies
```

## How It Works

- `app.py` imports all functions from `callman.py` and exposes them as REST API endpoints
- The frontend (HTML/CSS/JS) makes HTTP requests to these API endpoints
- All database operations use the existing functions from `callman.py`
- **Your original `callman.py` file remains completely intact**

## API Endpoints

- `GET /api/agents` - Get all agents
- `POST /api/agents` - Add a new agent
- `PUT /api/agents/<id>/status` - Update agent status
- `DELETE /api/agents/<id>` - Delete an agent
- `POST /api/calls/simulate` - Simulate an incoming call
- `POST /api/calls/<agent_id>/end` - End a call
- `GET /api/calls/queue` - Get call queue
- `GET /api/calls/logs` - Get call logs

## Usage

1. **Add Agents**: Click "Add Agent" button to add new agents
2. **Manage Status**: Use the status buttons on each agent card to change their status
3. **Delete Agents**: Click "Delete" button on any agent card (with confirmation)
4. **Simulate Calls**: Click "Simulate Incoming Call" to test the round-robin assignment
5. **End Calls**: When an agent is on a call, click "End Call" to make them available again
6. **View Queue**: See queued calls in the Call Queue section
7. **View Logs**: Call logs automatically appear in the logs section

## Call Queue Feature

- When all agents are busy, incoming calls are automatically added to a queue
- When an agent finishes a call and becomes available, the next queued call is automatically assigned
- Queue shows call position and timestamp
- Queue updates in real-time

## Notes

- The original `callman.py` script can still be run independently
- The web frontend simply provides a user-friendly interface to the same functions
- All database operations remain the same
- 15 agents are created automatically: "agent 1" through "agent 15"













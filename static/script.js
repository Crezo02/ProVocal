// API Base URL
const API_BASE = '/api';

// Notification system
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideIn 0.3s reverse';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Load and display agents
async function loadAgents() {
    try {
        const response = await fetch(`${API_BASE}/agents`);
        const agents = await response.json();
        
        const agentsList = document.getElementById('agents-list');
        agentsList.innerHTML = '';

        if (agents.length === 0) {
            agentsList.innerHTML = '<p style="text-align: center; color: #6c757d; padding: 20px;">No agents found. Add your first agent!</p>';
            return;
        }

        agents.forEach(agent => {
            const agentCard = document.createElement('div');
            agentCard.className = 'agent-card';
            
            // Normalize status for comparison
            const normalizedStatus = (agent.status || '').toLowerCase().trim();
            const statusClass = `status-${normalizedStatus.replace('_', '-').replace(' ', '-')}`;
            const statusDisplay = normalizedStatus.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
            const isOnCall = normalizedStatus === 'on_call' || normalizedStatus === 'on call';
            
            // Create card structure
            agentCard.innerHTML = `
                <h3>${agent.name}</h3>
                <div class="agent-id">ID: ${agent.agent_id}</div>
                <div class="agent-status ${statusClass}">${statusDisplay}</div>
                <div class="agent-actions">
                    <button class="btn btn-success btn-small btn-status-available" data-agent-id="${agent.agent_id}" data-status="available" ${normalizedStatus === 'available' ? 'disabled style="opacity: 0.5; cursor: not-allowed;"' : ''}>
                        Available
                    </button>
                    <button class="btn btn-warning btn-small btn-status-oncall" data-agent-id="${agent.agent_id}" data-status="on_call" ${isOnCall ? 'disabled style="opacity: 0.5; cursor: not-allowed;"' : ''}>
                        On Call
                    </button>
                    <button class="btn btn-secondary btn-small btn-status-offline" data-agent-id="${agent.agent_id}" data-status="offline" ${normalizedStatus === 'offline' ? 'disabled style="opacity: 0.5; cursor: not-allowed;"' : ''}>
                        Offline
                    </button>
                    ${isOnCall ? `<button class="btn btn-danger btn-small btn-end-call" data-agent-id="${agent.agent_id}">End Call</button>` : ''}
                    <button class="btn btn-info btn-small btn-agent-info" data-agent-id="${agent.agent_id}" data-agent-name="${agent.name.replace(/"/g, '&quot;')}" data-agent-age="${agent.age || ''}" data-agent-gender="${agent.gender || ''}" title="Agent Information">
                        ℹ️ Info
                    </button>
                    <button class="btn btn-danger btn-small btn-delete-agent" data-agent-id="${agent.agent_id}" data-agent-name="${agent.name.replace(/"/g, '&quot;')}" title="Delete Agent">
                        🗑️ Delete
                    </button>
                </div>
            `;
            
            // Add event listeners
            const statusButtons = agentCard.querySelectorAll('[class*="btn-status"]');
            statusButtons.forEach(btn => {
                btn.addEventListener('click', (e) => {
                    const agentId = parseInt(e.target.dataset.agentId);
                    const status = e.target.dataset.status;
                    updateAgentStatus(agentId, status);
                });
            });
            
            const endCallBtn = agentCard.querySelector('.btn-end-call');
            if (endCallBtn) {
                endCallBtn.addEventListener('click', (e) => {
                    const agentId = parseInt(e.target.dataset.agentId);
                    endCall(agentId);
                });
            }
            
            const infoBtn = agentCard.querySelector('.btn-agent-info');
            if (infoBtn) {
                infoBtn.addEventListener('click', (e) => {
                    const agentId = parseInt(e.target.dataset.agentId);
                    const agentName = e.target.dataset.agentName;
                    const agentAge = e.target.dataset.agentAge;
                    const agentGender = e.target.dataset.agentGender;
                    showAgentInfo(agentId, agentName, agentAge, agentGender);
                });
            }
            
            const deleteBtn = agentCard.querySelector('.btn-delete-agent');
            if (deleteBtn) {
                deleteBtn.addEventListener('click', (e) => {
                    const agentId = parseInt(e.target.dataset.agentId);
                    const agentName = e.target.dataset.agentName;
                    deleteAgent(agentId, agentName);
                });
            }
            
            agentsList.appendChild(agentCard);
        });
    } catch (error) {
        console.error('Error loading agents:', error);
        showNotification('Failed to load agents', 'error');
    }
}

// Format date to Bangalore timezone (IST - UTC+5:30)
function formatBangaloreTime(dateString) {
    if (!dateString) return 'N/A';
    try {
        const date = new Date(dateString);
        
        // Use Intl.DateTimeFormat to format in IST (Asia/Kolkata)
        const formatter = new Intl.DateTimeFormat('en-IN', {
            timeZone: 'Asia/Kolkata',
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        });
        
        const parts = formatter.formatToParts(date);
        const day = parts.find(p => p.type === 'day').value;
        const month = parts.find(p => p.type === 'month').value;
        const year = parts.find(p => p.type === 'year').value;
        const hour = parts.find(p => p.type === 'hour').value;
        const minute = parts.find(p => p.type === 'minute').value;
        const second = parts.find(p => p.type === 'second').value;
        
        return `${day}/${month}/${year}, ${hour}:${minute}:${second} IST`;
    } catch (error) {
        console.error('Error formatting date:', error);
        return 'Invalid Date';
    }
}

// Load and display call logs
async function loadCallLogs() {
    try {
        const response = await fetch(`${API_BASE}/calls/logs?limit=20`);
        
        if (!response.ok) {
            console.error('Failed to load call logs:', response.status, response.statusText);
            const logsContainer = document.getElementById('call-logs');
            logsContainer.innerHTML = '<p style="text-align: center; color: #dc3545; padding: 20px;">Error loading call logs. Please check the console.</p>';
            return;
        }
        
        const logs = await response.json();
        const logsContainer = document.getElementById('call-logs');
        logsContainer.innerHTML = '';

        if (!logs || logs.length === 0) {
            logsContainer.innerHTML = '<p style="text-align: center; color: #6c757d; padding: 20px;">No call logs yet.</p>';
            return;
        }

        logs.forEach(log => {
            const logDiv = document.createElement('div');
            logDiv.className = `call-log ${log.call_status}`;
            
            const timestamp = formatBangaloreTime(log.timestamp);
            const statusClass = log.call_status === 'assigned' ? 'success' : 'error';
            
            logDiv.innerHTML = `
                <div class="log-info">
                    <span class="log-id">Call #${log.call_id}</span>
                    <span class="log-status ${statusClass}">${log.call_status.toUpperCase()}</span>
                    <div class="log-time">${timestamp}</div>
                    ${log.assigned_agent_id ? `<div style="margin-top: 5px; color: #667eea;">Agent ID: ${log.assigned_agent_id}</div>` : ''}
                </div>
            `;
            
            logsContainer.appendChild(logDiv);
        });
    } catch (error) {
        console.error('Error loading call logs:', error);
        const logsContainer = document.getElementById('call-logs');
        if (logsContainer) {
            logsContainer.innerHTML = `<p style="text-align: center; color: #dc3545; padding: 20px;">Error: ${error.message}</p>`;
        }
        showNotification('Failed to load call logs', 'error');
    }
}

// Add agent
async function addAgent(event) {
    event.preventDefault();
    const name = document.getElementById('agent-name').value.trim();
    const age = document.getElementById('agent-age').value;
    const gender = document.getElementById('agent-gender').value;
    
    if (!name) {
        showNotification('Please enter an agent name', 'error');
        return;
    }

    try {
        const requestBody = {
            name: name,
            age: age ? parseInt(age) : null,
            gender: gender || null
        };

        const response = await fetch(`${API_BASE}/agents`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });

        const data = await response.json();

        console.log('Response status:', response.status);
        console.log('Response data:', data);

        if (response.ok) {
            showNotification(`Agent "${name}" added successfully!`, 'success');
            closeAddAgentModal();
            // Reset form
            document.getElementById('agent-name').value = '';
            document.getElementById('agent-age').value = '';
            document.getElementById('agent-gender').value = '';
            loadAgents();
        } else {
            const errorMsg = data.error || `Failed to add agent (Status: ${response.status})`;
            console.error('Add agent error:', errorMsg);
            showNotification(errorMsg, 'error');
        }
    } catch (error) {
        console.error('Error adding agent:', error);
        showNotification(`Failed to add agent: ${error.message}`, 'error');
    }
}

// Update agent status
async function updateAgentStatus(agentId, status) {
    try {
        const response = await fetch(`${API_BASE}/agents/${agentId}/status`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ status })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification(`Agent status updated to ${status.replace('_', ' ')}`, 'success');
            loadAgents();
            // When agent becomes available, check queue for auto-assignment
            if (status === 'available') {
                setTimeout(() => {
                    loadCallQueue();
                    loadCallLogs();
                }, 500);
            }
        } else {
            showNotification(data.error || 'Failed to update agent status', 'error');
        }
    } catch (error) {
        console.error('Error updating agent status:', error);
        showNotification('Failed to update agent status', 'error');
    }
}

// Delete agent
async function deleteAgent(agentId, agentName) {
    console.log('Delete agent called:', agentId, agentName);
    
    // Confirmation dialog
    if (!confirm(`Are you sure you want to delete agent "${agentName}" (ID: ${agentId})? This action cannot be undone.`)) {
        console.log('Delete cancelled by user');
        return;
    }

    try {
        console.log('Sending DELETE request to:', `${API_BASE}/agents/${agentId}`);
        const response = await fetch(`${API_BASE}/agents/${agentId}`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        console.log('Response status:', response.status);
        const data = await response.json();
        console.log('Response data:', data);

        if (response.ok) {
            showNotification(`Agent "${agentName}" deleted successfully`, 'success');
            loadAgents();
            loadCallQueue(); // Refresh queue in case agent was handling calls
        } else {
            const errorMsg = data.error || `Failed to delete agent (Status: ${response.status})`;
            console.error('Delete agent error:', errorMsg);
            showNotification(errorMsg, 'error');
        }
    } catch (error) {
        console.error('Error deleting agent:', error);
        showNotification(`Failed to delete agent: ${error.message}`, 'error');
    }
}

// Make deleteAgent globally accessible
window.deleteAgent = deleteAgent;

// Load and display call queue
async function loadCallQueue() {
    try {
        const response = await fetch(`${API_BASE}/calls/queue`);
        
        if (!response.ok) {
            console.error('Failed to load call queue:', response.status, response.statusText);
            const queueContainer = document.getElementById('call-queue');
            if (queueContainer) {
                queueContainer.innerHTML = '<p style="text-align: center; color: #dc3545; padding: 20px;">Error loading queue. Please check the console.</p>';
            }
            const queueCount = document.getElementById('queue-count');
            if (queueCount) {
                queueCount.textContent = '0';
                queueCount.className = 'badge empty';
            }
            return;
        }
        
        const queue = await response.json();
        const queueContainer = document.getElementById('call-queue');
        const queueCount = document.getElementById('queue-count');
        
        if (!queueContainer || !queueCount) {
            console.error('Queue container elements not found');
            return;
        }
        
        queueContainer.innerHTML = '';
        
        if (!queue || queue.length === 0) {
            queueContainer.innerHTML = '<p style="text-align: center; color: #6c757d; padding: 20px;">No calls in queue.</p>';
            queueCount.textContent = '0';
            queueCount.className = 'badge empty';
        } else {
            queueCount.textContent = queue.length;
            queueCount.className = 'badge';
            
            queue.forEach((call, index) => {
                const queueItem = document.createElement('div');
                queueItem.className = 'queue-item';
                
                const timestamp = formatBangaloreTime(call.timestamp);
                
                queueItem.innerHTML = `
                    <div class="queue-info">
                        <div class="queue-id">Queue Call #${call.queue_id}</div>
                        <div class="queue-time">Queued at: ${timestamp}</div>
                    </div>
                    <div class="queue-position">#${index + 1}</div>
                `;
                
                queueContainer.appendChild(queueItem);
            });
        }
    } catch (error) {
        console.error('Error loading call queue:', error);
        const queueContainer = document.getElementById('call-queue');
        if (queueContainer) {
            queueContainer.innerHTML = `<p style="text-align: center; color: #dc3545; padding: 20px;">Error: ${error.message}</p>`;
        }
    }
}

// Simulate incoming call
async function simulateCall() {
    try {
        const response = await fetch(`${API_BASE}/calls/simulate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (response.ok) {
            if (data.agent) {
                showNotification(`📞 Call assigned to ${data.agent.name} (ID: ${data.agent.id})!`, 'success');
            } else if (data.queued) {
                showNotification(`📞 No available agents. Call #${data.queue_id} added to queue.`, 'info');
            } else {
                showNotification('📞 No available agents. Call missed.', 'error');
            }
            loadAgents();
            loadCallLogs();
            loadCallQueue();
        } else {
            showNotification(data.error || 'Failed to simulate call', 'error');
        }
    } catch (error) {
        console.error('Error simulating call:', error);
        showNotification('Failed to simulate call', 'error');
    }
}

// End call
async function endCall(agentId) {
    try {
        const response = await fetch(`${API_BASE}/calls/${agentId}/end`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (response.ok) {
            showNotification(`Call ended. Agent ${agentId} is now available.`, 'success');
            loadAgents();
            loadCallLogs();
            loadCallQueue(); // Check if any queued calls were assigned
        } else {
            showNotification(data.error || 'Failed to end call', 'error');
        }
    } catch (error) {
        console.error('Error ending call:', error);
        showNotification('Failed to end call', 'error');
    }
}

// Refresh call queue
function refreshQueue() {
    loadCallQueue();
    showNotification('Call queue refreshed', 'info');
}

// Refresh call logs
function refreshLogs() {
    loadCallLogs();
    showNotification('Call logs refreshed', 'info');
}

// Show agent info modal
function showAgentInfo(agentId, agentName, agentAge, agentGender) {
    const modal = document.getElementById('agent-info-modal');
    const nameElement = document.getElementById('info-agent-name');
    const idElement = document.getElementById('info-agent-id');
    const ageElement = document.getElementById('info-agent-age');
    const genderElement = document.getElementById('info-agent-gender');
    
    nameElement.textContent = agentName || 'N/A';
    idElement.textContent = agentId || 'N/A';
    ageElement.textContent = agentAge || 'Not set';
    genderElement.textContent = agentGender || 'Not set';
    
    modal.style.display = 'block';
}

// Modal functions
function showAddAgentModal() {
    document.getElementById('add-agent-modal').style.display = 'block';
}

function closeAddAgentModal() {
    document.getElementById('add-agent-modal').style.display = 'none';
    // Reset form when closing
    document.getElementById('agent-name').value = '';
    document.getElementById('agent-age').value = '';
    document.getElementById('agent-gender').value = '';
}

function closeAgentInfoModal() {
    document.getElementById('agent-info-modal').style.display = 'none';
}

// Close modal when clicking outside
window.onclick = function(event) {
    const addModal = document.getElementById('add-agent-modal');
    const infoModal = document.getElementById('agent-info-modal');
    if (event.target === addModal) {
        closeAddAgentModal();
    }
    if (event.target === infoModal) {
        closeAgentInfoModal();
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('Page loaded, initializing...');
    loadAgents();
    
    // Load logs and queue with a small delay to ensure DOM is ready
    setTimeout(() => {
        loadCallLogs();
        loadCallQueue();
    }, 100);
    
    // Auto-refresh every 10 seconds
    setInterval(() => {
        loadAgents();
        loadCallLogs();
        loadCallQueue();
    }, 10000);
});


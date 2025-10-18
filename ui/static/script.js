// API Base URL
const API_BASE = 'http://localhost:8000/api';

// Auto-refresh interval (5 seconds)
let autoRefreshInterval = null;

// Current supervisor ID (in production, this would come from authentication)
const SUPERVISOR_ID = 'supervisor_' + Math.random().toString(36).substr(2, 9);

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    refreshData();
    // Auto-refresh disabled - use manual refresh button instead
    // startAutoRefresh();
});

// Tab Management
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Remove active from all buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab
    document.getElementById(`${tabName}-tab`).classList.add('active');
    
    // Activate button
    event.target.classList.add('active');
    
    // Load data for the tab
    if (tabName === 'pending') {
        loadPendingRequests();
    } else if (tabName === 'history') {
        loadHistory();
    } else if (tabName === 'knowledge') {
        loadKnowledge();
    }
}

// Auto-refresh
function startAutoRefresh() {
    autoRefreshInterval = setInterval(() => {
        refreshData();
    }, 5000);
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }
}

// Refresh all data
async function refreshData() {
    await Promise.all([
        loadStatistics(),
        loadPendingRequests()
    ]);
}

// Load Statistics
async function loadStatistics() {
    try {
        const response = await fetch(`${API_BASE}/statistics`);
        const data = await response.json();
        
        document.getElementById('pending-count').textContent = data.help_requests.pending;
        document.getElementById('resolved-count').textContent = data.help_requests.resolved;
        document.getElementById('knowledge-count').textContent = data.knowledge_base.total_entries;
        document.getElementById('pending-badge').textContent = data.help_requests.pending;
    } catch (error) {
        console.error('Error loading statistics:', error);
    }
}

// Load Pending Requests
async function loadPendingRequests() {
    const container = document.getElementById('pending-requests');
    container.innerHTML = '<div class="loading">Loading pending requests...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/help-requests/pending`);
        const requests = await response.json();
        
        if (requests.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-text">No pending requests! Great job!</div>
                </div>
            `;
            return;
        }
        
        container.innerHTML = requests.map(request => renderPendingRequest(request)).join('');
    } catch (error) {
        console.error('Error loading pending requests:', error);
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-text">Error loading requests</div>
            </div>
        `;
    }
}

// Render Pending Request Card
function renderPendingRequest(request) {
    const createdAt = new Date(request.created_at);
    const timeoutAt = new Date(request.timeout_at);
    const now = new Date();
    const timeRemaining = Math.max(0, Math.floor((timeoutAt - now) / 1000 / 60));
    
    return `
        <div class="request-card pending" id="request-${request.id}">
            <div class="request-header">
                <span class="request-id">Request #${request.id}</span>
                <span class="status-badge pending">Pending (${timeRemaining}m remaining)</span>
            </div>
            
            <div class="request-question">${escapeHtml(request.question)}</div>
            
            <div class="request-meta">
                <div class="meta-item">
                    <span>Phone:</span>
                    <span>${escapeHtml(request.caller_phone)}</span>
                </div>
                <div class="meta-item">
                    <span>Time:</span>
                    <span>${formatTime(createdAt)}</span>
                </div>
            </div>
            
            ${request.context ? `
                <div class="request-context">
                    <strong>Context:</strong> ${escapeHtml(request.context)}
                </div>
            ` : ''}
            
            <div class="answer-form">
                <form onsubmit="submitAnswer(event, ${request.id})">
                    <div class="form-group">
                        <label>Your Answer</label>
                        <textarea id="answer-${request.id}" required placeholder="Provide a helpful answer to the customer's question..."></textarea>
                    </div>
                    <div class="form-actions">
                        <button type="submit" class="btn btn-success">Submit Answer</button>
                        <button type="button" onclick="markUnresolved(${request.id})" class="btn btn-danger">Mark Unresolved</button>
                    </div>
                </form>
            </div>
        </div>
    `;
}

// Submit Answer
async function submitAnswer(event, requestId) {
    event.preventDefault();
    
    const answer = document.getElementById(`answer-${requestId}`).value;
    
    if (!answer.trim()) {
        alert('Please provide an answer');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/help-requests/${requestId}/answer`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                answer: answer,
                supervisor_id: SUPERVISOR_ID
            })
        });
        
        if (response.ok) {
            showNotification('Answer submitted successfully! Customer has been notified.', 'success');
            await refreshData();
        } else {
            const error = await response.json();
            showNotification(`Error: ${error.detail}`, 'error');
        }
    } catch (error) {
        console.error('Error submitting answer:', error);
        showNotification('Failed to submit answer', 'error');
    }
}

// Mark Unresolved
async function markUnresolved(requestId) {
    if (!confirm('Are you sure you want to mark this as unresolved?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/help-requests/${requestId}/unresolved`, {
            method: 'POST'
        });
        
        if (response.ok) {
            showNotification('Request marked as unresolved', 'success');
            await refreshData();
        } else {
            showNotification('Failed to mark as unresolved', 'error');
        }
    } catch (error) {
        console.error('Error marking unresolved:', error);
        showNotification('Failed to mark as unresolved', 'error');
    }
}

// Load History
async function loadHistory() {
    const container = document.getElementById('history-requests');
    const statusFilter = document.getElementById('status-filter').value;
    
    container.innerHTML = '<div class="loading">Loading history...</div>';
    
    try {
        let url = `${API_BASE}/help-requests`;
        if (statusFilter) {
            url += `?status=${statusFilter}`;
        }
        
        const response = await fetch(url);
        const requests = await response.json();
        
        if (requests.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-text">No requests found</div>
                </div>
            `;
            return;
        }
        
        container.innerHTML = requests.map(request => renderHistoryRequest(request)).join('');
    } catch (error) {
        console.error('Error loading history:', error);
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-text">Error loading history</div>
            </div>
        `;
    }
}

// Render History Request Card
function renderHistoryRequest(request) {
    const createdAt = new Date(request.created_at);
    const resolvedAt = request.resolved_at ? new Date(request.resolved_at) : null;
    const resolutionTime = resolvedAt ? Math.floor((resolvedAt - createdAt) / 1000 / 60) : null;
    
    return `
        <div class="request-card ${request.status}">
            <div class="request-header">
                <span class="request-id">Request #${request.id}</span>
                <span class="status-badge ${request.status}">${request.status}</span>
            </div>
            
            <div class="request-question">${escapeHtml(request.question)}</div>
            
            <div class="request-meta">
                <div class="meta-item">
                    <span>Phone:</span>
                    <span>${escapeHtml(request.caller_phone)}</span>
                </div>
                <div class="meta-item">
                    <span>Time:</span>
                    <span>${formatTime(createdAt)}</span>
                </div>
                ${resolutionTime !== null ? `
                    <div class="meta-item">
                        <span>Resolved:</span>
                        <span>${resolutionTime}m</span>
                    </div>
                ` : ''}
            </div>
            
            ${request.supervisor_answer ? `
                <div class="request-context">
                    <strong>Answer:</strong> ${escapeHtml(request.supervisor_answer)}
                </div>
            ` : ''}
            
            ${request.supervisor_id ? `
                <div class="request-meta">
                    <div class="meta-item">
                        <span>Answered by:</span>
                        <span>${escapeHtml(request.supervisor_id)}</span>
                    </div>
                </div>
            ` : ''}
        </div>
    `;
}

// Load Knowledge Base
async function loadKnowledge() {
    const container = document.getElementById('knowledge-list');
    container.innerHTML = '<div class="loading">Loading knowledge base...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/knowledge`);
        const entries = await response.json();
        
        if (entries.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-text">No knowledge entries yet</div>
                </div>
            `;
            return;
        }
        
        container.innerHTML = entries.map(entry => renderKnowledgeCard(entry)).join('');
    } catch (error) {
        console.error('Error loading knowledge:', error);
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-text">Error loading knowledge base</div>
            </div>
        `;
    }
}

// Render Knowledge Card
function renderKnowledgeCard(entry) {
    const createdAt = new Date(entry.created_at);
    const sourceLabel = entry.source === 'supervisor' ? 'Supervisor' : entry.source === 'initial' ? 'Initial' : 'Manual';
    
    return `
        <div class="knowledge-card">
            <div class="knowledge-header">
                ${entry.category ? `<span class="knowledge-category">${escapeHtml(entry.category)}</span>` : ''}
                <span class="knowledge-source">${sourceLabel}</span>
            </div>
            
            <div class="knowledge-question">${escapeHtml(entry.question)}</div>
            <div class="knowledge-answer">${escapeHtml(entry.answer)}</div>
            
            <div class="knowledge-meta">
                <div>
                    <span>Used ${entry.times_used} times</span>
                </div>
                <div>
                    <span>Added ${formatDate(createdAt)}</span>
                </div>
            </div>
            
            <div class="knowledge-actions">
                <button onclick="editKnowledge(${entry.id})" class="btn btn-secondary" style="font-size: 12px;">Edit</button>
                <button onclick="deleteKnowledge(${entry.id})" class="btn btn-danger" style="font-size: 12px;">Delete</button>
            </div>
        </div>
    `;
}

// Add Knowledge Form
function showAddKnowledgeForm() {
    document.getElementById('add-knowledge-form').style.display = 'flex';
}

function hideAddKnowledgeForm() {
    document.getElementById('add-knowledge-form').style.display = 'none';
    document.getElementById('new-question').value = '';
    document.getElementById('new-answer').value = '';
    document.getElementById('new-category').value = '';
}

async function addKnowledge(event) {
    event.preventDefault();
    
    const question = document.getElementById('new-question').value;
    const answer = document.getElementById('new-answer').value;
    const category = document.getElementById('new-category').value || null;
    
    try {
        const response = await fetch(`${API_BASE}/knowledge`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                question,
                answer,
                category,
                source: 'manual'
            })
        });
        
        if (response.ok) {
            showNotification('Knowledge added successfully!', 'success');
            hideAddKnowledgeForm();
            await loadKnowledge();
        } else {
            showNotification('Failed to add knowledge', 'error');
        }
    } catch (error) {
        console.error('Error adding knowledge:', error);
        showNotification('Failed to add knowledge', 'error');
    }
}

// Edit Knowledge (placeholder - could be expanded)
function editKnowledge(entryId) {
    alert('Edit functionality - would open a modal similar to add form');
    // In a full implementation, this would open a modal with the entry data pre-filled
}

// Delete Knowledge
async function deleteKnowledge(entryId) {
    if (!confirm('Are you sure you want to delete this knowledge entry?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/knowledge/${entryId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            showNotification('Knowledge deleted successfully', 'success');
            await loadKnowledge();
        } else {
            showNotification('Failed to delete knowledge', 'error');
        }
    } catch (error) {
        console.error('Error deleting knowledge:', error);
        showNotification('Failed to delete knowledge', 'error');
    }
}

// Utility Functions
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatTime(date) {
    return date.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatDate(date) {
    return date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric'
    });
}

function showNotification(message, type) {
    // Simple notification - could be replaced with a toast library
    const bgColor = type === 'success' ? '#48bb78' : '#e53e3e';
    
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${bgColor};
        color: white;
        padding: 15px 25px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
        z-index: 10000;
        animation: slideIn 0.3s ease-out;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 3000);
}

// Add slideOut animation
const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        from {
            opacity: 1;
            transform: translateX(0);
        }
        to {
            opacity: 0;
            transform: translateX(100px);
        }
    }
`;
document.head.appendChild(style);


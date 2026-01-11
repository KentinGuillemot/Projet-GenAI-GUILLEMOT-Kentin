// API Base URL
const API_BASE = '';

// State
let currentSession = null;
let isDarkMode = localStorage.getItem('darkMode') === 'true';

// DOM Elements
const elements = {
    queryInput: document.getElementById('query-input'),
    includeReview: document.getElementById('include-review'),
    submitBtn: document.getElementById('submit-query'),
    workflowSection: document.getElementById('workflow-section'),
    resultsSection: document.getElementById('results-section'),
    responseTabs: document.getElementById('response-tabs'),
    responseContent: document.getElementById('response-content'),
    reviewTabs: document.getElementById('review-tabs'),
    reviewContent: document.getElementById('review-content'),
    chairmanResponse: document.getElementById('chairman-response'),
    metricsGrid: document.getElementById('metrics-grid'),
    themeToggle: document.getElementById('theme-toggle'),
    healthCheck: document.getElementById('health-check'),
    statusModal: document.getElementById('status-modal'),
    closeModal: document.getElementById('close-modal'),
    modelStatusList: document.getElementById('model-status-list'),
    toastContainer: document.getElementById('toast-container')
};

// Initialize theme
function initTheme() {
    if (isDarkMode) {
        document.documentElement.setAttribute('data-theme', 'dark');
        elements.themeToggle.querySelector('.theme-icon').textContent = '☀️';
    }
}

// Toggle theme
function toggleTheme() {
    isDarkMode = !isDarkMode;
    localStorage.setItem('darkMode', isDarkMode);
    
    if (isDarkMode) {
        document.documentElement.setAttribute('data-theme', 'dark');
        elements.themeToggle.querySelector('.theme-icon').textContent = '☀️';
    } else {
        document.documentElement.removeAttribute('data-theme');
        elements.themeToggle.querySelector('.theme-icon').textContent = '🌙';
    }
}

// Show toast notification
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    elements.toastContainer.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// Update workflow progress
function updateWorkflowProgress(stage) {
    elements.workflowSection.classList.remove('hidden');
    
    const steps = document.querySelectorAll('.workflow-step');
    const connectors = document.querySelectorAll('.workflow-connector');
    
    steps.forEach((step, index) => {
        const stepNum = index + 1;
        step.classList.remove('active', 'completed');
        
        if (stepNum < stage) {
            step.classList.add('completed');
        } else if (stepNum === stage) {
            step.classList.add('active');
        }
    });
    
    connectors.forEach((conn, index) => {
        conn.classList.remove('active');
        if (index < stage - 1) {
            conn.classList.add('active');
        }
    });
}

// Generate response tabs
function generateResponseTabs(responses) {
    elements.responseTabs.innerHTML = '';
    elements.responseContent.innerHTML = '';
    
    responses.forEach((response, index) => {
        // Create tab
        const tab = document.createElement('button');
        tab.className = `tab ${index === 0 ? 'active' : ''}`;
        tab.textContent = response.model_name;
        tab.onclick = () => switchTab('response', index);
        elements.responseTabs.appendChild(tab);
        
        // Create content
        const pane = document.createElement('div');
        pane.className = `tab-pane ${index === 0 ? 'active' : ''}`;
        pane.id = `response-pane-${index}`;
        pane.innerHTML = `
            <div class="response-card">
                <div class="response-header">
                    <span class="model-name">${response.model_name}</span>
                    <div class="response-meta">
                        <span>⏱️ ${response.latency_ms.toFixed(0)}ms</span>
                        ${response.token_count ? `<span>📝 ~${response.token_count} tokens</span>` : ''}
                    </div>
                </div>
                <div class="response-body">${escapeHtml(response.response)}</div>
            </div>
        `;
        elements.responseContent.appendChild(pane);
    });
}

// Generate review tabs
function generateReviewTabs(reviews) {
    if (!reviews || reviews.length === 0) {
        document.getElementById('stage2-panel').classList.add('hidden');
        return;
    }
    
    document.getElementById('stage2-panel').classList.remove('hidden');
    elements.reviewTabs.innerHTML = '';
    elements.reviewContent.innerHTML = '';
    
    reviews.forEach((review, index) => {
        // Create tab
        const tab = document.createElement('button');
        tab.className = `tab ${index === 0 ? 'active' : ''}`;
        tab.textContent = review.reviewer_model;
        tab.onclick = () => switchTab('review', index);
        elements.reviewTabs.appendChild(tab);
        
        // Generate ranking list
        const sortedRankings = Object.entries(review.rankings)
            .sort((a, b) => a[1] - b[1]);
        
        let rankingHtml = '<ul class="ranking-list">';
        sortedRankings.forEach(([name, rank], i) => {
            const positionClass = i === 0 ? 'gold' : i === 1 ? 'silver' : i === 2 ? 'bronze' : '';
            rankingHtml += `
                <li class="ranking-item">
                    <span class="ranking-position ${positionClass}">${i+1}</span>
                    <span>${name}</span>
                </li>
            `;
        });
        rankingHtml += '</ul>';
        
        // Create content
        const pane = document.createElement('div');
        pane.className = `tab-pane ${index === 0 ? 'active' : ''}`;
        pane.id = `review-pane-${index}`;
        pane.innerHTML = `
            <div class="response-card">
                <div class="response-header">
                    <span class="model-name">Review by ${review.reviewer_model}</span>
                    <div class="response-meta">
                        <span>⏱️ ${review.latency_ms.toFixed(0)}ms</span>
                    </div>
                </div>
                <h4 style="margin: 12px 0 8px; font-size: 14px; color: var(--text-secondary);">Rankings:</h4>
                ${rankingHtml}
                <h4 style="margin: 16px 0 8px; font-size: 14px; color: var(--text-secondary);">Reasoning:</h4>
                <div class="response-body">${escapeHtml(review.reasoning)}</div>
            </div>
        `;
        elements.reviewContent.appendChild(pane);
    });
}

// Generate chairman response
function generateChairmanResponse(chairmanResponse) {
    if (!chairmanResponse) {
        document.getElementById('stage3-panel').classList.add('hidden');
        return;
    }
    
    document.getElementById('stage3-panel').classList.remove('hidden');
    elements.chairmanResponse.innerHTML = `
        <div class="chairman-answer">
            <h4>Final Answer</h4>
            <p>${escapeHtml(chairmanResponse.final_answer)}</p>
        </div>
        <div class="chairman-summary">
            <h4>Synthesis Summary (by ${chairmanResponse.model_name})</h4>
            <p>${escapeHtml(chairmanResponse.summary)}</p>
            <div class="response-meta" style="margin-top: 12px;">
                <span>⏱️ ${chairmanResponse.latency_ms.toFixed(0)}ms</span>
            </div>
        </div>
    `;
}

// Generate metrics
function generateMetrics(session) {
    const totalResponses = session.responses.length;
    const avgLatency = session.responses.reduce((sum, r) => sum + r.latency_ms, 0) / totalResponses;
    const totalLatency = session.total_latency_ms;
    
    elements.metricsGrid.innerHTML = `
        <div class="metric-card">
            <div class="metric-value">${totalResponses}</div>
            <div class="metric-label">Council Members</div>
        </div>
        <div class="metric-card latency">
            <div class="metric-value">${(avgLatency / 1000).toFixed(1)}s</div>
            <div class="metric-label">Avg Response Time</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">${session.reviews.length}</div>
            <div class="metric-label">Reviews</div>
        </div>
        <div class="metric-card latency">
            <div class="metric-value">${(totalLatency / 1000).toFixed(1)}s</div>
            <div class="metric-label">Total Processing Time</div>
        </div>
    `;
}

// Switch tab
function switchTab(type, index) {
    const tabContainer = type === 'response' ? elements.responseTabs : elements.reviewTabs;
    const contentContainer = type === 'response' ? elements.responseContent : elements.reviewContent;
    
    // Update tabs
    tabContainer.querySelectorAll('.tab').forEach((tab, i) => {
        tab.classList.toggle('active', i === index);
    });
    
    // Update content
    contentContainer.querySelectorAll('.tab-pane').forEach((pane, i) => {
        pane.classList.toggle('active', i === index);
    });
}

// Toggle panel collapse
function setupPanelToggle() {
    document.querySelectorAll('.panel-header').forEach(header => {
        header.onclick = () => {
            header.parentElement.classList.toggle('collapsed');
        };
    });
}

// Submit query
async function submitQuery() {
    const query = elements.queryInput.value.trim();
    if (!query) {
        showToast('Please enter a query', 'error');
        return;
    }
    
    const includeReview = elements.includeReview.checked;
    
    // Update UI state
    elements.submitBtn.disabled = true;
    elements.submitBtn.querySelector('.btn-text').textContent = 'Processing...';
    elements.submitBtn.querySelector('.btn-loader').classList.remove('hidden');
    elements.resultsSection.classList.add('hidden');
    
    try {
        // Start workflow visualization
        updateWorkflowProgress(1);
        showToast('Stage 1: Collecting council opinions...', 'info');
        
        // Make API request
        const response = await fetch(`${API_BASE}/api/council/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                query: query,
                include_review: includeReview
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to process query');
        }
        
        currentSession = await response.json();
        
        // Update workflow based on what was completed
        if (currentSession.responses.length > 0) {
            updateWorkflowProgress(2);
        }
        if (currentSession.reviews.length > 0) {
            updateWorkflowProgress(3);
        }
        if (currentSession.chairman_response) {
            updateWorkflowProgress(4); // All completed
        }
        
        // Display results
        elements.resultsSection.classList.remove('hidden');
        generateResponseTabs(currentSession.responses);
        generateReviewTabs(currentSession.reviews);
        generateChairmanResponse(currentSession.chairman_response);
        generateMetrics(currentSession);
        
        showToast('Council deliberation complete!', 'success');
        
    } catch (error) {
        console.error('Error:', error);
        showToast(error.message, 'error');
    } finally {
        elements.submitBtn.disabled = false;
        elements.submitBtn.querySelector('.btn-text').textContent = 'Start Council';
        elements.submitBtn.querySelector('.btn-loader').classList.add('hidden');
    }
}

// Check model health
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/api/health`);
        const data = await response.json();
        
        // Update status dot
        const statusDot = elements.healthCheck.querySelector('.status-dot');
        const allAvailable = data.models.every(m => m.status === 'available');
        statusDot.classList.toggle('error', !allAvailable);
        
        // Show modal with status
        elements.modelStatusList.innerHTML = '';
        data.models.forEach(model => {
            const item = document.createElement('div');
            item.className = 'model-status-item';
            item.innerHTML = `
                <span class="model-status-name">${model.model_name}</span>
                <span class="model-status-badge ${model.status}">${model.status}</span>
            `;
            elements.modelStatusList.appendChild(item);
        });
        
        elements.statusModal.classList.remove('hidden');
        
    } catch (error) {
        showToast('Failed to check model status. Is Ollama running?', 'error');
    }
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    setupPanelToggle();
    
    elements.themeToggle.onclick = toggleTheme;
    elements.submitBtn.onclick = submitQuery;
    elements.healthCheck.onclick = checkHealth;
    elements.closeModal.onclick = () => elements.statusModal.classList.add('hidden');
    
    // Close modal on outside click
    elements.statusModal.onclick = (e) => {
        if (e.target === elements.statusModal) {
            elements.statusModal.classList.add('hidden');
        }
    };
    
    // Submit on Ctrl+Enter
    elements.queryInput.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            submitQuery();
        }
    });
});

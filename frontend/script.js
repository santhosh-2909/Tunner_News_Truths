/**
 * Advanced frontend workspace for fake news detection.
 * Keeps compatibility with the existing FastAPI backend.
 */

const API_BASE = `${window.location.origin}/api/v1`;
const HISTORY_KEY = 'fake-news-detector-history';
const SCORE_CIRCUMFERENCE = 2 * Math.PI * 48;

const messageInput = document.getElementById('message-input');
const analyzeBtn = document.getElementById('analyze-btn');
const pasteSampleBtn = document.getElementById('paste-sample-btn');
const clearBtn = document.getElementById('clear-btn');
const reanalyzeBtn = document.getElementById('reanalyze-btn');
const copySummaryBtn = document.getElementById('copy-summary-btn');
const sampleChips = document.querySelectorAll('.sample-chip');

const loadingEl = document.getElementById('loading');
const resultsEl = document.getElementById('results');
const errorEl = document.getElementById('error');
const errorMessage = document.getElementById('error-message');

const apiStatusDot = document.getElementById('api-status-dot');
const apiStatusText = document.getElementById('api-status-text');

const charCount = document.getElementById('char-count');
const wordCount = document.getElementById('word-count');
const readTime = document.getElementById('read-time');

const riskHeader = document.getElementById('risk-header');
const riskPill = document.getElementById('risk-pill');
const riskBar = document.getElementById('risk-bar');
const riskScoreValue = document.getElementById('risk-score-value');
const scoreProgress = document.getElementById('score-progress');
const explanationList = document.getElementById('explanation-list');
const nextStepCopy = document.getElementById('next-step-copy');
const insightBadges = document.getElementById('insight-badges');
const historyList = document.getElementById('history-list');

const mlProbEl = document.getElementById('ml-prob');
const heuristicStatusEl = document.getElementById('heuristic-status');
const patternScoreEl = document.getElementById('pattern-score');

const feedbackYesBtn = document.getElementById('feedback-yes');
const feedbackNoBtn = document.getElementById('feedback-no');
const feedbackMessage = document.getElementById('feedback-message');

let currentMessageId = null;
let currentPrediction = null;
let latestResult = null;

scoreProgress.style.strokeDasharray = `${SCORE_CIRCUMFERENCE}`;
scoreProgress.style.strokeDashoffset = `${SCORE_CIRCUMFERENCE}`;

analyzeBtn.addEventListener('click', analyzeMessage);
pasteSampleBtn.addEventListener('click', () => applySample(sampleChips[0]?.dataset.sample || ''));
clearBtn.addEventListener('click', clearWorkspace);
reanalyzeBtn.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
    messageInput.focus();
});
copySummaryBtn.addEventListener('click', copySummary);
feedbackYesBtn.addEventListener('click', () => submitFeedback(true));
feedbackNoBtn.addEventListener('click', () => submitFeedback(false));

sampleChips.forEach((chip) => {
    chip.addEventListener('click', () => applySample(chip.dataset.sample || ''));
});

messageInput.addEventListener('input', updateInputStats);
messageInput.addEventListener('keydown', (event) => {
    const useShortcut = (event.ctrlKey || event.metaKey) && event.key === 'Enter';
    if (useShortcut) {
        analyzeMessage();
    }
});

function applySample(text) {
    messageInput.value = text;
    updateInputStats();
    messageInput.focus();
}

function updateInputStats() {
    const text = messageInput.value;
    const trimmed = text.trim();
    const words = trimmed ? trimmed.split(/\s+/).length : 0;
    const seconds = Math.max(0, Math.ceil(words / 3));

    charCount.textContent = `${text.length} characters`;
    wordCount.textContent = `${words} words`;
    readTime.textContent = `${seconds} sec read`;
}

async function analyzeMessage() {
    const text = messageInput.value.trim();

    if (!text) {
        showError('Paste a message first so the detector has something to evaluate.');
        return;
    }

    setLoading(true);
    hideError();
    analyzeBtn.disabled = true;
    pasteSampleBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({ detail: 'Unknown server error' }));
            throw new Error(err.detail || `HTTP ${response.status}`);
        }

        const data = await response.json();
        currentMessageId = data.message_id;
        currentPrediction = data.details.ml_probability >= 0.5 ? 'FAKE' : 'REAL';
        latestResult = { input: text, output: data };

        displayResults(data, text);
        storeHistory(text, data);
        renderHistory();
    } catch (error) {
        console.error('Analysis failed:', error);
        showError(`Unable to analyze right now: ${error.message}`);
    } finally {
        setLoading(false);
        analyzeBtn.disabled = false;
        pasteSampleBtn.disabled = false;
    }
}

function displayResults(data, sourceText) {
    const level = data.label || 'LOW';
    const percentage = Math.round((data.risk || 0) * 100);
    const normalizedRisk = Number(data.risk || 0);

    riskHeader.textContent = getRiskHeadline(level);
    riskHeader.className = `risk-header ${level.toLowerCase()}`;

    riskPill.textContent = `${level} RISK`;
    riskPill.className = `risk-pill ${level.toLowerCase()}`;

    riskBar.style.width = `${percentage}%`;
    riskScoreValue.textContent = normalizedRisk.toFixed(3);
    scoreProgress.style.strokeDashoffset = `${SCORE_CIRCUMFERENCE * (1 - normalizedRisk)}`;

    explanationList.innerHTML = '';
    data.explanation.forEach((item) => {
        const li = document.createElement('li');
        li.textContent = item;
        explanationList.appendChild(li);
    });

    mlProbEl.textContent = `${(data.details.ml_probability * 100).toFixed(1)}%`;
    heuristicStatusEl.textContent = data.details.heuristic_triggered ? 'Triggered' : 'Clear';
    heuristicStatusEl.style.color = data.details.heuristic_triggered ? 'var(--high)' : 'var(--low)';
    patternScoreEl.textContent = data.details.pattern_match_score > 0
        ? `${(data.details.pattern_match_score * 100).toFixed(1)}%`
        : 'No close match';

    nextStepCopy.textContent = getNextStep(level);
    renderInsightBadges(level, sourceText, data);
    hideFeedbackMessage();
    resultsEl.classList.remove('hidden');
}

function renderInsightBadges(level, sourceText, data) {
    const badges = [];

    badges.push({ label: `${level} risk`, tone: level.toLowerCase() });

    if (data.details.heuristic_triggered) {
        badges.push({ label: 'Heuristics fired', tone: level.toLowerCase() });
    } else {
        badges.push({ label: 'Low formatting manipulation', tone: 'low' });
    }

    if (data.details.pattern_match_score > 0) {
        badges.push({ label: 'Similar to known misinformation', tone: 'high' });
    }

    if (sourceText.length > 280) {
        badges.push({ label: 'Long forward-style message', tone: 'medium' });
    }

    if (!badges.length) {
        badges.push({ label: 'No standout signals', tone: 'neutral' });
    }

    insightBadges.innerHTML = '';
    badges.forEach((badge) => {
        const span = document.createElement('span');
        span.className = `insight-badge ${badge.tone}`;
        span.textContent = badge.label;
        insightBadges.appendChild(span);
    });
}

async function submitFeedback(isPositive) {
    if (!currentPrediction) {
        showFeedbackMessage('Analyze a message first before sending feedback.', 'error');
        return;
    }

    const text = messageInput.value.trim();

    try {
        const response = await fetch(`${API_BASE}/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                text,
                predicted: currentPrediction,
                correct: isPositive ? currentPrediction : (currentPrediction === 'FAKE' ? 'REAL' : 'FAKE')
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        showFeedbackMessage(
            isPositive ? 'Thanks. We logged that this result matched your expectation.' : 'Thanks. We logged that this result should be reconsidered.',
            'success'
        );
    } catch (error) {
        console.error('Feedback failed:', error);
        showFeedbackMessage('Feedback could not be sent right now.', 'error');
    }
}

async function copySummary() {
    if (!latestResult) {
        showFeedbackMessage('Run an analysis first so there is something to copy.', 'error');
        return;
    }

    const { input, output } = latestResult;
    const summary = [
        `Message: ${input}`,
        `Risk level: ${output.label}`,
        `Risk score: ${output.risk.toFixed(3)}`,
        `ML probability: ${(output.details.ml_probability * 100).toFixed(1)}%`,
        `Heuristic triggered: ${output.details.heuristic_triggered ? 'Yes' : 'No'}`,
        `Pattern match score: ${(output.details.pattern_match_score * 100).toFixed(1)}%`,
        `Explanation: ${output.explanation.join(' | ')}`
    ].join('\n');

    try {
        await navigator.clipboard.writeText(summary);
        showFeedbackMessage('Summary copied to clipboard.', 'success');
    } catch (error) {
        console.error('Copy failed:', error);
        showFeedbackMessage('Could not copy the summary on this browser.', 'error');
    }
}

function clearWorkspace() {
    messageInput.value = '';
    latestResult = null;
    currentMessageId = null;
    currentPrediction = null;
    updateInputStats();
    resultsEl.classList.add('hidden');
    hideError();
    hideFeedbackMessage();
    messageInput.focus();
}

function setLoading(isLoading) {
    loadingEl.classList.toggle('hidden', !isLoading);
    if (isLoading) {
        resultsEl.classList.add('hidden');
    }
}

function showError(message) {
    errorMessage.textContent = message;
    errorEl.classList.remove('hidden');
}

function hideError() {
    errorEl.classList.add('hidden');
}

function showFeedbackMessage(message, type) {
    feedbackMessage.textContent = message;
    feedbackMessage.className = `feedback-message ${type}`;
    feedbackMessage.classList.remove('hidden');
}

function hideFeedbackMessage() {
    feedbackMessage.classList.add('hidden');
}

function getRiskHeadline(level) {
    const map = {
        LOW: 'Low risk, likely safe to verify and share',
        MEDIUM: 'Mixed signals, verify before forwarding',
        HIGH: 'High risk, likely misleading or fake'
    };
    return map[level] || level;
}

function getNextStep(level) {
    const steps = {
        LOW: 'This looks relatively safe, but still verify the source if the claim matters.',
        MEDIUM: 'Pause before sharing. Look for a trusted source or independent confirmation first.',
        HIGH: 'Do not forward yet. Treat this as likely misinformation until a reliable source confirms it.'
    };
    return steps[level] || 'Review the supporting signals before deciding whether to share.';
}

function storeHistory(text, data) {
    const items = getHistory();
    const entry = {
        text,
        label: data.label,
        risk: Number(data.risk || 0),
        createdAt: new Date().toISOString()
    };

    const nextItems = [entry, ...items].slice(0, 6);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(nextItems));
}

function getHistory() {
    try {
        return JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
    } catch {
        return [];
    }
}

function renderHistory() {
    const items = getHistory();
    historyList.innerHTML = '';

    if (!items.length) {
        historyList.innerHTML = '<p class="empty-history">No recent scans yet.</p>';
        return;
    }

    items.forEach((item) => {
        const wrapper = document.createElement('button');
        wrapper.type = 'button';
        wrapper.className = 'history-item';
        wrapper.innerHTML = `
            <div class="history-meta">
                <strong>${item.label}</strong>
                <span>${Math.round(item.risk * 100)}%</span>
            </div>
            <p class="history-snippet">${truncate(item.text, 90)}</p>
        `;

        wrapper.addEventListener('click', () => {
            messageInput.value = item.text;
            updateInputStats();
            window.scrollTo({ top: 0, behavior: 'smooth' });
            messageInput.focus();
        });

        historyList.appendChild(wrapper);
    });
}

function truncate(text, maxLength) {
    return text.length > maxLength ? `${text.slice(0, maxLength - 1)}…` : text;
}

async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        apiStatusDot.classList.add('online');
        apiStatusText.textContent = 'Backend online and ready';
    } catch (error) {
        console.warn('Backend health check failed:', error.message);
        apiStatusDot.classList.add('offline');
        apiStatusText.textContent = 'Backend unreachable. Start the API to analyze messages.';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    updateInputStats();
    renderHistory();
    checkHealth();
});

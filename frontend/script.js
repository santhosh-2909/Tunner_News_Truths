/**
 * VeritasGuard frontend workspace.
 * Keeps compatibility with the existing FastAPI backend.
 */

const CANONICAL_VERCEL_HOST = 'tunner-news-truths.vercel.app';
const API_BASE = `${window.location.origin}/api/v1`;
const HISTORY_KEY_PREFIX = 'fake-news-detector-history';
const SCORE_CIRCUMFERENCE = 2 * Math.PI * 48;
const SESSION_COOKIE = 'veritasguard_session';
let GOOGLE_CLIENT_ID = null;

const SAMPLES = [
    "URGENT: Forward this to 10 people or you'll have bad luck!",
    "BREAKING: Scientists discover lemon water cures cancer! Share now!",
    "The meeting has been moved to 3 PM tomorrow in conference room A.",
    "IMPORTANT: New traffic laws start tonight. No one is telling you this!",
    "You won't believe what this actor just did! Viral video link: http://bit.ly/fake-link-123",
    "Government is giving free gift cards to everyone who answers this survey. Limited time!",
    "The local library will be closed for renovations starting next Monday. Please return books early.",
    "Drinking cold water after a meal causes heart problems. Copy and paste this to save a life!",
    "Wait times at the main clinic have dropped to 15 minutes according to the latest shift log."
];

const messageInput = document.getElementById('message-input');
const analyzeBtn = document.getElementById('analyze-btn');
const analyzeBtnBottom = document.getElementById('analyze-btn-bottom');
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
const sessionChip = document.getElementById('session-chip');
const googleSignin = document.getElementById('google-signin');
const signoutBtn = document.getElementById('signout-btn');
const authUser = document.getElementById('auth-user');
const authAvatar = document.getElementById('auth-avatar');
const authName = document.getElementById('auth-name');
const authEmail = document.getElementById('auth-email');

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
const approachSummary = document.getElementById('approach-summary');
const approachPillars = document.getElementById('approach-pillars');

const mlProbEl = document.getElementById('ml-prob');
const heuristicStatusEl = document.getElementById('heuristic-status');
const patternScoreEl = document.getElementById('pattern-score');

const feedbackYesBtn = document.getElementById('feedback-yes');
const feedbackNoBtn = document.getElementById('feedback-no');
const feedbackMessage = document.getElementById('feedback-message');

let currentMessageId = null;
let currentPrediction = null;
let latestResult = null;
let currentSessionId = getCookie(SESSION_COOKIE) || null;
let currentUser = null;
let authConfigLoaded = false;

scoreProgress.style.strokeDasharray = `${SCORE_CIRCUMFERENCE}`;
scoreProgress.style.strokeDashoffset = `${SCORE_CIRCUMFERENCE}`;

analyzeBtn.addEventListener('click', analyzeMessage);
if (analyzeBtnBottom) {
    analyzeBtnBottom.addEventListener('click', analyzeMessage);
}
pasteSampleBtn.addEventListener('click', () => {
    const randomIdx = Math.floor(Math.random() * SAMPLES.length);
    applySample(SAMPLES[randomIdx]);
});
clearBtn.addEventListener('click', clearWorkspace);
reanalyzeBtn.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
    messageInput.focus();
});
copySummaryBtn.addEventListener('click', copySummary);
feedbackYesBtn.addEventListener('click', () => submitFeedback(true));
feedbackNoBtn.addEventListener('click', () => submitFeedback(false));
if (signoutBtn) {
    signoutBtn.addEventListener('click', logout);
}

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

function getCookie(name) {
    const cookie = document.cookie
        .split('; ')
        .find((entry) => entry.startsWith(`${name}=`));
    return cookie ? decodeURIComponent(cookie.split('=').slice(1).join('=')) : null;
}

function getHistoryKey() {
    return `${HISTORY_KEY_PREFIX}:${currentSessionId || 'anonymous'}`;
}

function updateSessionChip() {
    const userState = currentUser ? 'Signed in' : 'Sign in required';
    const label = currentSessionId ? `${userState} • ${currentSessionId.slice(-6)}` : userState;
    sessionChip.textContent = label;
}

function setCurrentUser(user) {
    currentUser = user || null;
    updateSessionChip();

    if (!authUser || !signoutBtn || !googleSignin) {
        return;
    }

    if (currentUser) {
        authUser.classList.remove('hidden');
        signoutBtn.classList.remove('hidden');
        googleSignin.classList.add('hidden');
        authName.textContent = currentUser.name || 'Google user';
        authEmail.textContent = currentUser.email || '';
        if (currentUser.picture) {
            authAvatar.src = currentUser.picture;
        }
    } else {
        authUser.classList.add('hidden');
        signoutBtn.classList.add('hidden');
        googleSignin.classList.remove('hidden');
        authAvatar.removeAttribute('src');
        authName.textContent = 'Signed out';
        authEmail.textContent = '';
    }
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

    const authenticated = await ensureAuthenticatedUser();
    if (!authenticated) {
        showError('Sign in with Google before analyzing messages.');
        return;
    }

    if (!text) {
        showError('Paste a claim first to run verification.');
        return;
    }

    setLoading(true);
    hideError();
    analyzeBtn.disabled = true;
    if (analyzeBtnBottom) {
        analyzeBtnBottom.disabled = true;
    }
    pasteSampleBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({ detail: 'Unknown server error' }));
            if (response.status === 401) {
                setCurrentUser(null);
                throw new Error('Session expired. Sign in with Google again to continue.');
            }
            throw new Error(err.detail || `HTTP ${response.status}`);
        }

        const data = await response.json();
        currentSessionId = data.session_id || getCookie(SESSION_COOKIE) || currentSessionId;
        updateSessionChip();
        currentMessageId = data.message_id;
        currentPrediction = data.details.ml_probability >= 0.5 ? 'FAKE' : 'REAL';
        latestResult = { input: text, output: data };

        displayResults(data, text);
        storeHistory(text, data);
        renderHistory();
    } catch (error) {
        console.error('Analysis failed:', error);
        showError(`Unable to verify this claim right now: ${error.message}`);
    } finally {
        setLoading(false);
        analyzeBtn.disabled = false;
        if (analyzeBtnBottom) {
            analyzeBtnBottom.disabled = false;
        }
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
    riskScoreValue.textContent = `${percentage}`;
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
    renderApproachBreakdown(level, data, sourceText);
    hideFeedbackMessage();
    resultsEl.classList.remove('hidden');
}

function renderInsightBadges(level, sourceText, data) {
    const badges = [];

    badges.push({ label: `${level} verdict`, tone: level.toLowerCase() });

    if (data.details.heuristic_triggered) {
        badges.push({ label: 'Fast filter fired', tone: level.toLowerCase() });
    } else {
        badges.push({ label: 'Low formatting manipulation', tone: 'low' });
    }

    if (data.details.pattern_match_score > 0) {
        badges.push({ label: 'Retrieved fact-check overlap', tone: 'high' });
    }

    if (sourceText.length > 280) {
        badges.push({ label: 'Forward-style claim shape', tone: 'medium' });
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
    const authenticated = await ensureAuthenticatedUser();
    if (!authenticated) {
        showFeedbackMessage('Sign in with Google before sending feedback.', 'error');
        return;
    }

    if (!currentPrediction) {
        showFeedbackMessage('Run a verification first before sending feedback.', 'error');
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
            if (response.status === 401) {
                setCurrentUser(null);
                throw new Error('Session expired. Sign in again.');
            }
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json().catch(() => ({}));
        currentSessionId = data.session_id || getCookie(SESSION_COOKIE) || currentSessionId;
        updateSessionChip();

        showFeedbackMessage(
            isPositive ? 'Thanks. We logged that this verification matched your expectation.' : 'Thanks. We logged that this verification should be reconsidered.',
            'success'
        );
    } catch (error) {
        console.error('Feedback failed:', error);
        showFeedbackMessage('Feedback could not be sent right now.', 'error');
    }
}

async function copySummary() {
    if (!latestResult) {
        showFeedbackMessage('Run a verification first so there is something to copy.', 'error');
        return;
    }

    const { input, output } = latestResult;
    const summary = [
        `Message: ${input}`,
        `Verdict level: ${output.label}`,
        `Verdict score: ${output.risk.toFixed(3)}`,
        `Model confidence: ${(output.details.ml_probability * 100).toFixed(1)}%`,
        `Fast filter triggered: ${output.details.heuristic_triggered ? 'Yes' : 'No'}`,
        `Fact-check match score: ${(output.details.pattern_match_score * 100).toFixed(1)}%`,
        `Why: ${output.explanation.join(' | ')}`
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
    approachSummary.textContent = 'Run an analysis to see how VeritasGuard maps the claim to each stage of the misinformation-defense workflow.';
    approachPillars.innerHTML = `
        <article class="approach-pillar muted">
            <strong>Awaiting scan</strong>
            <p>The pipeline notes will appear here after analysis.</p>
        </article>
    `;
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
        LOW: 'Likely trustworthy, but still source-check before sharing',
        MEDIUM: 'Uncertain claim, needs fact-check confirmation',
        HIGH: 'Likely false or misleading claim'
    };
    return map[level] || level;
}

function getNextStep(level) {
    const steps = {
        LOW: 'Truth sandwich: lead with the most accurate interpretation, remind the user to verify with a trusted source, and share calmly if needed.',
        MEDIUM: 'Truth sandwich: frame this as unverified, point to fact-checking steps, and avoid forwarding until stronger evidence is available.',
        HIGH: 'Truth sandwich: state clearly that the claim is likely false or misleading, cite trusted debunking logic, and recommend not sharing it.'
    };
    return steps[level] || 'Review the supporting signals before deciding whether to share.';
}

function renderApproachBreakdown(level, data, sourceText) {
    const score = Math.round((data.risk || 0) * 100);
    const hasPattern = Number(data.details.pattern_match_score || 0) > 0;
    const hasHeuristic = Boolean(data.details.heuristic_triggered);
    const shortSource = sourceText.length > 140 ? `${sourceText.slice(0, 139)}…` : sourceText;

    approachSummary.textContent = `This claim scored ${score}/100 on the VeritasGuard risk scale. The notes below summarize the main signals behind the result.`;

    const pillars = [
        {
            title: '1. Data collection and preprocessing',
            tone: 'neutral',
            body: `The submitted text was normalized and prepared for review: "${shortSource}".`
        },
        {
            title: '2. Signal review',
            tone: hasHeuristic ? 'medium' : 'low',
            body: hasHeuristic
                ? 'Language-pattern signals were triggered, including urgency, emotional wording, or suspicious formatting.'
                : 'Few urgency or formatting signals were detected, so the result leans more on model and similarity evidence.'
        },
        {
            title: '3. Model assessment',
            tone: level === 'HIGH' ? 'high' : level === 'MEDIUM' ? 'medium' : 'low',
            body: `The prediction engine contributed ${(data.details.ml_probability * 100).toFixed(1)}% model confidence to the final assessment.`
        },
        {
            title: '4. Result generation',
            tone: 'accent',
            body: `The service returned a ${level.toLowerCase()}-risk verdict with an out-of-100 score for review before sharing.`
        },
        {
            title: '5. Explanation layer',
            tone: 'brand',
            body: `VeritasGuard produced ${data.explanation.length} explanation point${data.explanation.length === 1 ? '' : 's'} so users can inspect why the claim was flagged.`
        },
        {
            title: '6. Feedback loop',
            tone: 'neutral',
            body: 'Feedback buttons below the verdict support future review quality and correction loops.'
        },
        {
            title: '7. Reference review',
            tone: hasPattern ? 'high' : 'neutral',
            body: hasPattern
                ? 'Similarity evidence suggests this claim overlaps with known misinformation patterns or previously reviewed content.'
                : 'No close stored match was found, so this claim should be reviewed against trusted sources before any strong conclusion.'
        },
        {
            title: '8. Human review support',
            tone: 'accent',
            body: 'Human verification, fact-check references, and editorial judgment remain important even when the score appears confident.'
        }
    ];

    approachPillars.innerHTML = pillars.map((pillar) => `
        <article class="approach-pillar active ${pillar.tone}">
            <strong>${pillar.title}</strong>
            <p>${pillar.body}</p>
        </article>
    `).join('');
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
    localStorage.setItem(getHistoryKey(), JSON.stringify(nextItems));
}

function getHistory() {
    try {
        return JSON.parse(localStorage.getItem(getHistoryKey()) || '[]');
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

async function loadAuthConfig() {
    if (!googleSignin) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/auth/config`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        GOOGLE_CLIENT_ID = data.google_client_id;
        authConfigLoaded = Boolean(data.google_enabled && GOOGLE_CLIENT_ID);

        if (!authConfigLoaded) {
            googleSignin.innerHTML = '<span class="auth-note">Google sign-in is not configured.</span>';
            return;
        }

        googleSignin.innerHTML = '<span class="auth-note">Loading Google sign-in…</span>';
        renderGoogleSigninButton();
    } catch (error) {
        console.error('Failed to load auth config:', error);
        googleSignin.innerHTML = '<span class="auth-note">Sign-in configuration unavailable.</span>';
    }
}

function renderGoogleSigninButton(retryCount = 0) {
    if (!googleSignin || !authConfigLoaded) {
        return;
    }

    if (!window.google?.accounts?.id) {
        if (retryCount < 20) {
            window.setTimeout(() => renderGoogleSigninButton(retryCount + 1), 250);
        } else {
            googleSignin.innerHTML = '<span class="auth-note">Google sign-in library did not load. Refresh the page.</span>';
        }
        return;
    }

    window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: handleGoogleCredential
    });
    googleSignin.innerHTML = '';
    window.google.accounts.id.renderButton(googleSignin, {
        theme: 'outline',
        size: 'large',
        shape: 'pill',
        text: 'signin_with',
        width: 220
    });
}

async function handleGoogleCredential(response) {
    try {
        const loginResponse = await fetch(`${API_BASE}/auth/google/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id_token: response.credential })
        });

        if (!loginResponse.ok) {
            const err = await loginResponse.json().catch(() => ({ detail: 'Google sign-in failed' }));
            throw new Error(err.detail || `HTTP ${loginResponse.status}`);
        }

        const data = await loginResponse.json();
        setCurrentUser(data.user);
        showFeedbackMessage('Signed in successfully. You can now analyze messages.', 'success');
    } catch (error) {
        console.error('Google sign-in failed:', error);
        showError(`Google sign-in failed: ${error.message}`);
    }
}

async function loadCurrentUser() {
    try {
        const response = await fetch(`${API_BASE}/auth/me`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        setCurrentUser(data.authenticated ? data.user : null);
    } catch (error) {
        console.error('Failed to load current user:', error);
        setCurrentUser(null);
    }
}

async function ensureAuthenticatedUser() {
    if (currentUser) {
        return true;
    }

    try {
        const response = await fetch(`${API_BASE}/auth/me`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        if (data.authenticated && data.user) {
            setCurrentUser(data.user);
            return true;
        }
    } catch (error) {
        console.warn('Could not refresh auth state before action:', error);
    }

    setCurrentUser(null);
    return false;
}

async function logout() {
    try {
        const response = await fetch(`${API_BASE}/auth/logout`, {
            method: 'POST'
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        setCurrentUser(null);
        currentPrediction = null;
        currentMessageId = null;
        showFeedbackMessage('Signed out successfully.', 'success');
    } catch (error) {
        console.error('Logout failed:', error);
        showFeedbackMessage('Could not sign out right now.', 'error');
    }
}

window.handleGoogleCredential = handleGoogleCredential;

async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        apiStatusDot.classList.add('online');
        apiStatusText.textContent = 'Service online and ready';
    } catch (error) {
        console.warn('Backend health check failed:', error.message);
        apiStatusDot.classList.add('offline');
        apiStatusText.textContent = 'Service unreachable. Start the API to analyze claims.';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    if (
        window.location.hostname.endsWith('.vercel.app') &&
        window.location.hostname !== CANONICAL_VERCEL_HOST
    ) {
        const redirectUrl = `${window.location.protocol}//${CANONICAL_VERCEL_HOST}${window.location.pathname}${window.location.search}${window.location.hash}`;
        window.location.replace(redirectUrl);
        return;
    }

    currentSessionId = getCookie(SESSION_COOKIE) || currentSessionId;
    updateSessionChip();
    loadCurrentUser();
    loadAuthConfig();
    updateInputStats();
    renderHistory();
    checkHealth();

    // Randomize sample chips on load
    const shuffled = [...SAMPLES].sort(() => 0.5 - Math.random());
    sampleChips.forEach((chip, i) => {
        if (shuffled[i]) {
            chip.dataset.sample = shuffled[i];
            // Update chip text to show a hint of the content
            const preview = shuffled[i].length > 35 ? shuffled[i].substring(0, 32) + '...' : shuffled[i];
            chip.textContent = preview;
        }
    });
});

const presets = {
    human: {
        "session_id": "sess_human_preview",
        "requests": [
            { "timestamp": "2023-10-27T10:00:00.000", "path": "/", "status_code": 200, "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/118.0.0.0" },
            { "timestamp": "2023-10-27T10:00:04.250", "path": "/products", "status_code": 200, "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/118.0.0.0" },
            { "timestamp": "2023-10-27T10:00:15.800", "path": "/products/123", "status_code": 200, "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/118.0.0.0" },
            { "timestamp": "2023-10-27T10:01:45.100", "path": "/checkout", "status_code": 200, "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/118.0.0.0" }
        ]
    },
    bot: {
        "session_id": "sess_bot_attack",
        "requests": [
            { "timestamp": "2023-10-27T10:00:00.000", "path": "/", "status_code": 200, "user_agent": "python-requests/2.25.1" },
            { "timestamp": "2023-10-27T10:00:00.500", "path": "/api/data", "status_code": 403, "user_agent": "python-requests/2.25.1" },
            { "timestamp": "2023-10-27T10:00:01.000", "path": "/api/data", "status_code": 403, "user_agent": "python-requests/2.25.1" },
            { "timestamp": "2023-10-27T10:00:01.500", "path": "/api/data", "status_code": 403, "user_agent": "python-requests/2.25.1" },
            { "timestamp": "2023-10-27T10:00:02.000", "path": "/api/data", "status_code": 403, "user_agent": "python-requests/2.25.1" }
        ]
    }
};

const editor = document.getElementById('json-input');
const verdictCard = document.getElementById('verdict-card');
const verdictIcon = document.getElementById('verdict-icon');
const verdictTitle = document.getElementById('verdict-title');
const verdictSub = document.getElementById('verdict-sub');
const botScoreEl = document.getElementById('bot-score');
const latencyEl = document.getElementById('latency');
const featuresOutput = document.getElementById('features-output');

// Navigation
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', () => {
        document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
        item.classList.add('active');

        const tabId = item.getAttribute('data-tab');
        document.querySelectorAll('.tab-pane').forEach(pane => pane.classList.remove('active'));
        document.getElementById(tabId).classList.add('active');
    });
});

function loadPreset(type, btnElement) {
    document.querySelectorAll('.preset-btn').forEach(btn => btn.classList.remove('active'));
    if (btnElement) {
        btnElement.classList.add('active');
    }
    editor.value = JSON.stringify(presets[type], null, 4);
}

const btnHuman = document.getElementById('btn-human');
const btnBot = document.getElementById('btn-bot');
const btnSend = document.getElementById('btn-send');

if (btnHuman) btnHuman.addEventListener('click', function () { loadPreset('human', this); });
if (btnBot) btnBot.addEventListener('click', function () { loadPreset('bot', this); });
if (btnSend) btnSend.addEventListener('click', sendScoreRequest);

// Initial Load
if (btnHuman) loadPreset('human', btnHuman);

async function sendScoreRequest() {
    try {
        const payload = JSON.parse(editor.value);

        // Reset UI Loading
        verdictCard.className = 'glass-panel verdict-panel';
        verdictIcon.innerText = '⚙️';
        verdictTitle.innerText = 'SCORING...';
        verdictSub.innerText = 'Running XGBoost Inference';

        const start = performance.now();

        const response = await fetch('/score', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const end = performance.now();
        const latency = (end - start).toFixed(0);

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.detail || `HTTP error! status: ${response.status}`);
        }

        const result = await response.json();

        latencyEl.innerText = `${latency}ms`;
        botScoreEl.innerText = result.bot_score.toFixed(4);

        if (result.decision === 'block') {
            verdictCard.className = 'glass-panel verdict-panel verdict-blocked';
            verdictIcon.innerText = '🛡️';
            verdictTitle.innerText = 'BLOCKED';
            verdictSub.innerText = 'Threat Detected';
        } else if (result.decision === 'challenge') {
            verdictCard.className = 'glass-panel verdict-panel verdict-challenge';
            verdictIcon.innerText = '⚠️';
            verdictTitle.innerText = 'CHALLENGED';
            verdictSub.innerText = 'Serving CAPTCHA';
        } else {
            verdictCard.className = 'glass-panel verdict-panel verdict-allowed';
            verdictIcon.innerText = '✅';
            verdictTitle.innerText = 'SAFE';
            verdictSub.innerText = 'Human Traffic Verified';
        }

        featuresOutput.innerText = JSON.stringify(result.features, null, 2);
    } catch (e) {
        alert("Error: " + e.message);
        verdictCard.className = 'glass-panel verdict-panel';
        verdictIcon.innerText = '❌';
        verdictTitle.innerText = 'ERROR';
        verdictSub.innerText = 'Parse or Network Failed';
    }
}

// Top Tabs (Visual interactivity for Network, Telemetry, etc.)
document.querySelectorAll('.top-tab').forEach(tab => {
    tab.addEventListener('click', function () {
        document.querySelectorAll('.top-tab').forEach(t => t.classList.remove('active'));
        this.classList.add('active');
    });
});

async function loadDashboardData() {
    try {
        const metricsRes = await fetch('/metrics');
        const metrics = await metricsRes.json();

        if (metrics.confusion_matrix) {
            document.getElementById('metric-tn').innerText = metrics.confusion_matrix.tn;
            document.getElementById('metric-fp').innerText = metrics.confusion_matrix.fp;
            document.getElementById('metric-fn').innerText = metrics.confusion_matrix.fn;
            document.getElementById('metric-tp').innerText = metrics.confusion_matrix.tp;
        }

        const metricsOutput = { ...metrics };
        delete metricsOutput.confusion_matrix; // Hide from raw view to save space
        document.getElementById('metrics-raw').innerText = JSON.stringify(metricsOutput, null, 2);

        const sessionsRes = await fetch('/sessions');
        const sessions = await sessionsRes.json();

        // Populate sessions table
        const tbody = document.getElementById('sessions-table-body');
        if (tbody && sessions.length > 0) {
            tbody.innerHTML = '';
            let botCount = 0;
            sessions.forEach(sess => {
                if (sess.is_bot === 1) botCount++;
                const tr = document.createElement('tr');
                tr.style.borderBottom = '1px solid var(--border-color)';
                tr.style.transition = 'background 0.2s';
                tr.onmouseover = () => tr.style.background = 'var(--bg-panel)';
                tr.onmouseout = () => tr.style.background = 'transparent';
                tr.innerHTML = `
                    <td style="padding: 16px" class="code-font">${sess.session_id}</td>
                    <td style="padding: 16px"><span style="padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 500; background: ${sess.is_bot === 1 ? 'var(--status-red-dim)' : 'var(--status-green-dim)'}; color: ${sess.is_bot === 1 ? 'var(--status-red)' : 'var(--status-green)'}">${sess.is_bot === 1 ? 'BOT' : 'HUMAN'}</span></td>
                    <td style="padding: 16px">${sess.total_requests || 0}</td>
                    <td style="padding: 16px">${(sess.interval_cv || 0).toFixed(2)}</td>
                    <td style="padding: 16px">${(sess.req_per_sec || 0).toFixed(2)}</td>
                `;
                tbody.appendChild(tr);
            });

            // Dashboard stats
            document.getElementById('dash-total').innerText = sessions.length;
            const pct = sessions.length > 0 ? ((botCount / sessions.length) * 100).toFixed(1) : 0;
            document.getElementById('dash-bot-pct').innerText = pct + '%';

            // Render Chart.js
            const ctx = document.getElementById('trafficChart');
            if (ctx) {
                new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: sessions.map((_, i) => `S-${i}`),
                        datasets: [{
                            label: 'Requests per Second',
                            data: sessions.map(s => s.req_per_sec || 0),
                            borderColor: '#00A3FF',
                            backgroundColor: 'rgba(0, 163, 255, 0.1)',
                            fill: true,
                            tension: 0.4,
                            pointRadius: 2,
                            pointBackgroundColor: '#00A3FF'
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { display: false } },
                        scales: {
                            y: { grid: { color: '#1F2937' }, ticks: { color: '#9CA3AF' }, beginAtZero: true },
                            x: { grid: { display: false }, ticks: { display: false } }
                        }
                    }
                });
            }
        }
    } catch (e) {
        console.error("Failed to load dashboard data", e);
    }
}

// Initial dashboard load
loadDashboardData();

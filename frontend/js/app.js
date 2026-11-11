/**
 * Lost & Found Management System — Frontend Application
 *
 * Phase 1: Basic configuration and placeholder event wiring.
 * Supabase Auth integration arrives in Phase 3.
 */

// ── Configuration ───────────────────────────────────────────
const CONFIG = {
    // Backend API base URL (FastAPI)
    API_BASE: 'http://localhost:8000/api',

    // Supabase credentials (populated in Phase 3)
    SUPABASE_URL: '',
    SUPABASE_ANON_KEY: '',
};

// ── Utilities ───────────────────────────────────────────────

/**
 * Wrapper around fetch for API calls.
 * Automatically sets JSON headers and parses responses.
 */
async function apiFetch(path, options = {}) {
    const url = `${CONFIG.API_BASE}${path}`;
    const defaults = {
        headers: {
            'Content-Type': 'application/json',
        },
    };

    // Attach Authorization header automatically if authenticated
    if (window.Auth && window.Auth.getAccessToken) {
        try {
            const token = await window.Auth.getAccessToken();
            if (token && (!options.headers || !options.headers.Authorization)) {
                defaults.headers['Authorization'] = `Bearer ${token}`;
            }
        } catch (_) {}
    }

    // Merge headers
    const merged = {
        ...defaults,
        ...options,
        headers: { ...defaults.headers, ...(options.headers || {}) },
    };

    const response = await fetch(url, merged);

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(error.detail || `API error: ${response.status}`);
    }

    return response.json();
}

// ── Health Check ────────────────────────────────────────────

/**
 * Check backend health and log to console.
 */
async function checkHealth() {
    try {
        const data = await apiFetch('/health');
        console.log('✅ Backend health:', data);
    } catch (err) {
        console.warn('⚠️ Backend not reachable:', err.message);
    }
}

// ── Event Wiring ────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    // Initialize Auth
    if (window.Auth) {
        window.Auth.init();
    }

    // Run health check on page load
    checkHealth();

    // Placeholder click handlers — these will navigate to real pages
    // once they are built in Phase 5.
    const actions = {
        'btn-login': () => alert('Login page coming in Phase 3.'),
        'btn-register': () => alert('Registration page coming in Phase 3.'),
        'btn-report-lost': () => alert('Please log in to report a lost item.'),
        'btn-report-found': () => alert('Please log in to report a found item.'),
        'btn-findmate': () => alert('FindMate chat coming in Phase 9.'),
    };

    for (const [id, handler] of Object.entries(actions)) {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('click', (e) => {
                e.preventDefault();
                handler();
            });
        }
    }
});

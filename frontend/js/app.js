/**
 * Lost & Found Management System — Frontend Core Application
 */

// ── Configuration ───────────────────────────────────────────
const CONFIG = {
    API_BASE: 'http://localhost:8000/api',
    SUPABASE_URL: 'https://uslgnkibfcqkgobekchh.supabase.co',
    SUPABASE_ANON_KEY: 'sb_publishable_ad9vUGCj4aH4ZR1DdmLmew_ITwAt8Za',
};

// ── Toast Notifications ─────────────────────────────────────
function showToast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    const icon = type === 'success' ? '✅' : type === 'error' ? '❌' : 'ℹ️';
    toast.innerHTML = `<span>${icon}</span> <span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ── API Fetch Wrapper ───────────────────────────────────────
async function apiFetch(path, options = {}) {
    const url = `${CONFIG.API_BASE}${path}`;
    const defaults = {
        headers: {
            'Content-Type': 'application/json',
        },
    };

    // Attach Authorization header if user is authenticated
    if (window.Auth && typeof window.Auth.getAccessToken === 'function') {
        try {
            const token = await window.Auth.getAccessToken();
            if (token && (!options.headers || !options.headers.Authorization)) {
                defaults.headers['Authorization'] = `Bearer ${token}`;
            }
        } catch (_) {}
    }

    const merged = {
        ...defaults,
        ...options,
        headers: { ...defaults.headers, ...(options.headers || {}) },
    };

    const response = await fetch(url, merged);

    if (!response.ok) {
        let detail = response.statusText;
        try {
            const errorData = await response.json();
            detail = errorData.detail || detail;
        } catch (_) {}
        throw new Error(detail || `API error: ${response.status}`);
    }

    return response.json();
}

// ── Update Navbar based on Auth State ───────────────────────
function updateNavbar() {
    const nav = document.querySelector('.nav');
    if (!nav) return;

    const isAuth = window.Auth && window.Auth.isAuthenticated();
    const profile = window.Auth ? window.Auth.getProfile() : null;

    // Detect if current page is inside /pages/ directory
    const isPages = window.location.pathname.includes('/pages/');
    const p = (target) => {
        if (target === 'index.html') return isPages ? '../index.html' : 'index.html';
        return isPages ? target : `pages/${target}`;
    };

    if (isAuth) {
        const role = profile?.role || 'MEMBER';
        const name = profile?.full_name || 'Member';
        const roleBadgeClass =
            (role === 'ADMINISTRATOR' || role === 'GLOBAL_ADMIN')
                ? 'badge-admin'
                : role === 'INSTITUTION_ADMIN'
                ? 'badge-admin'
                : role === 'STORAGE_MEMBER'
                ? 'badge-found'
                : role === 'SECURITY'
                ? 'badge-security'
                : 'badge-role';

        const adminLink = (role === 'ADMINISTRATOR' || role === 'GLOBAL_ADMIN' || role === 'INSTITUTION_ADMIN')
            ? `<a href="${p('admin.html')}">Admin Console</a>`
            : '';
        const storageLink = (role === 'STORAGE_MEMBER' || role === 'ADMINISTRATOR' || role === 'GLOBAL_ADMIN')
            ? `<a href="${p('storage-portal.html')}">Storage Portal 🏢</a>`
            : '';
        const securityLink = (role === 'SECURITY' || role === 'ADMINISTRATOR' || role === 'GLOBAL_ADMIN')
            ? `<a href="${p('security.html')}">Security</a>`
            : '';

        nav.innerHTML = `
            <a href="${p('index.html')}">Home</a>
            <a href="${p('dashboard.html')}">Dashboard</a>
            <a href="${p('drop-points.html')}">Drop Points 📍</a>
            <a href="${p('matches.html')}">Matches</a>
            <a href="${p('chat.html')}">FindMate AI 🤖</a>
            <a href="${p('report-lost.html')}">Report Lost</a>
            <a href="${p('report-found.html')}">Report Found</a>
            ${storageLink}
            ${adminLink}
            ${securityLink}
            <div class="user-pill">
                <span>👤 ${name}</span>
                <span class="badge ${roleBadgeClass}">${role}</span>
            </div>
            <button id="btn-nav-logout" class="btn btn-outline btn-sm">Log Out</button>
        `;

        const logoutBtn = document.getElementById('btn-nav-logout');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', async () => {
                await window.Auth.logout();
                showToast('Logged out successfully.', 'info');
                setTimeout(() => {
                    window.location.href = p('index.html');
                }, 400);
            });
        }
    } else {
        nav.innerHTML = `
            <a href="${p('index.html')}#how-it-works">How It Works</a>
            <a href="${p('drop-points.html')}">Drop Points 📍</a>
            <a href="${p('auth.html')}?mode=login" class="btn btn-outline">Log In</a>
            <a href="${p('auth.html')}?mode=register" class="btn btn-primary">Register</a>
        `;
    }
}

// ── Auto-sync public config from backend ─────────────────────
async function syncPublicConfig() {
    try {
        const res = await fetch(`${CONFIG.API_BASE}/config/public`);
        if (res.ok) {
            const data = await res.json();
            if (data.supabase_url && !CONFIG.SUPABASE_URL) {
                CONFIG.SUPABASE_URL = data.supabase_url;
            }
            if (data.supabase_anon_key && !CONFIG.SUPABASE_ANON_KEY) {
                CONFIG.SUPABASE_ANON_KEY = data.supabase_anon_key;
            }
            if (window.Auth && typeof window.Auth.init === 'function') {
                await window.Auth.init();
                updateNavbar();
            }
        }
    } catch (_) {
        // Backend offline or starting up
    }
}

// ── DOM Initialization ──────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    if (window.Auth) {
        window.Auth._hydrateFromStorage();
    }
    updateNavbar();

    if (window.Auth) {
        window.Auth.onAuthStateChange(() => {
            updateNavbar();
        });
        await window.Auth.init();
    }

    if (!CONFIG.SUPABASE_URL || !CONFIG.SUPABASE_ANON_KEY) {
        await syncPublicConfig();
    }
});

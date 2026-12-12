/**
 * Lost & Found Management System — Frontend Core Application
 * Pic 2 Inspired Modern Dark Sidebar Dashboard & 24/7 Floating Customer Care AI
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

// ── Path Helper ─────────────────────────────────────────────
function getRelativePath(target) {
    const isPages = window.location.pathname.includes('/pages/');
    if (target === 'index.html') return isPages ? '../index.html' : 'index.html';
    return isPages ? target : `pages/${target}`;
}

// ── Pic 2 Inspired Dashboard Layout (Docked Dark Sidebar) ──
function applyPic2DashboardLayout() {
    const isPages = window.location.pathname.includes('/pages/');
    if (!isPages) {
        // Landing page keeps standard hero with clean navbar
        updateNavbar();
        return;
    }

    if (document.querySelector('.sidebar-pic2')) {
        updatePic2Sidebar();
        return;
    }

    const p = getRelativePath;
    const profile = window.Auth ? window.Auth.getProfile() : null;
    const name = profile?.full_name || 'Member';

    // Hide any old top header
    const oldHeader = document.querySelector('.header');
    if (oldHeader) {
        oldHeader.style.display = 'none';
    }

    // Hide old dashboard-header if present to avoid duplication
    const oldDashHeader = document.querySelector('.dashboard-header');
    if (oldDashHeader) {
        oldDashHeader.style.display = 'none';
    }

    // Create overall layout wrapper
    let layout = document.querySelector('.dashboard-pic2-layout');
    if (!layout) {
        layout = document.createElement('div');
        layout.className = 'dashboard-pic2-layout';

        // Left Dark Sidebar
        const sidebar = document.createElement('aside');
        sidebar.id = 'app-sidebar-pic2';
        sidebar.className = 'sidebar-pic2';

        // Right Content Container
        const mainWrapper = document.createElement('div');
        mainWrapper.className = 'main-pic2-content';

        // Right Topbar (Greeting + Date + Search like Pic 2)
        const topbar = document.createElement('header');
        topbar.className = 'topbar-pic2';
        const pageTitle = document.title.split('—')[0].trim() || 'Dashboard';
        const dateStr = new Date().toLocaleDateString(undefined, {
            month: 'long',
            day: 'numeric',
            year: 'numeric'
        });

        topbar.innerHTML = `
            <div style="display:flex;align-items:center;gap:0.85rem;">
                <button class="topbar-pic2-mobile-btn" onclick="togglePic2Sidebar(true)" title="Toggle Navigation Menu">☰</button>
                <div class="topbar-pic2-left">
                    <h2>${escapeHtml(pageTitle)}</h2>
                    <p>Hello ${escapeHtml(name)} • ${dateStr}</p>
                </div>
            </div>
            <div class="topbar-pic2-right">
                <form action="${p('explore.html')}" method="GET" class="topbar-pic2-search">
                    <span>🔍</span>
                    <input type="text" name="q" placeholder="Search reports, items, campus..." />
                </form>
                <div class="user-pill" style="margin:0;">
                    <span>👤 ${escapeHtml(name)}</span>
                </div>
            </div>
        `;

        mainWrapper.appendChild(topbar);

        // Move all existing body elements (except scripts, modals, toasts) into mainWrapper
        const bodyChildren = Array.from(document.body.children);
        bodyChildren.forEach(child => {
            if (
                child.tagName !== 'SCRIPT' &&
                child.id !== 'toast-container' &&
                child.id !== 'ai-chat-fab' &&
                child.id !== 'ai-chat-window' &&
                !child.classList.contains('modal-overlay') &&
                child !== oldHeader &&
                child !== oldDashHeader
            ) {
                mainWrapper.appendChild(child);
            }
        });

        layout.appendChild(sidebar);
        layout.appendChild(mainWrapper);
        document.body.insertBefore(layout, document.body.firstChild);
    }

    updatePic2Sidebar();
}

function togglePic2Sidebar(open) {
    const sidebar = document.querySelector('.sidebar-pic2');
    if (!sidebar) return;
    if (open) {
        sidebar.classList.add('open');
    } else {
        sidebar.classList.remove('open');
    }
}

function updatePic2Sidebar() {
    const sidebar = document.querySelector('.sidebar-pic2');
    if (!sidebar) return;

    const p = getRelativePath;
    const isAuth = window.Auth && window.Auth.isAuthenticated();
    const profile = window.Auth ? window.Auth.getProfile() : null;
    const name = profile?.full_name || 'Member';
    const role = profile?.role || 'MEMBER';

    const currentFile = window.location.pathname.split('/').pop() || 'index.html';
    const isActive = (target) => (currentFile === target ? 'active' : '');

    const isStorageAuth = (role === 'STORAGE_MEMBER' || role === 'ADMINISTRATOR' || role === 'GLOBAL_ADMIN');
    const isAdminAuth = (role === 'ADMINISTRATOR' || role === 'GLOBAL_ADMIN' || role === 'INSTITUTION_ADMIN');
    const isSecurityAuth = (role === 'SECURITY' || role === 'ADMINISTRATOR' || role === 'GLOBAL_ADMIN');

    const storageItem = isStorageAuth ? `
        <a href="${p('storage-portal.html')}" class="sidebar-pic2-item ${isActive('storage-portal.html')}">
            <span class="sidebar-pic2-dot dot-cyan"></span>
            <span>Storage Custody</span>
            <span class="sidebar-pic2-badge" style="background:#0891b2;">Hub</span>
        </a>
    ` : '';

    const adminItem = isAdminAuth ? `
        <a href="${p('admin.html')}" class="sidebar-pic2-item ${isActive('admin.html')}">
            <span class="sidebar-pic2-dot dot-purple"></span>
            <span>Admin Console</span>
            <span class="sidebar-pic2-badge" style="background:#7c3aed;">Admin</span>
        </a>
    ` : '';

    const securityItem = isSecurityAuth ? `
        <a href="${p('security.html')}" class="sidebar-pic2-item ${isActive('security.html')}">
            <span class="sidebar-pic2-dot dot-emerald"></span>
            <span>Security Desk</span>
        </a>
    ` : '';

    const userCard = isAuth ? `
        <div class="sidebar-pic2-user-card">
            <div class="sidebar-pic2-avatar">${name.charAt(0).toUpperCase()}</div>
            <div class="sidebar-pic2-user-info">
                <div class="sidebar-pic2-username">${escapeHtml(name)}</div>
                <div class="sidebar-pic2-userrole">${role}</div>
            </div>
            <button class="sidebar-pic2-logout-btn" id="btn-pic2-logout" title="Log Out">⎋</button>
        </div>
    ` : `
        <div class="sidebar-pic2-user-card" style="justify-content:center;">
            <a href="${p('auth.html')}?mode=login" class="btn btn-primary btn-sm" style="width:100%;">Log In</a>
        </div>
    `;

    sidebar.innerHTML = `
        <div class="sidebar-pic2-header">
            <a href="${p('index.html')}" class="sidebar-pic2-brand">
                <div class="sidebar-pic2-logo-icon">🔍</div>
                <div class="sidebar-pic2-brand-text">
                    <h3>Lost &amp; Found</h3>
                    <p>Community Hub</p>
                </div>
            </a>
            <button class="topbar-pic2-mobile-btn" onclick="togglePic2Sidebar(false)" style="display:none;" id="btn-close-pic2-mobile">&times;</button>
        </div>

        <nav class="sidebar-pic2-menu">
            <div class="sidebar-pic2-section-label">MENU</div>
            <a href="${p('dashboard.html')}" class="sidebar-pic2-item ${isActive('dashboard.html')}">
                <span class="nav-icon">📊</span>
                <span>Dashboard</span>
            </a>
            <a href="${p('explore.html')}" class="sidebar-pic2-item ${isActive('explore.html')}">
                <span class="nav-icon">🧭</span>
                <span>Browse Reports</span>
            </a>
            <a href="${p('report-lost.html')}" class="sidebar-pic2-item ${isActive('report-lost.html')}">
                <span class="nav-icon">📢</span>
                <span>Report Lost</span>
            </a>
            <a href="${p('report-found.html')}" class="sidebar-pic2-item ${isActive('report-found.html')}">
                <span class="nav-icon">📦</span>
                <span>Report Found</span>
            </a>
            <a href="${p('drop-points.html')}" class="sidebar-pic2-item ${isActive('drop-points.html')}">
                <span class="nav-icon">📍</span>
                <span>Drop Points</span>
            </a>
            <a href="${p('my-claims.html')}" class="sidebar-pic2-item ${isActive('my-claims.html')}">
                <span class="nav-icon">📋</span>
                <span>My Claims</span>
            </a>
            <a href="${p('matches.html')}" class="sidebar-pic2-item ${isActive('matches.html')}">
                <span class="nav-icon">🎯</span>
                <span>Matches</span>
            </a>

            ${(storageItem || adminItem || securityItem) ? `
                <div class="sidebar-pic2-section-label">PORTALS</div>
                ${storageItem}
                ${adminItem}
                ${securityItem}
            ` : ''}

            <div class="sidebar-pic2-section-label">CUSTOMER CARE &amp; AI</div>
            <a href="${p('chat.html')}" class="sidebar-pic2-item ${isActive('chat.html')}">
                <span class="nav-icon">🤖</span>
                <span>FindMate AI</span>
            </a>
        </nav>

        ${userCard}
    `;

    document.getElementById('btn-pic2-logout')?.addEventListener('click', async () => {
        await window.Auth.logout();
        showToast('Logged out successfully.', 'info');
        setTimeout(() => {
            window.location.href = p('index.html');
        }, 300);
    });
}

// ── Top Navbar for Landing Page ──────────────────────────────
function updateNavbar() {
    const nav = document.querySelector('.nav');
    if (!nav) return;

    const isAuth = window.Auth && window.Auth.isAuthenticated();
    const profile = window.Auth ? window.Auth.getProfile() : null;
    const p = getRelativePath;

    if (isAuth) {
        const role = profile?.role || 'MEMBER';
        const name = profile?.full_name || 'Member';
        nav.innerHTML = `
            <a href="${p('dashboard.html')}" class="btn btn-primary btn-sm">Go to Dashboard →</a>
            <div class="user-pill" title="${escapeHtml(name)} (${role})">
                <span>👤 ${escapeHtml(name)}</span>
            </div>
            <button id="btn-nav-logout" class="btn btn-outline btn-sm">Log Out</button>
        `;

        document.getElementById('btn-nav-logout')?.addEventListener('click', async () => {
            await window.Auth.logout();
            showToast('Logged out successfully.', 'info');
            setTimeout(() => {
                window.location.href = p('index.html');
            }, 300);
        });
    } else {
        nav.innerHTML = `
            <a href="${p('auth.html')}?mode=login" class="btn btn-outline btn-sm">Log In</a>
            <a href="${p('auth.html')}?mode=register" class="btn btn-primary btn-sm">Register</a>
        `;
    }
}

// ── 24/7 Customer Care AI Assistant Widget (Floating Right Corner) ─
let widgetChatSessionId = null;

function initAiChatWidget() {
    if (window.location.pathname.includes('chat.html')) return;
    if (document.getElementById('ai-chat-fab')) return;

    const p = getRelativePath;

    // Floating Button (FAB) strictly fixed in the bottom-right corner
    const fab = document.createElement('button');
    fab.id = 'ai-chat-fab';
    fab.className = 'ai-chat-fab';
    fab.setAttribute('aria-label', 'Open FindMate AI Customer Care');
    fab.setAttribute('title', 'Need Help? Chat with FindMate AI');
    fab.style.cssText = 'position:fixed !important;bottom:24px !important;right:24px !important;z-index:999999 !important;width:60px !important;height:60px !important;border-radius:50% !important;background:linear-gradient(135deg,#2563eb,#7c3aed) !important;color:#ffffff !important;border:none !important;cursor:pointer !important;box-shadow:0 8px 24px rgba(37,99,235,0.45) !important;display:flex !important;align-items:center !important;justify-content:center !important;font-size:1.6rem !important;transition:transform 0.25s ease !important;';

    fab.innerHTML = `
        <span class="ai-fab-icon-chat">💬</span>
        <span class="ai-fab-badge" style="position:absolute;top:2px;right:2px;width:13px;height:13px;border-radius:50%;background:#22c55e;border:2.5px solid #fff;" title="Online"></span>
    `;

    // Floating Chat Popup Window strictly fixed on the right
    const win = document.createElement('div');
    win.id = 'ai-chat-window';
    win.className = 'ai-chat-window';
    win.setAttribute('aria-hidden', 'true');
    win.style.cssText = 'position:fixed !important;bottom:96px !important;right:24px !important;z-index:999999 !important;width:380px !important;max-width:calc(100vw - 32px) !important;height:520px !important;max-height:calc(100vh - 120px) !important;background:#ffffff !important;border-radius:18px !important;box-shadow:0 20px 48px rgba(15,23,42,0.22) !important;display:none;flex-direction:column !important;overflow:hidden !important;border:1px solid #e2e8f0 !important;';

    win.innerHTML = `
        <div class="ai-chat-header" style="background:linear-gradient(135deg,#1e3a8a,#4338ca);color:#fff;padding:0.95rem 1.15rem;display:flex;align-items:center;justify-content:space-between;">
            <div style="display:flex;align-items:center;gap:0.75rem;">
                <div style="width:38px;height:38px;border-radius:50%;background:rgba(255,255,255,0.2);display:flex;align-items:center;justify-content:center;font-size:1.25rem;">🤖</div>
                <div>
                    <div style="font-weight:700;font-size:0.95rem;">FindMate AI Customer Care</div>
                    <div style="font-size:0.75rem;color:rgba(255,255,255,0.85);display:flex;align-items:center;gap:0.35rem;">
                        <span style="width:7px;height:7px;border-radius:50%;background:#4ade80;display:inline-block;"></span> 24/7 Automated Campus Support
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;gap:0.4rem;">
                <a href="${p('chat.html')}" style="background:rgba(255,255,255,0.15);color:#fff;border-radius:50%;width:28px;height:28px;display:flex;align-items:center;justify-content:center;text-decoration:none;font-size:0.95rem;" title="Expand Full Workspace">↗</a>
                <button id="ai-btn-close" style="background:rgba(255,255,255,0.15);color:#fff;border:none;border-radius:50%;width:28px;height:28px;display:flex;align-items:center;justify-content:center;cursor:pointer;font-size:1.2rem;" title="Close">&times;</button>
            </div>
        </div>

        <div class="ai-chat-body" id="ai-widget-messages" style="flex:1;padding:1.15rem;overflow-y:auto;display:flex;flex-direction:column;gap:0.85rem;background:#f8fafc;">
            <div class="ai-chat-msg ai-msg-bot">
                <div class="ai-msg-bubble">
                    👋 Hi there! I'm <strong>FindMate</strong>, your 24/7 AI customer care assistant for Lost &amp; Found.
                    How can I help you today?
                </div>
            </div>
            <div class="ai-quick-prompts" id="ai-quick-prompts">
                <button class="ai-prompt-chip" data-prompt="Find nearby verified drop points">📍 Nearby drop points</button>
                <button class="ai-prompt-chip" data-prompt="How do I report a found item on campus?">📦 How to report found item</button>
                <button class="ai-prompt-chip" data-prompt="Where is the campus lost and found office?">🏫 Campus lost &amp; found office</button>
                <button class="ai-prompt-chip" data-prompt="How do I claim an item and get an OTP?">🛡️ How to claim an item</button>
            </div>
        </div>

        <div class="ai-chat-footer" style="padding:0.75rem 1rem;background:#fff;border-top:1px solid #e2e8f0;">
            <form id="ai-widget-form" class="ai-widget-form" style="display:flex;gap:0.5rem;align-items:center;">
                <input
                    type="text"
                    id="ai-widget-input"
                    class="ai-widget-input"
                    placeholder="Ask FindMate anything..."
                    autocomplete="off"
                    required
                />
                <button type="submit" id="ai-widget-send" class="ai-widget-send" aria-label="Send message">➤</button>
            </form>
        </div>
    `;

    document.body.appendChild(fab);
    document.body.appendChild(win);

    // Toggle chat widget
    fab.addEventListener('click', () => {
        const isOpen = win.style.display === 'flex';
        if (isOpen) {
            closeAiWidget();
        } else {
            openAiWidget();
        }
    });

    document.getElementById('ai-btn-close')?.addEventListener('click', closeAiWidget);

    // Quick Prompt Chips
    document.getElementById('ai-quick-prompts')?.addEventListener('click', (e) => {
        const chip = e.target.closest('.ai-prompt-chip');
        if (chip && chip.dataset.prompt) {
            sendWidgetMessage(chip.dataset.prompt);
        }
    });

    // Form submission
    document.getElementById('ai-widget-form')?.addEventListener('submit', (e) => {
        e.preventDefault();
        const input = document.getElementById('ai-widget-input');
        const text = input.value.trim();
        if (text) {
            sendWidgetMessage(text);
            input.value = '';
        }
    });

    // Wire landing page CTA if present
    document.getElementById('btn-findmate')?.addEventListener('click', (e) => {
        e.preventDefault();
        openAiWidget();
    });
}

function openAiWidget() {
    const win = document.getElementById('ai-chat-window');
    if (!win) return;
    win.style.display = 'flex';
    win.setAttribute('aria-hidden', 'false');
    const input = document.getElementById('ai-widget-input');
    setTimeout(() => input?.focus(), 150);
}

function closeAiWidget() {
    const win = document.getElementById('ai-chat-window');
    if (!win) return;
    win.style.display = 'none';
    win.setAttribute('aria-hidden', 'true');
}

async function ensureWidgetSession() {
    if (widgetChatSessionId) return widgetChatSessionId;

    const stored = sessionStorage.getItem('findmate_active_session_id');
    if (stored) {
        widgetChatSessionId = stored;
        return widgetChatSessionId;
    }

    try {
        const session = await apiFetch('/chat/sessions', {
            method: 'POST',
            body: JSON.stringify({ title: 'Customer Care Inquiry' }),
        });
        widgetChatSessionId = session.id;
        sessionStorage.setItem('findmate_active_session_id', session.id);
        return widgetChatSessionId;
    } catch (err) {
        console.warn('Failed to start chat session:', err.message);
        return null;
    }
}

async function sendWidgetMessage(text) {
    const stream = document.getElementById('ai-widget-messages');
    const input = document.getElementById('ai-widget-input');
    const sendBtn = document.getElementById('ai-widget-send');
    const p = getRelativePath;

    const isAuth = window.Auth && window.Auth.isAuthenticated();
    if (!isAuth) {
        stream.innerHTML += `
            <div class="ai-chat-msg ai-msg-user">
                <div class="ai-msg-bubble">${escapeHtml(text)}</div>
            </div>
            <div class="ai-chat-msg ai-msg-bot">
                <div class="ai-msg-bubble">
                    🔒 Please log in or register to chat with FindMate AI and query your reports.
                    <div style="margin-top:0.6rem;display:flex;gap:0.4rem;">
                        <a href="${p('auth.html')}?mode=login" class="btn btn-primary btn-sm">Log In</a>
                        <a href="${p('auth.html')}?mode=register" class="btn btn-outline btn-sm">Register</a>
                    </div>
                </div>
            </div>
        `;
        scrollWidgetToBottom();
        return;
    }

    stream.innerHTML += `
        <div class="ai-chat-msg ai-msg-user">
            <div class="ai-msg-bubble">${escapeHtml(text)}</div>
        </div>
    `;
    scrollWidgetToBottom();

    const typingId = `widget-typing-${Date.now()}`;
    stream.innerHTML += `
        <div class="ai-chat-msg ai-msg-bot" id="${typingId}">
            <div class="ai-typing-indicator">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;
    scrollWidgetToBottom();

    if (input) input.disabled = true;
    if (sendBtn) sendBtn.disabled = true;

    try {
        const sessionId = await ensureWidgetSession();
        if (!sessionId) {
            throw new Error('Could not establish chat session. Please log in.');
        }

        const turn = await apiFetch(`/chat/sessions/${sessionId}/messages`, {
            method: 'POST',
            body: JSON.stringify({ content: text }),
        });

        document.getElementById(typingId)?.remove();

        const actionBadge = turn.action_performed
            ? `<div class="ai-action-pill">⚙️ Action: ${escapeHtml(turn.action_performed)}</div>`
            : '';

        stream.innerHTML += `
            <div class="ai-chat-msg ai-msg-bot">
                <div class="ai-msg-bubble">
                    ${actionBadge}
                    <div>${escapeHtml(turn.assistant_message.content)}</div>
                </div>
            </div>
        `;
        scrollWidgetToBottom();
    } catch (err) {
        document.getElementById(typingId)?.remove();
        stream.innerHTML += `
            <div class="ai-chat-msg ai-msg-bot">
                <div class="ai-msg-bubble" style="border-color:var(--color-danger);color:var(--color-danger);">
                    ❌ Sorry, I encountered an issue: ${escapeHtml(err.message)}. Please try again.
                </div>
            </div>
        `;
        scrollWidgetToBottom();
    } finally {
        if (input) {
            input.disabled = false;
            input.focus();
        }
        if (sendBtn) sendBtn.disabled = false;
    }
}

function scrollWidgetToBottom() {
    const stream = document.getElementById('ai-widget-messages');
    if (stream) stream.scrollTop = stream.scrollHeight;
}

function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;')
        .replace(/\n/g, '<br>');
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
                applyPic2DashboardLayout();
            }
        }
    } catch (_) {}
}

// ── DOM Initialization ──────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    if (window.Auth) {
        window.Auth._hydrateFromStorage();
    }

    applyPic2DashboardLayout();
    initAiChatWidget();

    if (window.Auth) {
        window.Auth.onAuthStateChange(() => {
            applyPic2DashboardLayout();
        });
        await window.Auth.init();
    }

    if (!CONFIG.SUPABASE_URL || !CONFIG.SUPABASE_ANON_KEY) {
        await syncPublicConfig();
    }
});

/**
 * auth.js — Supabase Authentication & Profile Management for Lost & Found
 *
 * Handles:
 * - Supabase Auth registration, login, logout, and session lifecycle
 * - Instant session & profile persistence via localStorage across page navigation
 * - Automatic JWT token caching for FastAPI calls
 * - Fetching and caching the user's role and verified Profile from FastAPI
 */

const Auth = {
    _supabase: null,
    _session: null,
    _profile: null,
    _initPromise: null,

    /**
     * Restore cached session and profile from localStorage synchronously
     * so that the UI never flickers to logged-out on page navigation.
     */
    _hydrateFromStorage() {
        try {
            const cachedSession = localStorage.getItem('findmate_session');
            if (cachedSession) {
                const parsed = JSON.parse(cachedSession);
                if (parsed && (parsed.access_token || parsed.user)) {
                    this._session = parsed;
                }
            }
            const cachedProfile = localStorage.getItem('findmate_profile');
            if (cachedProfile) {
                const parsed = JSON.parse(cachedProfile);
                if (parsed && parsed.id) {
                    this._profile = parsed;
                }
            }
        } catch (_) {}
    },

    /**
     * Initialize Supabase client if credentials are configured and SDK is present.
     */
    async init() {
        this._hydrateFromStorage();

        if (this._initPromise) {
            return this._initPromise;
        }
        if (this._supabase) {
            return;
        }

        if (window.supabase && CONFIG.SUPABASE_URL && CONFIG.SUPABASE_ANON_KEY) {
            this._supabase = window.supabase.createClient(
                CONFIG.SUPABASE_URL,
                CONFIG.SUPABASE_ANON_KEY
            );

            this._initPromise = (async () => {
                this._supabase.auth.onAuthStateChange(async (event, session) => {
                    if (session) {
                        this._session = session;
                        try {
                            localStorage.setItem('findmate_session', JSON.stringify(session));
                        } catch (_) {}
                        await this.loadProfile();
                    } else if (event === 'SIGNED_OUT') {
                        this._session = null;
                        this._profile = null;
                        try {
                            localStorage.removeItem('findmate_session');
                            localStorage.removeItem('findmate_profile');
                        } catch (_) {}
                    }
                    this.notifyAuthStateChange(event, session);
                });

                if (!this._session) {
                    try {
                        const { data } = await this._supabase.auth.getSession();
                        if (data?.session) {
                            this._session = data.session;
                            localStorage.setItem('findmate_session', JSON.stringify(data.session));
                            await this.loadProfile();
                            this.notifyAuthStateChange('INITIAL_SESSION', data.session);
                        }
                    } catch (_) {}
                }
            })();
            try {
                await this._initPromise;
            } finally {
                this._initPromise = null;
            }
        }
    },

    async _getClient() {
        if (!this._supabase) {
            await this.init();
        }
        if (!this._supabase) {
            if (!window.supabase) {
                throw new Error("The authentication library did not load. Check your internet connection and reload the page.");
            }
            throw new Error("Authentication is not configured. Set the Supabase project URL and public anon key in frontend/js/app.js.");
        }
        return this._supabase;
    },

    /**
     * Get current access token if user is signed in.
     */
    async getAccessToken() {
        if (this._session?.access_token) {
            return this._session.access_token;
        }
        if (this._supabase) {
            try {
                const { data } = await this._supabase.auth.getSession();
                if (data?.session) {
                    this._session = data.session;
                    try {
                        localStorage.setItem('findmate_session', JSON.stringify(data.session));
                    } catch (_) {}
                    return this._session.access_token;
                }
            } catch (_) {}
        }
        return null;
    },

    /**
     * Register a new community member.
     */
    async register(email, password, fullName, studentOrStaffId, department) {
        const client = await this._getClient();
        const { data, error } = await client.auth.signUp({
            email,
            password,
            options: {
                data: {
                    full_name: fullName,
                    student_or_staff_id: studentOrStaffId,
                    department: department,
                },
            },
        });
        if (error) throw error;
        if (data?.session) {
            this._session = data.session;
            try {
                localStorage.setItem('findmate_session', JSON.stringify(data.session));
            } catch (_) {}
            await this.loadProfile();
        }
        return data;
    },

    /**
     * Login with email and password.
     */
    async login(email, password) {
        const client = await this._getClient();
        const { data, error } = await client.auth.signInWithPassword({
            email,
            password,
        });
        if (error) throw error;
        this._session = data.session;
        try {
            localStorage.setItem('findmate_session', JSON.stringify(data.session));
        } catch (_) {}
        await this.loadProfile();
        return data;
    },

    async sendPasswordResetEmail(email) {
        const client = await this._getClient();
        const redirectUrl = new URL(window.location.href);
        redirectUrl.search = "?mode=reset";
        redirectUrl.hash = "";
        const { error } = await client.auth.resetPasswordForEmail(email, {
            redirectTo: redirectUrl.toString(),
        });
        if (error) throw error;
    },

    async updatePassword(password) {
        const client = await this._getClient();
        const { data, error } = await client.auth.updateUser({ password });
        if (error) throw error;
        if (data?.session) {
            this._session = data.session;
            try {
                localStorage.setItem('findmate_session', JSON.stringify(data.session));
            } catch (_) {}
        }
        return data;
    },

    /**
     * Sign out current user.
     */
    async logout() {
        try {
            localStorage.removeItem('findmate_session');
            localStorage.removeItem('findmate_profile');
        } catch (_) {}
        if (this._supabase) {
            try {
                await this._supabase.auth.signOut();
            } catch (_) {}
        }
        this._session = null;
        this._profile = null;
        this.notifyAuthStateChange('SIGNED_OUT', null);
    },

    /**
     * Fetch user profile from FastAPI backend (/api/auth/me) using verified Bearer token.
     */
    async loadProfile() {
        try {
            const token = await this.getAccessToken();
            if (!token) return this._profile;

            const res = await apiFetch("/auth/me", {
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });
            if (res && res.id) {
                this._profile = res;
                try {
                    localStorage.setItem('findmate_profile', JSON.stringify(res));
                } catch (_) {}
            }
            return this._profile;
        } catch (err) {
            console.warn("Could not load backend profile:", err.message);
            // Retain cached profile on transient network errors
            return this._profile;
        }
    },

    /**
     * Update current user profile via FastAPI backend.
     */
    async updateProfile(updateData) {
        const token = await this.getAccessToken();
        if (!token) throw new Error("User is not authenticated.");

        this._profile = await apiFetch("/auth/me", {
            method: "PATCH",
            headers: {
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(updateData),
        });
        if (this._profile) {
            try {
                localStorage.setItem('findmate_profile', JSON.stringify(this._profile));
            } catch (_) {}
        }
        return this._profile;
    },

    /**
     * Get cached profile.
     */
    getProfile() {
        return this._profile;
    },

    /**
     * Check if current user is logged in.
     */
    isAuthenticated() {
        return Boolean(this._session && (this._session.user || this._session.access_token));
    },

    /**
     * Check current role.
     */
    getRole() {
        return this._profile?.role || "MEMBER";
    },

    isAdmin() {
        return this.getRole() === "ADMINISTRATOR";
    },

    isSecurity() {
        return this.getRole() === "SECURITY";
    },

    // ── Subscribers for Auth State Change ──
    _listeners: [],
    onAuthStateChange(callback) {
        this._listeners.push(callback);
    },
    notifyAuthStateChange(event, session) {
        for (const cb of this._listeners) {
            try {
                cb(event, session, this._profile);
            } catch (e) {
                console.error("Auth listener error:", e);
            }
        }
    },
};

// Auto-hydrate immediately when script tags evaluate
if (typeof window !== "undefined") {
    Auth._hydrateFromStorage();
    window.Auth = Auth;
}

/**
 * auth.js — Supabase Authentication & Profile Management for Lost & Found
 *
 * Handles:
 * - Supabase Auth registration, login, logout, and session lifecycle
 * - Automatic JWT token caching for FastAPI calls
 * - Fetching and caching the user's role and verified Profile from FastAPI
 */

const Auth = {
    _supabase: null,
    _session: null,
    _profile: null,

    /**
     * Initialize Supabase client if credentials are configured and SDK is present.
     */
    init() {
        if (window.supabase && CONFIG.SUPABASE_URL && CONFIG.SUPABASE_ANON_KEY) {
            this._supabase = window.supabase.createClient(
                CONFIG.SUPABASE_URL,
                CONFIG.SUPABASE_ANON_KEY
            );

            // Listen for auth state changes
            this._supabase.auth.onAuthStateChange(async (event, session) => {
                this._session = session;
                if (session) {
                    await this.loadProfile();
                } else {
                    this._profile = null;
                }
                this.notifyAuthStateChange(event, session);
            });
        }
    },

    /**
     * Get current access token if user is signed in.
     */
    async getAccessToken() {
        if (!this._supabase) return null;
        if (!this._session) {
            const { data } = await this._supabase.auth.getSession();
            this._session = data?.session || null;
        }
        return this._session?.access_token || null;
    },

    /**
     * Register a new community member.
     */
    async register(email, password, fullName, studentOrStaffId, department) {
        if (!this._supabase) {
            throw new Error("Supabase client is not configured.");
        }
        const { data, error } = await this._supabase.auth.signUp({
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
        return data;
    },

    /**
     * Login with email and password.
     */
    async login(email, password) {
        if (!this._supabase) {
            throw new Error("Supabase client is not configured.");
        }
        const { data, error } = await this._supabase.auth.signInWithPassword({
            email,
            password,
        });
        if (error) throw error;
        this._session = data.session;
        await this.loadProfile();
        return data;
    },

    /**
     * Sign out current user.
     */
    async logout() {
        if (this._supabase) {
            await this._supabase.auth.signOut();
        }
        this._session = null;
        this._profile = null;
    },

    /**
     * Fetch user profile from FastAPI backend (/api/auth/me) using verified Bearer token.
     */
    async loadProfile() {
        try {
            const token = await this.getAccessToken();
            if (!token) return null;

            this._profile = await apiFetch("/auth/me", {
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });
            return this._profile;
        } catch (err) {
            console.warn("Could not load backend profile:", err.message);
            return null;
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
        return Boolean(this._session && this._session.user);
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

// Auto-initialize when script loads
if (typeof window !== "undefined") {
    window.Auth = Auth;
}

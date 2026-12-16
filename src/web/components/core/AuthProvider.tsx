import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from "react";

interface AuthContextType {
    token: string | null;
    user: any | null;
    guilds: any[];
    selectedGuildId: string | null;
    isAuthenticated: boolean;
    loading: boolean;
    login: (token: string, user: any, discordToken?: string, isSessionOnly?: boolean) => void;
    logout: () => void;
    setSelectedGuildId: (id: string) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

import { API_URL } from "../../lib/api";

export const AuthProvider = ({ children }: { children: ReactNode }) => {
    const getSafeItem = (key: string) => {
        try {
            return localStorage.getItem(key) || sessionStorage.getItem(key);
        } catch (e) {
            return null;
        }
    };

    const getSafeJSON = (key: string) => {
        const item = getSafeItem(key);
        if (!item) return null;
        try {
            return JSON.parse(item);
        } catch (e) {
            return null;
        }
    };

    const [token, setToken] = useState<string | null>(getSafeItem("token"));
    const [loading, setLoading] = useState(Boolean(getSafeItem("token")));
    const [user, setUser] = useState<any | null>(getSafeJSON("user"));
    const [guilds, setGuilds] = useState<any[]>([]);
    const [selectedGuildId, setSelectedGuildId] = useState<string | null>(getSafeItem("selectedGuildId"));

    const login = useCallback((newToken: string, newUser: any, _discordToken?: string, isSessionOnly: boolean = false) => {
        setToken(newToken);
        setUser(newUser);
        const storage = isSessionOnly ? sessionStorage : localStorage;
        try {
            const otherStorage = isSessionOnly ? localStorage : sessionStorage;
            otherStorage.removeItem("token");
            otherStorage.removeItem("user");
            otherStorage.removeItem("is_session_only");
            storage.setItem("token", newToken);
            storage.setItem("user", JSON.stringify(newUser));
            storage.setItem("is_session_only", isSessionOnly ? "true" : "false");
            // discord_token is intentionally NOT stored in localStorage/sessionStorage.
            // It lives exclusively in an httponly cookie set by the backend,
            // making it invisible to JavaScript and immune to XSS attacks.
        } catch (e) {
            console.error("Error saving to storage:", e);
        }
    }, []);

    const logout = useCallback(() => {
        // Fire and forget logout to backend to clear httponly cookies
        fetch(`${API_URL}/dashboard/auth/logout`, { method: "POST", credentials: "include" }).catch(() => {});
        
        setToken(null);
        setUser(null);
        setGuilds([]);
        setSelectedGuildId(null);
        try {
            for (const storage of [localStorage, sessionStorage]) {
                storage.removeItem("token");
                storage.removeItem("user");
                storage.removeItem("selectedGuildId");
                storage.removeItem("is_session_only");
            }
        } catch (e) {
            console.error("Error clearing storage:", e);
        }
    }, []);

    // --- USER & GUILDS LADEN ---
    useEffect(() => {
        if (!token) {
            setLoading(false);
            return;
        }
        const controller = new AbortController();
        setLoading(true);
        fetch(`${API_URL}/dashboard/auth/me`, {
                headers: {
                    // JWT for identity verification
                    "Authorization": `Bearer ${token}`,
                    // No X-Discord-Token header — the backend reads it from the
                    // httponly cookie automatically via credentials:'include'.
                    // This prevents XSS from ever accessing the Discord token.
                },
                // This sends the httponly discord_token cookie to the backend.
                // The discord_token itself is never readable by JavaScript.
                credentials: "include",
                signal: controller.signal,
            })
                .then(async (res) => {
                    if (res.status === 401) {
                        logout();
                        return null;
                    }
                    if (!res.ok) throw new Error(`Failed to fetch user data (${res.status})`);
                    return res.json();
                })
                .then(data => {
                    if (!data || controller.signal.aborted) return;
                    if (data.user) setUser(data.user);
                    if (data.guilds) {
                        setGuilds(data.guilds);
                    }
                })
                .catch(error => {
                    if (!controller.signal.aborted) {
                        console.warn("Session validation is temporarily unavailable; keeping the current login:", error);
                    }
                })
                .finally(() => {
                    if (!controller.signal.aborted) setLoading(false);
                });
        return () => controller.abort();
    }, [token, logout]);

    return (
        <AuthContext.Provider value={{
            token, user, guilds, selectedGuildId,
            isAuthenticated: !!token, loading,
            login, logout, setSelectedGuildId: (id) => {
                setSelectedGuildId(id);
                try {
                    localStorage.setItem("selectedGuildId", id);
                } catch (e) {
                    console.error("Error saving selectedGuildId to localStorage:", e);
                }
            }
        }}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => useContext(AuthContext)!;

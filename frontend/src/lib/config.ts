/**
 * Central configuration for Axiom Signal Frontend.
 * All client requests route through same-origin Next.js BFF (/api/*) endpoints;
 * backend URLs are server-only env vars (LOCAL_BACKEND_URL / BACKEND_URL).
 */

export const API_BASE_URL = "";
export const WS_BASE_URL = "";

export const CONFIG = {
    API_BASE_URL,
    WS_BASE_URL,
    ENDPOINTS: {
        TASKS: `/api/agent/task`,
        VERDICT: `/api/verdict`,
        NOTIFICATIONS: `/ws/notifications`,
    },
};

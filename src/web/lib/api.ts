const configuredApiUrl = import.meta.env.VITE_API_URL?.replace(/\/+$/, "");
const isLocalDevelopment =
    import.meta.env.DEV &&
    typeof window !== "undefined" &&
    (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1");

export const API_URL = configuredApiUrl || (isLocalDevelopment ? "http://localhost:8040/v1" : "/v1");

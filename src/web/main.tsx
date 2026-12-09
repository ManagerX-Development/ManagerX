import React from "react";
import { createRoot } from "react-dom/client";
import { HelmetProvider } from "react-helmet-async";
import App from "./App.tsx";
import "./index.css";

const chunkReloadKey = "managerx:chunk-reload";

window.addEventListener("vite:preloadError", (event) => {
  event.preventDefault();

  try {
    const lastReload = Number(sessionStorage.getItem(chunkReloadKey) || 0);
    if (Date.now() - lastReload < 60_000) {
      console.error("Dashboard-Modul konnte nach dem Neuladen nicht geladen werden.", event);
      return;
    }
    sessionStorage.setItem(chunkReloadKey, String(Date.now()));
  } catch (error) {
    console.error("Dashboard konnte nicht automatisch neu geladen werden.", error);
    return;
  }

  window.location.reload();
});

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <HelmetProvider>
      <App />
    </HelmetProvider>
  </React.StrictMode>
);

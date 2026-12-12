import React from "react";
import { resolveMediaUrl } from "./webProfileCatalog";

interface AvatarWithFrameProps {
  avatarUrl?: string;
  displayName?: string;
  frame?: string;
  size?: "md" | "lg";
}

export function AvatarWithFrame({
  avatarUrl,
  displayName = "U",
  frame = "cosmic",
  size = "lg",
}: AvatarWithFrameProps) {
  const resolved = resolveMediaUrl(avatarUrl);
  const sizeClass = size === "lg" ? "w-28 h-28" : "w-20 h-20";
  const initial = (displayName || "U").trim().charAt(0).toUpperCase();

  const frameGradientMap: Record<string, string> = {
    cosmic:
      "conic-gradient(from 0deg, #9333ea, #ec4899, #3b82f6, #c084fc, #9333ea)",
    crimson:
      "conic-gradient(from 0deg, #ef4444, #f97316, #dc2626, #fb7185, #ef4444)",
    cyber:
      "conic-gradient(from 0deg, #06b6d4, #3b82f6, #22d3ee, #818cf8, #06b6d4)",
    gold:
      "conic-gradient(from 0deg, #facc15, #f59e0b, #fef08a, #d97706, #facc15)",
    emerald:
      "conic-gradient(from 0deg, #10b981, #34d399, #059669, #2dd4bf, #10b981)",
    holo:
      "conic-gradient(from 0deg, #38bdf8, #e879f9, #facc15, #34d399, #38bdf8)",
    rainbow:
      "conic-gradient(from 0deg, #ef4444, #f59e0b, #22c55e, #06b6d4, #6366f1, #ec4899, #ef4444)",
    shadow:
      "conic-gradient(from 0deg, #111827, #dc2626, #09090b, #991b1b, #111827)",
  };

  const frameGlowMap: Record<string, string> = {
    cosmic: "0 0 34px rgba(168, 85, 247, 0.75), inset 0 0 18px rgba(147, 51, 234, 0.5)",
    crimson: "0 0 34px rgba(239, 68, 68, 0.75)",
    cyber: "0 0 34px rgba(34, 211, 238, 0.7)",
    gold: "0 0 34px rgba(250, 204, 21, 0.7)",
    emerald: "0 0 34px rgba(16, 185, 129, 0.7)",
    holo: "0 0 34px rgba(232, 121, 249, 0.7)",
    rainbow: "0 0 34px rgba(168, 85, 247, 0.65)",
    shadow: "0 0 32px rgba(220, 38, 38, 0.6)",
  };

  const hasFrame = frame && frame !== "none" && frameGradientMap[frame];

  return (
    <div className={`relative ${sizeClass} mx-auto flex items-center justify-center`}>
      {hasFrame && (
        <>
          {/* Outer atmospheric aura */}
          <div
            className="absolute -inset-3.5 rounded-full opacity-45 blur-xl pointer-events-none animate-pulse"
            style={{ background: frameGradientMap[frame] }}
          />
          {/* Primary rotating frame ring */}
          <div
            className="absolute -inset-1.5 rounded-full opacity-95 animate-spin"
            style={{
              background: frameGradientMap[frame],
              animationDuration: "7s",
              boxShadow: frameGlowMap[frame],
            }}
          />
          {/* Counter-rotating subtle energy ring */}
          <div
            className="absolute -inset-2.5 rounded-full opacity-40 border border-dashed border-white/40 animate-spin pointer-events-none"
            style={{
              animationDuration: "18s",
              animationDirection: "reverse",
            }}
          />
        </>
      )}

      <div className="relative w-full h-full rounded-full p-[3px] bg-[#10090c] overflow-hidden shadow-2xl ring-1 ring-white/15">
        <div className="w-full h-full rounded-full overflow-hidden bg-white/10 flex items-center justify-center">
          {resolved ? (
            <img
              src={resolved}
              alt={displayName}
              className="w-full h-full object-cover"
            />
          ) : (
            <span className="text-3xl font-black text-white/90">{initial}</span>
          )}
        </div>
      </div>
    </div>
  );
}

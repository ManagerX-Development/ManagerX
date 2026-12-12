import React from "react";
import { BACKGROUND_PRESETS, resolveMediaUrl } from "./webProfileCatalog";

interface ProfileBackgroundProps {
  bgType: string;
  bgValue: string;
  bgBlur: number;
  bgDarken: number;
  bgEffect: string;
  contained?: boolean;
  videoMuted?: boolean;
}

const PARTICLES = [
  { top: "8%", left: "12%", size: 4, delay: "0s", dur: "4.2s" },
  { top: "22%", left: "84%", size: 3, delay: "1.1s", dur: "5.2s" },
  { top: "36%", left: "26%", size: 5, delay: "0.5s", dur: "6.0s" },
  { top: "64%", left: "16%", size: 4, delay: "0.9s", dur: "4.8s" },
  { top: "74%", left: "76%", size: 5, delay: "1.8s", dur: "5.4s" },
  { top: "42%", left: "52%", size: 3, delay: "2.3s", dur: "5.5s" },
  { top: "16%", left: "62%", size: 4, delay: "0.4s", dur: "5.8s" },
  { top: "86%", left: "34%", size: 3, delay: "1.5s", dur: "4.9s" },
  { top: "52%", left: "90%", size: 4, delay: "2.6s", dur: "6.2s" },
  { top: "12%", left: "40%", size: 2, delay: "0.8s", dur: "3.9s" },
  { top: "60%", left: "66%", size: 3, delay: "2.0s", dur: "4.7s" },
  { top: "80%", left: "54%", size: 4, delay: "1.3s", dur: "5.1s" },
];

export function ProfileBackground({
  bgType,
  bgValue,
  bgBlur,
  bgDarken,
  bgEffect,
  contained = false,
  videoMuted = true,
}: ProfileBackgroundProps) {
  const positionClass = contained ? "absolute inset-0" : "fixed inset-0";
  const preset = BACKGROUND_PRESETS.find((p) => p.id === bgValue) || BACKGROUND_PRESETS[0];

  let backgroundStyle: React.CSSProperties = { background: preset.css };
  const mediaUrl =
    bgType === "image" || bgType === "video" ? resolveMediaUrl(bgValue) : "";

  if (bgType === "gradient" && bgValue) {
    if (bgValue.includes(",")) {
      const [c1, c2] = bgValue.split(",").map((s) => s.trim());
      backgroundStyle = {
        background: `radial-gradient(circle at 25% 25%, ${c1}99 0%, transparent 55%), radial-gradient(circle at 75% 75%, ${c2}99 0%, transparent 55%), linear-gradient(135deg, ${c1} 0%, #060609 60%, ${c2} 100%)`,
      };
    } else {
      backgroundStyle = { background: bgValue };
    }
  }

  return (
    <div className={`${positionClass} overflow-hidden pointer-events-none select-none z-0 bg-[#050408]`}>
      {bgType === "video" && mediaUrl ? (
        <video
          key={mediaUrl}
          src={mediaUrl}
          autoPlay
          loop
          muted={videoMuted}
          playsInline
          preload="metadata"
          className="w-full h-full object-cover transition-all duration-500"
          style={{
            filter: bgBlur > 0 ? `blur(${bgBlur}px)` : undefined,
            transform: "scale(1.06)",
          }}
        />
      ) : bgType === "image" && mediaUrl ? (
        <img
          src={mediaUrl}
          alt=""
          className="w-full h-full object-cover transition-all duration-500"
          style={{
            filter: bgBlur > 0 ? `blur(${bgBlur}px)` : undefined,
            transform: "scale(1.08)",
          }}
        />
      ) : (
        <div
          className="w-full h-full transition-all duration-500"
          style={{
            ...backgroundStyle,
            filter: bgBlur > 0 ? `blur(${Math.min(24, Math.round(bgBlur * 0.4))}px)` : undefined,
            transform: "scale(1.06)",
          }}
        />
      )}

      {/* Darken + Cinematic Vignette */}
      <div
        className="absolute inset-0 transition-opacity duration-300"
        style={{ backgroundColor: `rgba(4, 4, 7, ${Math.max(0, Math.min(0.92, bgDarken / 100))})` }}
      />
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(circle at 50% 45%, transparent 35%, rgba(0, 0, 0, 0.55) 100%)",
        }}
      />

      {/* Aurora Effect */}
      {bgEffect === "aurora" && (
        <div className="absolute inset-0 overflow-hidden opacity-60">
          <div
            className="absolute -top-1/4 -left-1/4 w-[80%] h-[80%] rounded-full blur-[110px] animate-pulse"
            style={{
              background:
                "radial-gradient(circle, rgba(168,85,247,0.35), rgba(56,189,248,0.18), transparent 70%)",
              animationDuration: "8s",
            }}
          />
          <div
            className="absolute -bottom-1/4 -right-1/4 w-[75%] h-[75%] rounded-full blur-[110px] animate-pulse"
            style={{
              background:
                "radial-gradient(circle, rgba(239,68,68,0.3), rgba(236,72,153,0.18), transparent 70%)",
              animationDuration: "10s",
              animationDelay: "2s",
            }}
          />
        </div>
      )}

      {/* Grid Effect */}
      {bgEffect === "grid" && (
        <div
          className="absolute inset-0 opacity-25"
          style={{
            backgroundImage:
              "linear-gradient(rgba(255,255,255,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.08) 1px, transparent 1px)",
            backgroundSize: "44px 44px",
            maskImage: "radial-gradient(circle at 50% 50%, black 35%, transparent 85%)",
            WebkitMaskImage: "radial-gradient(circle at 50% 50%, black 35%, transparent 85%)",
          }}
        />
      )}

      {/* Particles / Stars */}
      {(bgEffect === "sparkles" ||
        bgEffect === "ember" ||
        bgEffect === "snow" ||
        bgEffect === "stars") && (
        <div className="absolute inset-0">
          {PARTICLES.map((dot, idx) => (
            <span
              key={idx}
              className="absolute rounded-full animate-pulse"
              style={{
                top: dot.top,
                left: dot.left,
                width: `${bgEffect === "stars" ? Math.max(2, dot.size - 1) : dot.size}px`,
                height: `${bgEffect === "stars" ? Math.max(2, dot.size - 1) : dot.size}px`,
                animationDelay: dot.delay,
                animationDuration: dot.dur,
                backgroundColor:
                  bgEffect === "ember"
                    ? "rgba(251, 146, 60, 0.85)"
                    : bgEffect === "snow"
                      ? "rgba(255, 255, 255, 0.85)"
                      : bgEffect === "stars"
                        ? "rgba(224, 242, 254, 0.9)"
                        : "rgba(255, 220, 175, 0.75)",
                boxShadow:
                  bgEffect === "ember"
                    ? "0 0 14px rgba(239, 68, 68, 0.9)"
                    : bgEffect === "stars"
                      ? "0 0 12px rgba(56, 189, 248, 0.7)"
                      : "0 0 12px rgba(255, 255, 255, 0.65)",
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
}

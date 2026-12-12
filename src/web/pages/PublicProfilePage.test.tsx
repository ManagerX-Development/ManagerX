/** @vitest-environment jsdom */
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import PublicProfilePage from "./PublicProfilePage";

vi.mock("../components/core/AuthProvider", () => ({
  useAuth: () => ({ user: null, isAuthenticated: false }),
}));

vi.mock("../components/layout/SEO", () => ({
  SEO: () => null,
}));

const sampleResponse = {
  success: true,
  profile: {
    user_id: "123",
    handle: "lennypegauofficial",
    display_name: "LennyPegauOfficial",
    avatar_url: "",
    avatar_frame: "cosmic",
    name_color_mode: "gradient",
    name_color_primary: "#ff8a3d",
    name_color_secondary: "#86efac",
    location: "Pegau, Sachsen",
    bio: "Founder @ Leipzig Roleplay | VC\nFounder @ ManagerX",
    card_color: "#24090c",
    card_opacity: 72,
    accent_color: "#ef4444",
    bg_type: "preset",
    bg_value: "crimson-night",
    bg_blur: 16,
    bg_darken: 55,
    bg_effect: "sparkles",
    badges: ["early_supporter", "team", "creator", "partner"],
    granted_badges: ["early_supporter", "team", "partner"],
    links: [
      { id: "1", platform: "youtube", label: "YouTube", url: "https://youtube.com/@lenny" },
      { id: "2", platform: "github", label: "GitHub", url: "https://github.com/lenny" },
    ],
    featured_server_slug: "lrp",
    is_public: true,
    views: 36,
  },
  my_servers: [
    {
      slug: "lrp",
      guild_id: "999",
      name: "Leipzig Roleplay | VC",
      subtitle: "Leipzig Roleplay",
      description: "Leipzig Roleplay ist ein Emergency Hamburg Roleplay Server",
      icon_url: "",
      invite_url: "https://discord.gg/lrp",
      accent_color: "#ef4444",
      card_color: "#24090c",
      card_opacity: 72,
      bg_type: "preset",
      bg_value: "crimson-night",
      bg_blur: 16,
      bg_darken: 55,
      bg_effect: "sparkles",
      badges: ["partner", "roleplay"],
      granted_badges: ["partner"],
      links: [],
      is_public: true,
      views: 12,
    },
  ],
  featured_server: {
    slug: "lrp",
    guild_id: "999",
    name: "Leipzig Roleplay | VC",
    subtitle: "Leipzig Roleplay",
    description: "Leipzig Roleplay ist ein Emergency Hamburg Roleplay Server",
    icon_url: "",
    invite_url: "https://discord.gg/lrp",
    accent_color: "#ef4444",
    card_color: "#24090c",
    card_opacity: 72,
    bg_type: "preset",
    bg_value: "crimson-night",
    bg_blur: 16,
    bg_darken: 55,
    bg_effect: "sparkles",
    badges: ["partner", "roleplay"],
    granted_badges: ["partner"],
    links: [],
    is_public: true,
    views: 12,
  },
};

describe("PublicProfilePage", () => {
  beforeEach(() => {
    global.fetch = vi.fn(async () => ({
      ok: true,
      json: async () => sampleResponse,
    })) as unknown as typeof fetch;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders profile card, badges, links, my servers, views, and featured server card", async () => {
    render(
      <MemoryRouter initialEntries={["/u/lennypegauofficial"]}>
        <Routes>
          <Route path="/u/:handle" element={<PublicProfilePage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText("LennyPegauOfficial")).toBeTruthy();
    expect(screen.getByText("@lennypegauofficial")).toBeTruthy();
    expect(screen.getByText("Pegau, Sachsen")).toBeTruthy();
    expect(screen.getByText("Founder @ ManagerX")).toBeTruthy();
    expect(screen.getByText("YouTube")).toBeTruthy();
    expect(screen.getByText("GitHub")).toBeTruthy();
    expect(screen.getByText("36 Aufrufe")).toBeTruthy();
    expect(screen.getByText("Meine Server")).toBeTruthy();
    expect(screen.getByText("Server beitreten")).toBeTruthy();
    expect(screen.getByLabelText("Early Supporter")).toBeTruthy();
    expect(screen.getByLabelText("Creator")).toBeTruthy();
  });
});

/** @vitest-environment jsdom */
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import BlogPage from "./BlogPage";

vi.mock("../components/layout/Navbar", () => ({ Navbar: () => null }));
vi.mock("../components/layout/Footer", () => ({ Footer: () => null }));
vi.mock("../components/core/PremiumMarkdown", () => ({
  PremiumMarkdown: ({ content }: { content: string }) => <div>{content}</div>,
}));

const post = {
  id: 1,
  post_type: "announcement" as const,
  title: "ManagerX ist zurück",
  slug: "managerx-ist-zuruck",
  content: "Der Beitrag ist wieder erreichbar.",
  excerpt: null,
  cover_image: null,
  author_id: "1",
  author_name: "ManagerX",
  tags: "",
  view_count: 0,
  created_at: "2026-12-09T10:38:43",
  updated_at: "2026-12-09T10:38:43",
};

describe("BlogPage", () => {
  beforeEach(() => {
    window.scrollTo = vi.fn();
    vi.spyOn(console, "error").mockImplementation(() => {});
    global.fetch = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/dashboard/cms/posts")) {
        return {
          ok: true,
          json: async () => ({ success: true, data: [post] }),
        } as Response;
      }
      if (url.endsWith("/dashboard/cms/tags")) {
        return {
          ok: true,
          json: async () => ({ success: true, data: [] }),
        } as Response;
      }
      return {
        ok: false,
        status: 404,
        json: async () => ({ detail: "Post not found" }),
      } as Response;
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("opens a listed post when its slug endpoint returns 404", async () => {
    render(
      <MemoryRouter initialEntries={["/blog"]}>
        <Routes>
          <Route path="/blog" element={<BlogPage />} />
        </Routes>
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole("heading", { name: post.title }));

    expect(await screen.findByRole("heading", { level: 1, name: post.title })).toBeTruthy();
    expect(await screen.findByText(post.content)).toBeTruthy();
    await waitFor(() => expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining(`/posts/by-slug/${post.slug}`),
    ));
  });
});

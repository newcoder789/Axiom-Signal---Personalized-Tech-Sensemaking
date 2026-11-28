/**
 * Day 3B Part 0f: Verify middleware returns HTTP 307 to /api/auth/signin on protected pages
 * when unauthenticated, and passes through when authenticated.
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { NextRequest } from "next/server";

const mockGetToken = vi.fn();

vi.mock("next-auth/jwt", () => ({
    getToken: (...args: unknown[]) => mockGetToken(...args),
}));

import { middleware, config } from "@/middleware";

describe("Next.js auth middleware", () => {
    beforeEach(() => {
        mockGetToken.mockReset();
    });

    it("matcher covers all protected app pages and excludes /", () => {
        expect(config.matcher).toContain("/journal/:path*");
        expect(config.matcher).toContain("/focus/:path*");
        expect(config.matcher).toContain("/decide/:path*");
        expect(config.matcher).toContain("/explore/:path*");
        expect(config.matcher).toContain("/history/:path*");
        expect(config.matcher).toContain("/journal-new/:path*");
        expect(config.matcher).toContain("/settings/:path*");
        expect(config.matcher).not.toContain("/");
    });

    it.each(["/journal", "/focus", "/decide", "/explore", "/history", "/journal-new", "/settings"])(
        "returns 307 redirect to /api/auth/signin for unauthenticated GET %s",
        async (path) => {
            mockGetToken.mockResolvedValue(null);
            const req = new NextRequest(`http://localhost:3000${path}`);
            const res = await middleware(req);
            expect(res.status).toBe(307);
            const loc = res.headers.get("location") ?? "";
            expect(loc).toContain("/api/auth/signin");
        }
    );

    it("allows authenticated requests through (status 200)", async () => {
        mockGetToken.mockResolvedValue({ sub: "00000000-0000-4000-8000-000000000001" });
        const req = new NextRequest("http://localhost:3000/journal");
        const res = await middleware(req);
        expect(res.status).toBe(200);
        expect(res.headers.get("location")).toBeNull();
    });
});

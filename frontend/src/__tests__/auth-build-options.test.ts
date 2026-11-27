/**
 * Day 3A — Part B: buildAuthOptions — Demo Login production guard
 *
 * This file has NO vi.mock("@/lib/auth", ...) so the real module is used.
 * We still mock @/lib/db and drizzle-orm to avoid DB connections.
 */

import { describe, it, expect, vi } from "vitest";

vi.mock("@/lib/db", () => ({ db: { query: { users: { findFirst: vi.fn() } } } }));
vi.mock("drizzle-orm", () => ({
    eq: vi.fn(), and: vi.fn(), desc: vi.fn(),
    like: vi.fn(), or: vi.fn(), sql: vi.fn(),
    gte: vi.fn(), lte: vi.fn(),
}));
// next-auth providers don't need a live session in this test
vi.mock("next-auth", () => ({ default: vi.fn() }));

import { buildAuthOptions } from "@/lib/auth";

type ProviderEntry = { id?: string; name?: string };

describe("buildAuthOptions — Demo Login production guard", () => {
    it("(iv) Demo Login is NOT registered when NODE_ENV=production", () => {
        const opts = buildAuthOptions({
            NODE_ENV: "production",
            NEXTAUTH_SECRET: "secret-value",
            NEXTAUTH_URL: "https://example.com",
            GITHUB_ID: "gh-id",
            GITHUB_SECRET: "gh-secret",
        } as NodeJS.ProcessEnv);
        // In production, no CredentialsProvider (id="credentials") should be present.
        // Note: CredentialsProvider always sets p.name="Credentials" internally;
        // the custom name we pass goes to p.options. We check by p.id.
        const ids = opts.providers?.map((p: ProviderEntry) => p.id);
        expect(ids).not.toContain("credentials");
        // GitHub provider should still be present
        expect(ids?.some((id: string | undefined) =>
            typeof id === "string" && id.toLowerCase().includes("github")
        )).toBe(true);
    });

    it("(v) Demo Login IS registered when DEMO_LOGIN_ENABLED=true + non-production", () => {
        const opts = buildAuthOptions({
            NODE_ENV: "development",
            DEMO_LOGIN_ENABLED: "true",
            NEXTAUTH_SECRET: "secret-value",
            NEXTAUTH_URL: "http://localhost:3000",
            GITHUB_ID: "gh-id",
            GITHUB_SECRET: "gh-secret",
        } as NodeJS.ProcessEnv);
        // CredentialsProvider sets id="credentials"; p.name is always "Credentials" (next-auth internals),
        // the custom name we set is in p.options. We identify the demo provider by its id.
        const ids = opts.providers?.map((p: ProviderEntry) => p.id);
        expect(ids).toContain("credentials");
    });

    it("(vi) Demo Login is NOT registered when DEMO_LOGIN_ENABLED unset (non-production)", () => {
        const opts = buildAuthOptions({
            NODE_ENV: "development",
            NEXTAUTH_SECRET: "secret-value",
            NEXTAUTH_URL: "http://localhost:3000",
            GITHUB_ID: "gh-id",
            GITHUB_SECRET: "gh-secret",
        } as NodeJS.ProcessEnv);
        const ids = opts.providers?.map((p: ProviderEntry) => p.id);
        expect(ids).not.toContain("credentials");
    });
});

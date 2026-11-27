/**
 * Day 3A — Part A: api-auth helpers and guest UUID elimination
 *
 * Tests that run fully offline (no DB, no network, no real LLM calls).
 */

import { describe, it, expect, vi, beforeEach } from "vitest";

// ─── Mocks ───────────────────────────────────────────────────────────────────

vi.mock("next/server", () => ({
    NextResponse: {
        json: (body: unknown, init?: { status?: number }) => ({
            _body: body,
            _status: init?.status ?? 200,
        }),
    },
    NextRequest: class {},
}));

vi.mock("next-auth", () => ({
    default: vi.fn(),
    getServerSession: vi.fn(),
}));

// Stub out auth and db so imports don't trigger env/DB validation
vi.mock("@/lib/auth", () => ({
    authOptions: {},
    SESSION_MAX_AGE_SECONDS: 604800,
}));

vi.mock("@/lib/db", () => ({ db: {} }));

vi.mock("drizzle-orm", () => ({
    eq: vi.fn(), and: vi.fn(), desc: vi.fn(),
    like: vi.fn(), or: vi.fn(), sql: vi.fn(),
    gte: vi.fn(), lte: vi.fn(),
}));

import { getServerSession } from "next-auth";
import { handleApiAuthError, requireApiUserId } from "@/lib/api-auth";
import { AuthError } from "@/lib/auth-error";

// ─── handleApiAuthError ───────────────────────────────────────────────────────

describe("handleApiAuthError", () => {
    it("returns 401 JSON {error:unauthenticated} for AuthError", () => {
        const err = new AuthError("unauthenticated");
        const res = handleApiAuthError(err) as { _body: unknown; _status: number } | null;
        expect(res).not.toBeNull();
        expect(res!._status).toBe(401);
        expect(res!._body).toEqual({ error: "unauthenticated" });
    });

    it("returns null for a generic Error (not AuthError)", () => {
        expect(handleApiAuthError(new Error("boom"))).toBeNull();
    });

    it("returns null for non-Error values", () => {
        expect(handleApiAuthError("string")).toBeNull();
        expect(handleApiAuthError(null)).toBeNull();
        expect(handleApiAuthError(42)).toBeNull();
    });
});

// ─── requireApiUserId ─────────────────────────────────────────────────────────

describe("requireApiUserId", () => {
    beforeEach(() => { vi.resetAllMocks(); });

    it("throws AuthError (status 401) when session is null", async () => {
        (getServerSession as ReturnType<typeof vi.fn>).mockResolvedValue(null);
        await expect(requireApiUserId()).rejects.toThrow(AuthError);
        await expect(requireApiUserId()).rejects.toMatchObject({ status: 401 });
    });

    it("returns user.id when session is valid", async () => {
        (getServerSession as ReturnType<typeof vi.fn>).mockResolvedValue({
            user: { id: "real-uuid-1234" },
        });
        expect(await requireApiUserId()).toBe("real-uuid-1234");
    });

    it("throws AuthError when session exists but user.id is missing", async () => {
        (getServerSession as ReturnType<typeof vi.fn>).mockResolvedValue({
            user: { email: "no-id@example.com" },
        });
        await expect(requireApiUserId()).rejects.toThrow(AuthError);
    });
});

// ─── Guest UUID elimination ───────────────────────────────────────────────────

import fs from "fs";
import path from "path";

const GUEST_UUID = "00000000-0000-0000-0000-000000000001";
// __dirname = frontend/src/__tests__  → up 3 = repo root
const REPO_ROOT = path.resolve(__dirname, "../../../");

function readFile(relPath: string): string {
    try { return fs.readFileSync(path.join(REPO_ROOT, relPath), "utf8"); } catch { return ""; }
}

describe("Guest UUID elimination", () => {
    it("actions.ts exists and does not contain the guest UUID", () => {
        const content = readFile("frontend/src/lib/actions.ts");
        expect(content.length).toBeGreaterThan(0);
        expect(content).not.toContain(GUEST_UUID);
    });

    it("actions/feedback.ts exists and does not contain the guest UUID", () => {
        const content = readFile("frontend/src/lib/actions/feedback.ts");
        expect(content.length).toBeGreaterThan(0);
        expect(content).not.toContain(GUEST_UUID);
    });

    it("api-auth.ts exists and does not contain the guest UUID", () => {
        const content = readFile("frontend/src/lib/api-auth.ts");
        expect(content.length).toBeGreaterThan(0);
        expect(content).not.toContain(GUEST_UUID);
    });
});

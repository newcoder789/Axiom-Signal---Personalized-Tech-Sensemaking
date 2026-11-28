/**
 * Day 3B Part 0e: Vitest coverage for:
 *   (i)   Every protected API route returns 401 without a session (parametrized over route files)
 *   (ii)  First sign-in with a new GitHub account id creates 1 user + 1 account row;
 *         second sign-in returns the same UUID with no duplicates
 *   (iii) Second GitHub account id with the SAME email gets a DIFFERENT user UUID (no email auto-link)
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { NextRequest } from "next/server";

// ─── Hoisted mocks ───────────────────────────────────────────────────────────

const {
    mockGetServerSession,
    mockSchema,
    mockTx,
    memUsers,
    memAccounts,
    resetMemDb,
} = vi.hoisted(() => {
    type UserRow = { id: string; email: string | null; name: string | null; image: string | null; emailVerified: Date | null };
    type AccountRow = { userId: string; provider: string; providerAccountId: string; type: string };

    const usersList: UserRow[] = [];
    const accountsList: AccountRow[] = [];
    let uuidCounter = 0;

    const schema = {
        users: { __table: "users", email: "users.email", id: "users.id" },
        accounts: { __table: "accounts", provider: "accounts.provider", providerAccountId: "accounts.providerAccountId" },
        journals: { __table: "journals" },
        thoughts: { __table: "thoughts" },
        beliefs: { __table: "beliefs" },
        tags: { __table: "tags" },
        thoughtTags: { __table: "thoughtTags" },
        focusSessions: { __table: "focusSessions" },
    };

    const tx = {
        select: vi.fn(() => ({
            from: vi.fn(() => ({
                where: vi.fn((whereClause?: { conds?: Array<{ col: unknown; val: string }> }) => ({
                    limit: vi.fn(async () => {
                        const conds = whereClause?.conds ?? [];
                        const provider = conds.find(c => c.col === schema.accounts.provider)?.val;
                        const providerAccountId = conds.find(c => c.col === schema.accounts.providerAccountId)?.val;
                        const hit = accountsList.find(a => a.provider === provider && a.providerAccountId === providerAccountId);
                        return hit ? [{ userId: hit.userId }] : [];
                    }),
                })),
            })),
        })),
        insert: vi.fn((table: unknown) => ({
            values: vi.fn((vals: Record<string, unknown>) => {
                if (table === schema.users) {
                    const id = `00000000-0000-4000-8000-${String(++uuidCounter).padStart(12, "0")}`;
                    usersList.push({
                        id,
                        email: (vals.email as string | null) ?? null,
                        name: (vals.name as string | null) ?? null,
                        image: (vals.image as string | null) ?? null,
                        emailVerified: (vals.emailVerified as Date | null) ?? null,
                    });
                    return { returning: vi.fn(async () => [{ id }]) };
                }
                if (table === schema.accounts) {
                    accountsList.push({
                        userId: vals.userId as string,
                        provider: vals.provider as string,
                        providerAccountId: vals.providerAccountId as string,
                        type: vals.type as string,
                    });
                    return Promise.resolve([]);
                }
                return { returning: vi.fn(async () => []) };
            }),
        })),
    };

    return {
        mockGetServerSession: vi.fn(),
        mockSchema: schema,
        mockTx: tx,
        memUsers: usersList,
        memAccounts: accountsList,
        resetMemDb: () => {
            usersList.length = 0;
            accountsList.length = 0;
            uuidCounter = 0;
        },
    };
});

vi.mock("next-auth", () => ({
    default: vi.fn(),
    getServerSession: (...args: unknown[]) => mockGetServerSession(...args),
}));

vi.mock("@/lib/schema", () => mockSchema);

vi.mock("drizzle-orm", () => ({
    eq: vi.fn((col: unknown, val: unknown) => ({ col, val })),
    and: vi.fn((...conds: unknown[]) => ({ conds })),
    desc: vi.fn(),
    like: vi.fn(),
    or: vi.fn(),
    sql: vi.fn(),
    gte: vi.fn(),
    lte: vi.fn(),
}));

vi.mock("@/lib/db", () => ({
    db: {
        transaction: vi.fn(async (fn: (tx: typeof mockTx) => Promise<unknown>) => fn(mockTx)),
        query: {
            users: { findFirst: vi.fn() },
            accounts: { findFirst: vi.fn() },
            journals: { findFirst: vi.fn(), findMany: vi.fn() },
            thoughts: { findFirst: vi.fn(), findMany: vi.fn() },
        },
        select: vi.fn(),
        insert: vi.fn(),
        update: vi.fn(),
        delete: vi.fn(),
    },
}));

vi.mock("next/cache", () => ({
    revalidatePath: vi.fn(),
}));

// ─── (i) Parametrized 401 test over protected API route handlers ─────────────

const protectedRouteCases: Array<{
    name: string;
    load: () => Promise<unknown>;
    method: "GET" | "POST" | "PATCH";
    url: string;
    body?: Record<string, unknown>;
    ctx?: unknown;
}> = [
    {
        name: "GET /api/journals",
        load: () => import("@/app/api/journals/route"),
        method: "GET",
        url: "http://localhost:3000/api/journals",
    },
    {
        name: "POST /api/journals",
        load: () => import("@/app/api/journals/route"),
        method: "POST",
        url: "http://localhost:3000/api/journals",
        body: { title: "Test" },
    },
    {
        name: "GET /api/journal",
        load: () => import("@/app/api/journal/route"),
        method: "GET",
        url: "http://localhost:3000/api/journal?id=00000000-0000-0000-0000-000000000099",
    },
    {
        name: "POST /api/thoughts",
        load: () => import("@/app/api/thoughts/route"),
        method: "POST",
        url: "http://localhost:3000/api/thoughts",
        body: { title: "T", content: "C" },
    },
    {
        name: "GET /api/thoughts/recent",
        load: () => import("@/app/api/thoughts/recent/route"),
        method: "GET",
        url: "http://localhost:3000/api/thoughts/recent",
    },
    {
        name: "PATCH /api/thoughts/[id]",
        load: () => import("@/app/api/thoughts/[id]/route"),
        method: "PATCH",
        url: "http://localhost:3000/api/thoughts/00000000-0000-0000-0000-000000000099",
        body: { title: "Updated" },
        ctx: { params: Promise.resolve({ id: "00000000-0000-0000-0000-000000000099" }) },
    },
    {
        name: "POST /api/thoughts/[id]/feedback",
        load: () => import("@/app/api/thoughts/[id]/feedback/route"),
        method: "POST",
        url: "http://localhost:3000/api/thoughts/[id]/feedback",
        body: { feedbackType: "agree" },
        ctx: { params: Promise.resolve({ id: "00000000-0000-0000-0000-000000000099" }) },
    },
    {
        name: "POST /api/thoughts/analyze",
        load: () => import("@/app/api/thoughts/analyze/route"),
        method: "POST",
        url: "http://localhost:3000/api/thoughts/analyze",
        body: { content: "hello" },
    },
    {
        name: "POST /api/decide/analyze",
        load: () => import("@/app/api/decide/analyze/route"),
        method: "POST",
        url: "http://localhost:3000/api/decide/analyze",
        body: { topic: "DuckDB" },
    },
    {
        name: "POST /api/decide/save",
        load: () => import("@/app/api/decide/save/route"),
        method: "POST",
        url: "http://localhost:3000/api/decide/save",
        body: { journalId: "00000000-0000-0000-0000-000000000099", title: "T" },
    },
    {
        name: "GET /api/feedback",
        load: () => import("@/app/api/feedback/route"),
        method: "GET",
        url: "http://localhost:3000/api/feedback",
    },
    {
        name: "POST /api/feedback",
        load: () => import("@/app/api/feedback/route"),
        method: "POST",
        url: "http://localhost:3000/api/feedback",
        body: { type: "agree" },
    },
    {
        name: "POST /api/verdict",
        load: () => import("@/app/api/verdict/route"),
        method: "POST",
        url: "http://localhost:3000/api/verdict",
        body: { topic: "DuckDB" },
    },
];

describe("Protected API routes enforce 401 without session (parametrized)", () => {
    beforeEach(() => {
        mockGetServerSession.mockReset();
        mockGetServerSession.mockResolvedValue(null);
    });

    it.each(protectedRouteCases)("$name returns 401 {error:unauthenticated}", async (tc) => {
        const mod = (await tc.load()) as Record<string, (req: NextRequest, ctx?: unknown) => Promise<Response>>;
        const handler = mod[tc.method];
        expect(typeof handler).toBe("function");

        const req = new NextRequest(tc.url, {
            method: tc.method,
            headers: tc.body ? { "Content-Type": "application/json" } : undefined,
            body: tc.body ? JSON.stringify(tc.body) : undefined,
        });

        const res = await handler(req, tc.ctx);
        expect(res.status).toBe(401);
        const json = await res.json();
        expect(json).toEqual({ error: "unauthenticated" });
    });
});

// ─── (ii) & (iii) GitHub OAuth jwt callback identity isolation ────────────────

import { buildAuthOptions } from "@/lib/auth";

describe("GitHub OAuth jwt callback identity isolation", () => {
    beforeEach(() => {
        resetMemDb();
    });

    it("(ii) first sign-in creates 1 user + 1 account; second sign-in returns same UUID with no duplicates", async () => {
        const opts = buildAuthOptions({
            NODE_ENV: "development",
            NEXTAUTH_SECRET: "secret-at-least-32-chars-for-testing-only",
            NEXTAUTH_URL: "http://localhost:3000",
            GITHUB_ID: "gh-id",
            GITHUB_SECRET: "gh-secret",
        } as NodeJS.ProcessEnv);

        const jwtCb = opts.callbacks!.jwt!;

        const token1 = await jwtCb({
            token: {},
            user: { id: "gh-raw-100", email: "alice@example.com", name: "Alice" },
            account: { provider: "github", providerAccountId: "gh-100", type: "oauth" } as never,
            trigger: "signIn",
        });

        expect(memUsers).toHaveLength(1);
        expect(memAccounts).toHaveLength(1);
        expect(token1.sub).toBe(memUsers[0].id);

        const token2 = await jwtCb({
            token: {},
            user: { id: "gh-raw-100", email: "alice@example.com", name: "Alice" },
            account: { provider: "github", providerAccountId: "gh-100", type: "oauth" } as never,
            trigger: "signIn",
        });

        expect(memUsers).toHaveLength(1);
        expect(memAccounts).toHaveLength(1);
        expect(token2.sub).toBe(token1.sub);
    });

    it("(iii) second GitHub account id with the SAME email gets a DIFFERENT user UUID", async () => {
        const opts = buildAuthOptions({
            NODE_ENV: "development",
            NEXTAUTH_SECRET: "secret-at-least-32-chars-for-testing-only",
            NEXTAUTH_URL: "http://localhost:3000",
            GITHUB_ID: "gh-id",
            GITHUB_SECRET: "gh-secret",
        } as NodeJS.ProcessEnv);

        const jwtCb = opts.callbacks!.jwt!;

        const tokenA = await jwtCb({
            token: {},
            user: { id: "gh-raw-100", email: "shared@example.com", name: "User A" },
            account: { provider: "github", providerAccountId: "gh-100", type: "oauth" } as never,
            trigger: "signIn",
        });

        const tokenB = await jwtCb({
            token: {},
            user: { id: "gh-raw-200", email: "shared@example.com", name: "User B" },
            account: { provider: "github", providerAccountId: "gh-200", type: "oauth" } as never,
            trigger: "signIn",
        });

        expect(memUsers).toHaveLength(2);
        expect(memAccounts).toHaveLength(2);
        expect(tokenA.sub).not.toBe(tokenB.sub);
    });
});

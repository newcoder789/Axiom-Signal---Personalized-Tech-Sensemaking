/**
 * Day 3B Task 4: Frontend Vitest coverage for:
 *   1. /api/verdict attaches Authorization: Bearer <minted HS256 JWT> and never forwards client user_id/userId
 *   2. IDOR: User A cannot read, update, submit feedback on, or save into User B's journal/thought by ID (404 / null)
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { NextRequest } from "next/server";
import { jwtVerify } from "jose";

const {
    mockGetServerSession,
    mockFetch,
    mockJournals,
    mockThoughts,
    resetDb,
} = vi.hoisted(() => {
    const journalsList: Array<{ id: string; userId: string }> = [];
    const thoughtsList: Array<{ id: string; journalId: string; title: string; content: string; isCurrent: boolean }> = [];
    return {
        mockGetServerSession: vi.fn(),
        mockFetch: vi.fn(),
        mockJournals: journalsList,
        mockThoughts: thoughtsList,
        resetDb: () => {
            journalsList.length = 0;
            thoughtsList.length = 0;
        },
    };
});

vi.mock("next-auth", () => ({
    default: vi.fn(),
    getServerSession: (...args: unknown[]) => mockGetServerSession(...args),
}));

vi.mock("@/lib/auth", () => ({
    authOptions: {},
}));

vi.mock("next/cache", () => ({
    revalidatePath: vi.fn(),
}));

vi.mock("@/lib/quota", () => ({
    VERDICT_DAILY_LIMIT: 10,
    GLOBAL_DAILY_VERDICT_CAP: 40,
    reserveQuota: vi.fn().mockResolvedValue({ ok: true, count: 1 }),
    releaseQuota: vi.fn().mockResolvedValue(undefined),
}));

const { mockSchema } = vi.hoisted(() => ({
    mockSchema: {
        users: { __t: "users", id: "users.id" },
        accounts: { __t: "accounts" },
        journals: { __t: "journals", id: "journals.id", userId: "journals.userId" },
        thoughts: { __t: "thoughts", id: "thoughts.id", journalId: "thoughts.journalId", isCurrent: "thoughts.isCurrent" },
        beliefs: { __t: "beliefs" },
        tags: { __t: "tags" },
        thoughtTags: { __t: "thoughtTags" },
        focusSessions: { __t: "focusSessions" },
        feedback: { __t: "feedback" },
        feedbackAdjustments: { __t: "feedbackAdjustments" },
    },
}));

vi.mock("@/lib/schema", () => mockSchema);

vi.mock("drizzle-orm", () => ({
    eq: vi.fn((col: unknown, val: unknown) => ({ op: "eq", col, val })),
    and: vi.fn((...conds: unknown[]) => ({ op: "and", conds })),
    desc: vi.fn(),
    like: vi.fn(),
    or: vi.fn(),
    sql: vi.fn(),
    gte: vi.fn(),
    lte: vi.fn(),
    inArray: vi.fn(),
}));

// Simple Drizzle select mock supporting from(journals) and from(thoughts).innerJoin(journals, ...)
function evalConditions(whereClause: { op?: string; col?: unknown; val?: unknown; conds?: unknown[] } | undefined): Array<{ col: unknown; val: unknown }> {
    if (!whereClause) return [];
    if (whereClause.op === "eq") return [{ col: whereClause.col, val: whereClause.val }];
    if (whereClause.op === "and" && Array.isArray(whereClause.conds)) {
        return whereClause.conds.flatMap(c => evalConditions(c as never));
    }
    return [];
}

function makeSelectChain() {
    let baseTable: unknown = null;
    let joined = false;
    let pairs: Array<{ col: unknown; val: unknown }> = [];

    const exec = () => {
        if (baseTable === mockSchema.journals && !joined) {
            const jId = pairs.find(p => p.col === mockSchema.journals.id)?.val;
            const uId = pairs.find(p => p.col === mockSchema.journals.userId)?.val;
            return mockJournals.filter(j => (!jId || j.id === jId) && (!uId || j.userId === uId));
        }
        if (baseTable === mockSchema.thoughts && joined) {
            const tId = pairs.find(p => p.col === mockSchema.thoughts.id)?.val;
            const uId = pairs.find(p => p.col === mockSchema.journals.userId)?.val;
            return mockThoughts
                .filter(t => (!tId || t.id === tId))
                .map(t => ({ t, j: mockJournals.find(j => j.id === t.journalId) }))
                .filter(r => r.j && (!uId || r.j.userId === uId))
                .map(r => ({ thoughts: r.t, id: r.t.id }));
        }
        return [];
    };

    const chain = {
        from: vi.fn((tbl: unknown) => {
            baseTable = tbl;
            return chain;
        }),
        innerJoin: vi.fn(() => {
            joined = true;
            return chain;
        }),
        where: vi.fn((w: unknown) => {
            pairs = evalConditions(w as never);
            return chain;
        }),
        limit: vi.fn(async () => exec()),
    };
    return chain;
}

vi.mock("@/lib/db", () => ({
    db: {
        select: vi.fn(() => makeSelectChain()),
        transaction: vi.fn(async (fn: (tx: unknown) => Promise<unknown>) =>
            fn({
                select: vi.fn(() => makeSelectChain()),
                insert: vi.fn(() => ({ values: vi.fn(() => ({ returning: vi.fn(async () => [{ id: "fb-1" }]) })) })),
                update: vi.fn(() => ({ set: vi.fn(() => ({ where: vi.fn(async () => []) })) })),
            })
        ),
        update: vi.fn(() => ({ set: vi.fn(() => ({ where: vi.fn(() => ({ returning: vi.fn(async () => []) })) })) })),
        insert: vi.fn(() => ({ values: vi.fn(() => ({ returning: vi.fn(async () => []) })) })),
    },
}));

const USER_A = "11111111-1111-4111-8111-111111111111";
const USER_B = "22222222-2222-4222-8222-222222222222";
const JOURNAL_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const THOUGHT_B = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";

describe("BFF /api/verdict bearer token", () => {
    beforeEach(() => {
        mockGetServerSession.mockReset();
        mockFetch.mockReset();
        vi.stubGlobal("fetch", mockFetch);
        process.env.BACKEND_JWT_SECRET = "test-backend-jwt-secret-minimum-32-chars-long";
        process.env.LOCAL_BACKEND_URL = "http://localhost:8000";
    });

    it("attaches valid HS256 bearer token for session user and strips client user_id", async () => {
        mockGetServerSession.mockResolvedValue({ user: { id: USER_A } });
        mockFetch.mockResolvedValue(
            new Response(JSON.stringify({ verdict: "explore", confidence: 0.7, reasoning: "ok" }), {
                status: 200,
                headers: { "Content-Type": "application/json" },
            })
        );

        const { POST } = await import("@/app/api/verdict/route");
        const req = new NextRequest("http://localhost:3000/api/verdict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                topic: "DuckDB",
                user_id: USER_B,
                userId: USER_B,
            }),
        });

        const res = await POST(req);
        expect(res.status).toBe(200);
        expect(mockFetch).toHaveBeenCalledTimes(1);

        const [, fetchInit] = mockFetch.mock.calls[0];
        const authHeader = (fetchInit.headers as Record<string, string>).Authorization;
        expect(authHeader).toMatch(/^Bearer /);

        const token = authHeader.slice("Bearer ".length);
        const secret = new TextEncoder().encode(process.env.BACKEND_JWT_SECRET);
        const { payload } = await jwtVerify(token, secret, {
            issuer: "axiom-web",
            audience: "axiom-api",
        });
        expect(payload.sub).toBe(USER_A);

        const forwardedBody = JSON.parse(fetchInit.body as string);
        expect(forwardedBody.user_id).toBeUndefined();
        expect(forwardedBody.userId).toBeUndefined();
    });
});

describe("IDOR ownership enforcement (User A cannot access User B resources)", () => {
    beforeEach(() => {
        resetDb();
        mockJournals.push({ id: JOURNAL_B, userId: USER_B });
        mockThoughts.push({
            id: THOUGHT_B,
            journalId: JOURNAL_B,
            title: "User B secret",
            content: "Secret content",
            isCurrent: true,
        });
        mockGetServerSession.mockReset();
        mockGetServerSession.mockResolvedValue({ user: { id: USER_A } });
    });

    it("User A cannot read User B's thought via getThoughtById (returns null)", async () => {
        const { getThoughtById } = await import("@/lib/actions");
        const result = await getThoughtById(THOUGHT_B);
        expect(result).toBeNull();
    });

    it("User A cannot update User B's thought via PATCH /api/thoughts/[id] (returns 404)", async () => {
        const { PATCH } = await import("@/app/api/thoughts/[id]/route");
        const req = new NextRequest(`http://localhost:3000/api/thoughts/${THOUGHT_B}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ title: "Hijacked" }),
        });
        const res = await PATCH(req, { params: Promise.resolve({ id: THOUGHT_B }) });
        expect(res.status).toBe(404);
    });

    it("User A cannot submit feedback on User B's thought via POST /api/thoughts/[id]/feedback (returns 404)", async () => {
        const { POST } = await import("@/app/api/thoughts/[id]/feedback/route");
        const req = new NextRequest(`http://localhost:3000/api/thoughts/${THOUGHT_B}/feedback`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ type: "agree", note: "hijack" }),
        });
        const res = await POST(req, { params: Promise.resolve({ id: THOUGHT_B }) });
        expect(res.status).toBe(404);
    });

    it("User A cannot save a decision into User B's journal via POST /api/decide/save (returns 404)", async () => {
        const { POST } = await import("@/app/api/decide/save/route");
        const req = new NextRequest("http://localhost:3000/api/decide/save", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ journalId: JOURNAL_B, title: "Hijack" }),
        });
        const res = await POST(req);
        expect(res.status).toBe(404);
    });
});

/**
 * Day 3C quota unit tests — all offline, DB layer mocked.
 * Tests:
 * (a) N+1 request returns daily_quota_exceeded
 * (b) Two users have independent counters
 * (c) releaseQuota decrements both user and global counters
 * (d) Global cap returns service_budget_exhausted
 * (e) Concurrent requests (Promise.all): UNMEASURED — requires real Postgres.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('@/lib/db', () => ({
    db: {
        execute: vi.fn(),
    },
}));

import { db } from '@/lib/db';
import { reserveQuota, releaseQuota, VERDICT_DAILY_LIMIT } from '@/lib/quota';

const USER_A = '11111111-1111-4111-8111-111111111111';
const USER_B = '22222222-2222-4222-8222-222222222222';

function makeGlobalOk(count: number) {
    return { rows: [{ verdict_count: count }], command: 'INSERT', rowCount: 1, oid: 0, fields: [] } as any;
}
function makeUserOk(count: number) {
    return { rows: [{ verdict_count: count }], command: 'INSERT', rowCount: 1, oid: 0, fields: [] } as any;
}
const globalExhausted = { rows: [], command: 'INSERT', rowCount: 0, oid: 0, fields: [] } as any;
const userExhausted = { rows: [], command: 'INSERT', rowCount: 0, oid: 0, fields: [] } as any;
const emptyUpdate = { rows: [], command: 'UPDATE', rowCount: 1, oid: 0, fields: [] } as any;

describe('reserveQuota & releaseQuota', () => {
    beforeEach(() => {
        vi.mocked(db.execute).mockReset();
    });

    it('(a) returns ok:true when both global and per-user limits not reached', async () => {
        vi.mocked(db.execute)
            .mockResolvedValueOnce(makeGlobalOk(1))
            .mockResolvedValueOnce(makeUserOk(1));
        const result = await reserveQuota(USER_A);
        expect(result.ok).toBe(true);
        if (result.ok) expect(result.count).toBe(1);
    });

    it('(a) N+1 request returns ok:false with reason daily_quota_exceeded', async () => {
        vi.mocked(db.execute)
            .mockResolvedValueOnce(makeGlobalOk(VERDICT_DAILY_LIMIT))
            .mockResolvedValueOnce(userExhausted)
            .mockResolvedValueOnce(emptyUpdate);
        const result = await reserveQuota(USER_A);
        expect(result.ok).toBe(false);
        if (!result.ok) {
            expect(result.reason).toBe('daily_quota_exceeded');
            expect((result as any).limit).toBe(VERDICT_DAILY_LIMIT);
            expect((result as any).resets_at).toMatch(/T00:00:00/);
        }
    });

    it('(d) global cap returns ok:false with reason service_budget_exhausted', async () => {
        vi.mocked(db.execute).mockResolvedValueOnce(globalExhausted);
        const result = await reserveQuota(USER_A);
        expect(result.ok).toBe(false);
        if (!result.ok) {
            expect(result.reason).toBe('service_budget_exhausted');
            expect((result as any).resets_at).toMatch(/T00:00:00/);
        }
        expect(vi.mocked(db.execute)).toHaveBeenCalledTimes(1);
    });

    it('(b) two users have independent counters — USER_A at limit does not block USER_B', async () => {
        vi.mocked(db.execute)
            .mockResolvedValueOnce(makeGlobalOk(VERDICT_DAILY_LIMIT))
            .mockResolvedValueOnce(userExhausted)
            .mockResolvedValueOnce(emptyUpdate)
            .mockResolvedValueOnce(makeGlobalOk(VERDICT_DAILY_LIMIT))
            .mockResolvedValueOnce(makeUserOk(1));

        const resultA = await reserveQuota(USER_A);
        const resultB = await reserveQuota(USER_B);
        expect(resultA.ok).toBe(false);
        expect(resultB.ok).toBe(true);
    });

    it('(c) releaseQuota decrements both counters (mocked backend 503/500 path)', async () => {
        vi.mocked(db.execute)
            .mockResolvedValueOnce(emptyUpdate)
            .mockResolvedValueOnce(emptyUpdate);
        await releaseQuota(USER_A);
        expect(vi.mocked(db.execute)).toHaveBeenCalledTimes(2);
        const calls = vi.mocked(db.execute).mock.calls;
        expect(JSON.stringify(calls[0])).toContain('usage_quota');
        expect(JSON.stringify(calls[1])).toContain('usage_quota_global');
    });
});

/*
 * (e) UNMEASURED: Concurrent Promise.all(15 requests, limit=10) yielding exactly 10 successes.
 *     Reason: The atomic guarantee (INSERT ... ON CONFLICT DO UPDATE ... WHERE count < limit)
 *     is a Postgres server-side operation. In vitest with a mocked db.execute, concurrent
 *     JS promises share the same call counter without Postgres row-level locking.
 *     Requires a real Postgres test DB to measure.
 *     Status: UNMEASURED — deferred to Day 7 integration test suite.
 */

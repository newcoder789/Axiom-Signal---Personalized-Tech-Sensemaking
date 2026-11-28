/**
 * Per-user and global daily verdict quota enforcement.
 *
 * Uses atomic Postgres upsert (INSERT ... ON CONFLICT DO UPDATE ... WHERE count < limit RETURNING)
 * so concurrent requests are safe without application-level locks.
 *
 * VERDICT_DAILY_LIMIT (default 10) and GLOBAL_DAILY_VERDICT_CAP (default 40) are
 * TARGET assumptions, not empirically measured values. They guard the shared Groq
 * free-tier budget on a best-effort basis. A proper token-ledger is deferred to Day 7.
 */
import { db } from './db';
import { usageQuota, usageQuotaGlobal } from './schema';
import { sql } from 'drizzle-orm';

export const VERDICT_DAILY_LIMIT = parseInt(process.env.VERDICT_DAILY_LIMIT ?? '10', 10);
export const GLOBAL_DAILY_VERDICT_CAP = parseInt(process.env.GLOBAL_DAILY_VERDICT_CAP ?? '40', 10);

/** Returns current UTC date as YYYY-MM-DD string */
function utcToday(): string {
    return new Date().toISOString().slice(0, 10);
}

/** Returns the ISO timestamp of the next UTC midnight */
function nextUtcMidnight(): string {
    const now = new Date();
    const tomorrow = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1));
    return tomorrow.toISOString();
}

export type QuotaResult =
    | { ok: true; count: number }
    | { ok: false; reason: 'daily_quota_exceeded'; limit: number; resets_at: string }
    | { ok: false; reason: 'service_budget_exhausted'; resets_at: string };

/**
 * Atomically reserve one verdict slot for the given user.
 * Returns ok:true if the reservation succeeded, or an error descriptor otherwise.
 * Call releaseQuota() if the backend subsequently returns 500/503.
 */
export async function reserveQuota(userId: string): Promise<QuotaResult> {
    const day = utcToday();
    const resets_at = nextUtcMidnight();

    // 1. Check + increment global cap atomically
    const globalRows = await db.execute(sql`
        INSERT INTO usage_quota_global (day, verdict_count)
        VALUES (${day}, 1)
        ON CONFLICT (day) DO UPDATE
            SET verdict_count = usage_quota_global.verdict_count + 1
            WHERE usage_quota_global.verdict_count < ${GLOBAL_DAILY_VERDICT_CAP}
        RETURNING verdict_count
    `);

    if (!globalRows.rows || globalRows.rows.length === 0) {
        return { ok: false, reason: 'service_budget_exhausted', resets_at };
    }

    // 2. Check + increment per-user limit atomically
    const userRows = await db.execute(sql`
        INSERT INTO usage_quota (user_id, day, verdict_count)
        VALUES (${userId}, ${day}, 1)
        ON CONFLICT (user_id, day) DO UPDATE
            SET verdict_count = usage_quota.verdict_count + 1
            WHERE usage_quota.verdict_count < ${VERDICT_DAILY_LIMIT}
        RETURNING verdict_count
    `);

    if (!userRows.rows || userRows.rows.length === 0) {
        // Per-user limit hit — undo the global increment we just did
        await db.execute(sql`
            UPDATE usage_quota_global
            SET verdict_count = GREATEST(verdict_count - 1, 0)
            WHERE day = ${day}
        `);
        return { ok: false, reason: 'daily_quota_exceeded', limit: VERDICT_DAILY_LIMIT, resets_at };
    }

    return { ok: true, count: userRows.rows[0].verdict_count as number };
}

/**
 * Release a previously reserved quota slot (called when backend returns 500 or 503).
 * Decrements both user and global counters, never below 0.
 */
export async function releaseQuota(userId: string): Promise<void> {
    const day = utcToday();
    await db.execute(sql`
        UPDATE usage_quota
        SET verdict_count = GREATEST(verdict_count - 1, 0)
        WHERE user_id = ${userId} AND day = ${day}
    `);
    await db.execute(sql`
        UPDATE usage_quota_global
        SET verdict_count = GREATEST(verdict_count - 1, 0)
        WHERE day = ${day}
    `);
}

/**
 * Day 3C HTTP quota response & release-on-backend-failure tests for POST /api/verdict.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { NextRequest } from 'next/server';

vi.hoisted(() => {
    process.env.BACKEND_URL = 'http://localhost:8000';
});

vi.mock('@/lib/quota', () => ({
    VERDICT_DAILY_LIMIT: 10,
    GLOBAL_DAILY_VERDICT_CAP: 40,
    reserveQuota: vi.fn(),
    releaseQuota: vi.fn().mockResolvedValue(undefined),
}));

vi.mock('@/lib/api-auth', () => ({
    requireApiUserId: vi.fn().mockResolvedValue('11111111-1111-4111-8111-111111111111'),
    handleApiAuthError: vi.fn().mockReturnValue(null),
}));

vi.mock('@/lib/backendToken', () => ({
    mintBackendToken: vi.fn().mockResolvedValue('dummy-token'),
}));

import { reserveQuota, releaseQuota } from '@/lib/quota';
import { POST } from '@/app/api/verdict/route';

function makeVerdictRequest(topic = 'TestTopic') {
    return new NextRequest('http://localhost/api/verdict', {
        method: 'POST',
        body: JSON.stringify({ topic }),
        headers: { 'Content-Type': 'application/json' },
    });
}

describe('POST /api/verdict quota HTTP shape & release', () => {
    beforeEach(() => {
        vi.mocked(reserveQuota).mockReset();
        vi.mocked(releaseQuota).mockReset();
        vi.mocked(releaseQuota).mockResolvedValue(undefined);
    });

    it('returns 429 with daily_quota_exceeded body and Retry-After when user limit hit', async () => {
        const resets = new Date(Date.UTC(2099, 0, 2)).toISOString();
        vi.mocked(reserveQuota).mockResolvedValue({
            ok: false,
            reason: 'daily_quota_exceeded',
            limit: 10,
            resets_at: resets,
        });
        const res = await POST(makeVerdictRequest());
        expect(res.status).toBe(429);
        const body = await res.json();
        expect(body.error).toBe('daily_quota_exceeded');
        expect(body.limit).toBe(10);
        expect(body.resets_at).toBe(resets);
        expect(res.headers.get('Retry-After')).toBeTruthy();
    });

    it('returns 503 with service_budget_exhausted body when global cap hit', async () => {
        const resets = new Date(Date.UTC(2099, 0, 2)).toISOString();
        vi.mocked(reserveQuota).mockResolvedValue({
            ok: false,
            reason: 'service_budget_exhausted',
            resets_at: resets,
        });
        const res = await POST(makeVerdictRequest());
        expect(res.status).toBe(503);
        const body = await res.json();
        expect(body.error).toBe('service_budget_exhausted');
        expect(body.resets_at).toBe(resets);
    });

    it('calls releaseQuota when backend returns 503 or 500', async () => {
        vi.mocked(reserveQuota).mockResolvedValue({ ok: true, count: 1 });
        const fetchSpy = vi
            .spyOn(globalThis, 'fetch')
            .mockResolvedValueOnce(
                new Response(JSON.stringify({ error: 'llm_rate_limited' }), { status: 503 })
            )
            .mockResolvedValueOnce(
                new Response(JSON.stringify({ detail: 'internal error' }), { status: 500 })
            );

        const res503 = await POST(makeVerdictRequest());
        expect(res503.status).toBe(503);
        expect(vi.mocked(releaseQuota)).toHaveBeenCalledTimes(1);

        vi.mocked(reserveQuota).mockResolvedValue({ ok: true, count: 1 });
        const res500 = await POST(makeVerdictRequest());
        expect(res500.status).toBe(500);
        expect(vi.mocked(releaseQuota)).toHaveBeenCalledTimes(2);

        fetchSpy.mockRestore();
    });
});

import { NextResponse } from 'next/server';
import { db } from '@/lib/db';
import { thoughts, journals } from '@/lib/schema';
import { and, eq } from 'drizzle-orm';
import { requireApiUserId, handleApiAuthError } from '@/lib/api-auth';

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export async function PATCH(
    request: Request,
    { params }: { params: Promise<{ id: string }> }
) {
    try {
        const userId = await requireApiUserId();
        const { id } = await params;

        if (!UUID_RE.test(id)) {
            return NextResponse.json({ error: 'Thought not found' }, { status: 404 });
        }

        let body: Record<string, unknown>;
        try {
            body = await request.json();
        } catch {
            return NextResponse.json({ error: 'Invalid JSON body' }, { status: 400 });
        }

        if (!body || typeof body !== 'object' || Array.isArray(body)) {
            return NextResponse.json({ error: 'Invalid JSON body' }, { status: 400 });
        }

        const { title, content, verdict, confidence, reasoning, actionItems, reasonCodes } = body as Record<string, any>;

        // Verify ownership through the parent journal; return 404 if not owned or missing.
        const owned = await db
            .select({ id: thoughts.id })
            .from(thoughts)
            .innerJoin(journals, eq(thoughts.journalId, journals.id))
            .where(and(eq(thoughts.id, id), eq(journals.userId, userId)))
            .limit(1);

        if (owned.length === 0) {
            return NextResponse.json({ error: 'Thought not found' }, { status: 404 });
        }

        const [updatedThought] = await db.update(thoughts)
            .set({
                title,
                content,
                verdict,
                confidence: confidence?.toString(),
                reasoning,
                actionItems,
                reasonCodes,
                updatedAt: new Date(),
            })
            .where(eq(thoughts.id, id))
            .returning();

        if (!updatedThought) {
            return NextResponse.json({ error: 'Thought not found' }, { status: 404 });
        }

        return NextResponse.json(updatedThought);
    } catch (error) {
        const authRes = handleApiAuthError(error);
        if (authRes) return authRes;
        console.error('Failed to update thought:', error);
        return NextResponse.json(
            { error: 'Failed to update thought' },
            { status: 500 }
        );
    }
}

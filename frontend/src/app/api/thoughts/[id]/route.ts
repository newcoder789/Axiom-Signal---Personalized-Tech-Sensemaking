import { NextResponse } from 'next/server';
import { db } from '@/lib/db';
import { thoughts, journals } from '@/lib/schema';
import { and, eq } from 'drizzle-orm';
import { requireApiUserId, handleApiAuthError } from '@/lib/api-auth';

export async function PATCH(
    request: Request,
    { params }: { params: Promise<{ id: string }> }
) {
    try {
        const userId = await requireApiUserId();
        const { id } = await params;
        const body = await request.json();
        const { title, content, verdict, confidence, reasoning, actionItems, reasonCodes } = body;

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

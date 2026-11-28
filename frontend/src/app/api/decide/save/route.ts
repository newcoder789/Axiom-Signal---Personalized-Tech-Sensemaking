import { NextRequest, NextResponse } from 'next/server';
import { createThought } from '@/lib/actions';
import { handleApiAuthError, requireApiUserId } from '@/lib/api-auth';

export async function POST(request: NextRequest) {
    try {
        await requireApiUserId();
        const body = await request.json();
        const {
            journalId,
            title,
            content,
            verdict,
            confidence,
            reasoning,
            actionItems,
            reasonCodes,
            toolEvidence,
            sources
        } = body;

        if (!journalId || !title) {
            return NextResponse.json(
                { error: 'journalId and title are required' },
                { status: 400 }
            );
        }

        // Create thought with verdict data
        const thought = await createThought({
            journalId,
            title,
            content: content || '',
            verdict: verdict || undefined,
            confidence: confidence || undefined,
            reasoning,
            actionItems,
            reasonCodes,
            toolEvidence,
            sources,
            context: {
                savedAt: new Date().toISOString()
            }
        });

        return NextResponse.json({
            success: true,
            thought
        });
    } catch (error) {
        const authRes = handleApiAuthError(error);
        if (authRes) return authRes;
        if (error instanceof Error && error.message === 'Journal not found') {
            return NextResponse.json({ error: 'Journal not found' }, { status: 404 });
        }
        console.error('Failed to save decision:', error);
        return NextResponse.json(
            { error: 'Failed to save decision' },
            { status: 500 }
        );
    }
}

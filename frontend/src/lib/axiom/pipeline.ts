/**
 * Axiom Pipeline Adapter
 * Connects frontend to backend Axiom with Power system
 */

const BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_BACKEND_URL;

export interface AxiomQuery {
    topic: string;
    userProfile?: string;
    experienceLevel?: string;
    riskTolerance?: 'low' | 'medium' | 'high';
    currentStatus?: string;
    additionalNotes?: string;
}

export interface AxiomVerdict {
    verdict: 'pursue' | 'explore' | 'watchlist' | 'ignore';
    confidence: number;
    timeline: string;
    reasoning: string;
    actionItems: Array<string | { text: string; completed: boolean }>;
    reasonCodes: string[];
    ruleTriggered?: string;
    toolEvidence?: {
        freshness?: any;
        market?: any;
        friction?: any;
    };
    memoryContext?: any;
    isDemo?: boolean;
}

export interface AxiomResponse {
    success: boolean;
    verdict?: AxiomVerdict;
    error?: string;
    isDemo: boolean;
}

/**
 * Run Axiom query against backend
 * Falls back to demo mode if backend unavailable
 */
export async function runAxiomQuery(query: AxiomQuery): Promise<AxiomResponse> {
    try {
        const response = await fetch('/api/verdict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                topic: query.topic,
                user_profile: query.userProfile || 'Developer',
                experience_level: query.experienceLevel || '2 years',
                risk_tolerance: query.riskTolerance || 'medium',
                current_status: query.currentStatus || '',
                additional_notes: query.additionalNotes || ''
            })
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        const data = await response.json();

        return {
            success: true,
            verdict: data,
            isDemo: data.isDemo || false
        };
    } catch (error) {
        console.error('Axiom query failed:', error);
        return {
            success: false,
            error: error instanceof Error ? error.message : 'Unknown error',
            isDemo: true
        };
    }
}

/**
 * Check if Axiom backend is available
 */
export async function checkAxiomHealth(): Promise<boolean> {
    if (!BACKEND_URL || BACKEND_URL === 'demo') {
        return false;
    }

    try {
        const response = await fetch(`${BACKEND_URL}/health`, {
            method: 'GET',
            signal: AbortSignal.timeout(5000)
        });
        return response.ok;
    } catch {
        return false;
    }
}

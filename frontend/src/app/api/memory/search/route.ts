import { NextRequest, NextResponse } from "next/server";
import { requireApiUserId, handleApiAuthError } from "@/lib/api-auth";
import { mintBackendToken } from "@/lib/backendToken";

export async function POST(request: NextRequest) {
    try {
        const userId = await requireApiUserId();
        const body = await request.json();
        const backendUrl =
            process.env.LOCAL_BACKEND_URL ||
            process.env.BACKEND_URL ||
            "http://localhost:8000";

        const token = await mintBackendToken(userId);
        const response = await fetch(`${backendUrl}/api/memory/search`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify({
                query: body.query ?? "",
                user_profile: body.user_profile ?? "Developer",
            }),
        });

        const data = await response.json().catch(() => ({ matches: [] }));
        return NextResponse.json(data, { status: response.status });
    } catch (error) {
        const authRes = handleApiAuthError(error);
        if (authRes) return authRes;
        console.error("POST /api/memory/search error:", error);
        return NextResponse.json({ matches: [], error: "Memory search failed" }, { status: 500 });
    }
}

import { NextResponse } from "next/server";
import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { AuthError } from "@/lib/auth-error";

export async function requireApiUserId(): Promise<string> {
    const session = await getServerSession(authOptions);
    if (!session?.user?.id) {
        throw new AuthError("unauthenticated");
    }
    return session.user.id;
}

export function handleApiAuthError(error: unknown): NextResponse | null {
    if (error instanceof AuthError) {
        return NextResponse.json({ error: "unauthenticated" }, { status: 401 });
    }
    return null;
}

import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { getToken } from "next-auth/jwt";

export async function middleware(req: NextRequest) {
    const token = await getToken({ req, secret: process.env.NEXTAUTH_SECRET });
    if (!token) {
        const signInUrl = new URL("/api/auth/signin", req.url);
        signInUrl.searchParams.set("callbackUrl", req.url);
        return NextResponse.redirect(signInUrl, { status: 307 });
    }
    return NextResponse.next();
}

// Protect all authenticated app pages; keep / and /api/auth/* public.
// API routes handle their own 401 JSON response via requireApiUserId().
export const config = {
    matcher: [
        "/decide/:path*",
        "/explore/:path*",
        "/focus/:path*",
        "/history/:path*",
        "/journal/:path*",
        "/journal-new/:path*",
        "/settings/:path*",
    ],
};

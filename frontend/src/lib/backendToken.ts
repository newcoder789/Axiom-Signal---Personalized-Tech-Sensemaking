import { SignJWT } from "jose";

const MIN_SECRET_LENGTH = 32;

/**
 * Mint a short-lived (60s) HS256 JWT for Next.js BFF -> FastAPI server-to-server calls.
 * Never logs the token or secret.
 */
export async function mintBackendToken(userId: string): Promise<string> {
    if (!userId || typeof userId !== "string") {
        throw new Error("mintBackendToken requires a valid userId");
    }

    const secretRaw = process.env.BACKEND_JWT_SECRET ?? "";
    if (secretRaw.length < MIN_SECRET_LENGTH) {
        throw new Error(
            "BACKEND_JWT_SECRET must be configured and at least 32 characters"
        );
    }

    const secret = new TextEncoder().encode(secretRaw);
    const nowSec = Math.floor(Date.now() / 1000);

    return new SignJWT({})
        .setProtectedHeader({ alg: "HS256" })
        .setSubject(userId)
        .setIssuer("axiom-web")
        .setAudience("axiom-api")
        .setIssuedAt(nowSec)
        .setExpirationTime(nowSec + 60)
        .setJti(crypto.randomUUID())
        .sign(secret);
}

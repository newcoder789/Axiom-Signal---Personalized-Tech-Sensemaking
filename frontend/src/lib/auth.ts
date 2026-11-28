import { NextAuthOptions } from "next-auth";
import GitHubProvider from "next-auth/providers/github";
import CredentialsProvider from "next-auth/providers/credentials";
import type { AdapterAccount } from "@auth/core/adapters";
import { db } from "@/lib/db";
import { accounts, users } from "@/lib/schema";
import { and, eq } from "drizzle-orm";

// 7-day JWT session lifetime (in seconds)
export const SESSION_MAX_AGE_SECONDS = 7 * 24 * 60 * 60;

export function validateAuthEnv(env: NodeJS.ProcessEnv = process.env): void {
    if (env.NODE_ENV === "production") {
        const missing: string[] = [];
        if (!env.NEXTAUTH_SECRET) missing.push("NEXTAUTH_SECRET");
        if (!env.NEXTAUTH_URL) missing.push("NEXTAUTH_URL");
        if (missing.length > 0) {
            throw new Error(
                `FATAL: Missing required production auth environment variable(s): ${missing.join(", ")}`
            );
        }
    }
}

export function buildAuthOptions(env: NodeJS.ProcessEnv = process.env): NextAuthOptions {
    validateAuthEnv(env);

    const providers: NextAuthOptions["providers"] = [
        GitHubProvider({
            clientId: env.GITHUB_ID ?? "",
            clientSecret: env.GITHUB_SECRET ?? "",
        }),
    ];

    // Dev-only demo login: NEVER registered in production
    if (env.DEMO_LOGIN_ENABLED === "true" && env.NODE_ENV !== "production") {
        providers.push(
            CredentialsProvider({
                id: "credentials",
                name: "Demo Login (dev-only)",
                credentials: {
                    email: { label: "Email (dev-only)", type: "email", placeholder: "demo@axiom.com" },
                    password: { label: "Password (dev-only, ignored)", type: "password" },
                },
                async authorize(credentials) {
                    if (!credentials?.email) return null;

                    const existingUser = await db.query.users.findFirst({
                        where: eq(users.email, credentials.email),
                    });

                    if (existingUser) {
                        return {
                            id: existingUser.id,
                            email: existingUser.email,
                            name: existingUser.name,
                            image: existingUser.image,
                        };
                    }

                    const [newUser] = await db
                        .insert(users)
                        .values({
                            email: credentials.email,
                            name: "Demo User (dev-only)",
                            image: `https://api.dicebear.com/7.x/avataaars/svg?seed=${credentials.email}`,
                            emailVerified: new Date(),
                        })
                        .returning();

                    return {
                        id: newUser.id,
                        email: newUser.email,
                        name: newUser.name,
                        image: newUser.image,
                    };
                },
            })
        );
    }

    return {
        // Session maxAge is 7 days (SESSION_MAX_AGE_SECONDS = 604800)
        session: {
            strategy: "jwt",
            maxAge: SESSION_MAX_AGE_SECONDS,
        },
        providers,
        callbacks: {
            async jwt({ token, user, account }) {
                if (account && account.provider !== "credentials") {
                    const provider = account.provider;
                    const providerAccountId = account.providerAccountId;

                    const dbUserId = await db.transaction(async (tx) => {
                        const existing = await tx
                            .select({ userId: accounts.userId })
                            .from(accounts)
                            .where(
                                and(
                                    eq(accounts.provider, provider),
                                    eq(accounts.providerAccountId, providerAccountId)
                                )
                            )
                            .limit(1);

                        if (existing.length > 0) {
                            return existing[0].userId;
                        }

                        // Identity is strictly (provider, providerAccountId); never match/auto-link by email.
                        const emailValue =
                            typeof user?.email === "string" && user.email.trim().length > 0
                                ? user.email.trim()
                                : null;

                        const [createdUser] = await tx
                            .insert(users)
                            .values({
                                email: emailValue,
                                name: user?.name ?? null,
                                image: user?.image ?? null,
                                emailVerified: emailValue ? new Date() : null,
                            })
                            .returning({ id: users.id });

                        await tx.insert(accounts).values({
                            userId: createdUser.id,
                            type: (account.type as AdapterAccount["type"]) ?? "oauth",
                            provider,
                            providerAccountId,
                            access_token: account.access_token ?? null,
                            refresh_token: account.refresh_token ?? null,
                            expires_at: account.expires_at ?? null,
                            token_type: account.token_type ?? null,
                            scope: account.scope ?? null,
                            id_token: account.id_token ?? null,
                            session_state: account.session_state ?? null,
                        });

                        return createdUser.id;
                    });

                    token.sub = dbUserId;
                } else if (user?.id) {
                    token.sub = user.id;
                }
                return token;
            },
            async session({ session, token }) {
                if (session?.user && token.sub) {
                    session.user.id = token.sub;
                }
                return session;
            },
        },
    };
}

export const authOptions: NextAuthOptions = buildAuthOptions();

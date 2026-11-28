/**
 * One-time, local-only migration helper to attach an existing demo user's rows
 * to a newly created GitHub OAuth user.
 *
 * Usage:
 *   npx tsx scripts/claim_demo_account.ts --from-user-id <uuid> --to-user-id <uuid> [--apply]
 *
 * Defaults to DRY RUN (no database writes). Pass --apply to execute in a transaction.
 * Refuses to run if --from-user-id is the legacy shared guest UUID.
 */

import { Pool } from "pg";
import { drizzle } from "drizzle-orm/node-postgres";
import { eq, sql } from "drizzle-orm";
import { journals, feedback, users } from "../frontend/src/lib/schema";

const GUEST_UUID = "00000000-0000-0000-0000-000000000001";
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function parseArgs(argv: string[]) {
    let fromUserId = "";
    let toUserId = "";
    let apply = false;

    for (let i = 0; i < argv.length; i++) {
        if (argv[i] === "--from-user-id" && argv[i + 1]) {
            fromUserId = argv[++i];
        } else if (argv[i] === "--to-user-id" && argv[i + 1]) {
            toUserId = argv[++i];
        } else if (argv[i] === "--apply") {
            apply = true;
        }
    }
    return { fromUserId, toUserId, apply };
}

async function main() {
    const { fromUserId, toUserId, apply } = parseArgs(process.argv.slice(2));

    if (!UUID_RE.test(fromUserId) || !UUID_RE.test(toUserId)) {
        console.error("Error: --from-user-id and --to-user-id must both be valid UUIDs.");
        process.exit(1);
    }

    if (fromUserId.toLowerCase() === GUEST_UUID) {
        console.error(`Refusing: --from-user-id cannot be the shared guest UUID (${GUEST_UUID}).`);
        process.exit(1);
    }

    if (fromUserId.toLowerCase() === toUserId.toLowerCase()) {
        console.error("Error: --from-user-id and --to-user-id must be different.");
        process.exit(1);
    }

    const dbUrl = process.env.DATABASE_URL;
    if (!dbUrl) {
        console.error("Error: DATABASE_URL environment variable is required.");
        process.exit(1);
    }

    const pool = new Pool({ connectionString: dbUrl });
    const db = drizzle(pool);

    try {
        const [fromUser] = await db.select({ id: users.id }).from(users).where(eq(users.id, fromUserId)).limit(1);
        const [toUser] = await db.select({ id: users.id }).from(users).where(eq(users.id, toUserId)).limit(1);

        if (!fromUser) {
            console.error(`Error: source user ${fromUserId} not found.`);
            process.exit(1);
        }
        if (!toUser) {
            console.error(`Error: target user ${toUserId} not found.`);
            process.exit(1);
        }

        const [{ count: journalCount }] = await db
            .select({ count: sql<number>`count(*)::int` })
            .from(journals)
            .where(eq(journals.userId, fromUserId));

        const [{ count: thoughtCount }] = await db.execute<{ count: number }>(
            sql`SELECT count(*)::int AS count FROM thoughts t INNER JOIN journals j ON t.journal_id = j.id WHERE j.user_id = ${fromUserId}`
        ).then((r) => r.rows);

        const [{ count: feedbackCount }] = await db
            .select({ count: sql<number>`count(*)::int` })
            .from(feedback)
            .where(eq(feedback.userId, fromUserId));

        console.log(
            `[${apply ? "APPLY" : "DRY RUN"}] Rows owned by ${fromUserId} -> ${toUserId}: ` +
            `journals=${journalCount}, thoughts_via_journals=${thoughtCount}, feedback=${feedbackCount}`
        );

        if (!apply) {
            console.log("Dry run complete. No rows modified. Re-run with --apply to execute.");
            return;
        }

        await db.transaction(async (tx) => {
            await tx.update(journals).set({ userId: toUserId }).where(eq(journals.userId, fromUserId));
            await tx.update(feedback).set({ userId: toUserId }).where(eq(feedback.userId, fromUserId));
        });

        console.log("Migration committed successfully.");
    } finally {
        await pool.end();
    }
}

main().catch((err) => {
    console.error("Migration failed:", err);
    process.exit(1);
});

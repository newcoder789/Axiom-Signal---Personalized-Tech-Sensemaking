-- Migration: 0002_quota_tables.sql
-- Adds per-user and global daily verdict quota tables.
-- Apply with: cd frontend && npx drizzle-kit migrate
-- VERDICT_DAILY_LIMIT (default 10) and GLOBAL_DAILY_VERDICT_CAP (default 40) are
-- TARGET assumptions, not empirically measured values.

CREATE TABLE IF NOT EXISTS "usage_quota" (
	"user_id" uuid NOT NULL,
	"day" date NOT NULL,
	"verdict_count" integer DEFAULT 0 NOT NULL,
	CONSTRAINT "usage_quota_user_id_day_pk" PRIMARY KEY("user_id","day")
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "usage_quota_global" (
	"day" date PRIMARY KEY NOT NULL,
	"verdict_count" integer DEFAULT 0 NOT NULL
);
--> statement-breakpoint
DO $$ BEGIN
 ALTER TABLE "usage_quota" ADD CONSTRAINT "usage_quota_user_id_users_id_fk" FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE cascade ON UPDATE no action;
EXCEPTION
 WHEN duplicate_object THEN null;
END $$;

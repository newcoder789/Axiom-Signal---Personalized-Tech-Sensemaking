-- Allow nullable, non-unique users.email so GitHub OAuth users without email
-- or multiple provider accounts sharing an email never collide or auto-link.
ALTER TABLE "users" DROP CONSTRAINT IF EXISTS "users_email_unique";
ALTER TABLE "users" ALTER COLUMN "email" DROP NOT NULL;

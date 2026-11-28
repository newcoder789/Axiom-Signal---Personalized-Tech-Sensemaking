"""Dev helper: verify Neon Postgres schema, nullable users.email, and guest UUID row count.
Reads DATABASE_URL from environment or frontend/.env.local; never prints secrets.
"""
import os
import pathlib
import psycopg2

GUEST_UUID = "00000000-0000-0000-0000-000000000001"


def get_database_url() -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    env_path = pathlib.Path(__file__).resolve().parents[2] / "frontend" / ".env.local"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == "DATABASE_URL":
                    return v.strip().strip("\"'")
    raise RuntimeError("DATABASE_URL not set in environment or frontend/.env.local")


def main() -> None:
    conn = psycopg2.connect(get_database_url(), connect_timeout=15)
    cur = conn.cursor()
    cur.execute("SELECT 1")
    print("PING:", cur.fetchone())

    cur.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' ORDER BY table_name"
    )
    print("TABLES:", [r[0] for r in cur.fetchall()])

    cur.execute(
        "SELECT column_name, is_nullable, data_type "
        "FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'users' "
        "ORDER BY ordinal_position"
    )
    print("USERS_COLS:", cur.fetchall())

    cur.execute("SELECT COUNT(*) FROM users WHERE id = %s", (GUEST_UUID,))
    print("GUEST_ROWS_users:", cur.fetchone()[0])
    conn.close()


if __name__ == "__main__":
    main()

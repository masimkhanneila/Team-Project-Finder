"""CI-only setup: make the dedicated PostgreSQL test database on a fresh service."""
import os
import time
from sqlalchemy.engine import make_url
import psycopg

if not os.environ.get("CI"):
    raise SystemExit("Refusing CI DB creation outside GitLab CI")
main_url = make_url(os.environ["DATABASE_URL"])
test_url = make_url(os.environ["TEST_DATABASE_URL"])
if main_url.get_backend_name() != "postgresql" or test_url.get_backend_name() != "postgresql" or not test_url.database.endswith("_test"):
    raise SystemExit("CI test DB URL is not a safe PostgreSQL *_test database")
if main_url.database == test_url.database:
    raise SystemExit("Production and test database URLs cannot match")

connection_kwargs = {
    "host": main_url.host, "port": main_url.port or 5432, "dbname": main_url.database,
    "user": main_url.username, "password": main_url.password,
}
for attempt in range(30):
    try:
        with psycopg.connect(**connection_kwargs, autocommit=True) as conn:
            exists = conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (test_url.database,)).fetchone()
            if not exists:
                from psycopg import sql
                conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(test_url.database)))
        print("Separate test PostgreSQL database is ready")
        break
    except psycopg.OperationalError:
        if attempt == 29:
            raise
        time.sleep(1)

# Testing notes

## Database review — 2026-12-16 (Sanzhar, branch `feature/database-improvements`)

**Environment:** Windows, Python 3.13.14, pytest 9.2.0, PostgreSQL 18 (local), separate test database `teamfinder_v2_test`.

### Automated tests (PostgreSQL)

```powershell
python -m pytest -v
```

Result: **25 passed** (6 in `tests/test_security.py`, 19 in `tests/test_workflows.py`) in about 7 s.
One warning: Starlette deprecation notice for `httpx` in `TestClient` — not a test failure.

The test fixture refuses to run unless `TEST_DATABASE_URL` points to a PostgreSQL database whose name ends with `_test` and differs from `DATABASE_URL`, so the development or production database cannot be wiped by tests.

### Migrations (development database `teamfinder_v2`)

| Command | Result |
|---|---|
| `alembic current` | `002_community (head)` |
| `alembic check` | `No new upgrade operations detected.` — the SQLAlchemy models and the migrated schema match. |
| `alembic downgrade base` | Ran `002_community -> 001_initial -> base` without errors. |
| `alembic upgrade head` | Ran `base -> 001_initial -> 002_community` without errors. |

This matters because the pytest fixture builds tables with `Base.metadata.create_all()`, not with Alembic. `alembic check` confirms that the migrations produce the same schema the tests use.

### Schema review

Checked models, relationships, primary keys, foreign keys (`CASCADE` / `RESTRICT`), unique and check constraints, and indexes. Details are documented in `docs/ERD.md`. No schema changes were made in this review.

### Not covered by automated tests

- Concurrent acceptance of the last seat (protected by `SELECT ... FOR UPDATE`) is not tested with parallel requests.
- One-accepted-member-per-role is enforced in the service layer, not by a database constraint.

## Earlier note

17 pytest functions passed using a temporary SQLite fixture override, including the new invitation, role collision, profile and bookmark workflow. Original local SQLite smoke passed. JavaScript syntax checked with Node.

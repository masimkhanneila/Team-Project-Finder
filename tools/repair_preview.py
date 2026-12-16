"""Back up and repair orphaned project records in the local preview database only."""
import sqlite3
from pathlib import Path
from datetime import datetime


def main():
    path = Path("preview.db").resolve()
    if not path.is_file():
        raise SystemExit("preview.db not found. Run from the project root; no changes made.")
    backup = path.with_name(f"preview.backup-{datetime.now():%Y%m%d-%H%M%S-%f}.db")
    with sqlite3.connect(path.as_uri() + "?mode=rw", uri=True) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"users", "projects", "applications", "saved_projects"} <= tables:
            raise SystemExit("Unexpected database schema; no changes made.")
        with sqlite3.connect(backup) as dst:
            db.backup(dst)
        print(f"Backup: {backup.name}")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        for table in ("applications", "saved_projects"):
            result = db.execute(f"DELETE FROM {table} WHERE NOT EXISTS (SELECT 1 FROM projects WHERE projects.id = {table}.project_id)")
            print(f"Removed {result.rowcount} orphaned rows from {table}")
        db.commit()
    print("Repair complete. Existing users and projects were not deleted.")


if __name__ == "__main__":
    main()

"""Quick dependency-free local sanity test, NOT a substitute for PostgreSQL pytest."""
import os
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    os.environ["DATABASE_URL"] = "sqlite+pysqlite:///" + str(Path(tmp) / "smoke.db")
    os.environ["JWT_SECRET_KEY"] = "temporary-local-smoke-test-secret-just-for-tests"

    from fastapi.testclient import TestClient
    from app.database import Base, engine
    from app import models  # noqa: F401
    from app.main import app

    Base.metadata.create_all(engine)
    with TestClient(app) as client:
        def register(name, email):
            r = client.post("/api/auth/register", json={"full_name": name, "email": email, "password": "TestPass123!"})
            assert r.status_code == 201, r.text
        def auth(email):
            r = client.post("/api/auth/login", json={"email":email, "password":"TestPass123!"})
            assert r.status_code == 200, r.text
            return {"Authorization": "Bearer " + r.json()["access_token"]}

        for name, email in [("Alex Morgan", "alex@example.com"), ("Jamie Chen", "jamie@example.com"), ("Taylor Rivera", "taylor@example.com")]:
            register(name, email)
        a, b, c = (auth(x) for x in ("alex@example.com", "jamie@example.com", "taylor@example.com"))
        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/health").status_code == 200
        assert client.get("/").status_code == 200
        p = client.post("/api/projects", headers=a, json={"title":"Campus Study Tool", "description":"A planning application for student teams.", "skills_required":"Python, JS", "category":"Technology", "team_size":2})
        assert p.status_code == 201, p.text
        pid = p.json()["id"]
        assert client.get(f"/api/projects/{pid}").json()["members_count"] == 1
        assert client.patch(f"/api/projects/{pid}",headers=b,json={"title":"Tampered"}).status_code == 403
        assert client.post(f"/api/projects/{pid}/apply",headers=a,json={}).status_code == 409
        first = client.post(f"/api/projects/{pid}/apply",headers=b,json={"message":"I like Python"})
        second = client.post(f"/api/projects/{pid}/apply",headers=c,json={})
        assert (first.status_code,second.status_code) == (201,201), (first.text,second.text)
        aid, bid = first.json()["id"], second.json()["id"]
        assert client.post(f"/api/projects/{pid}/apply",headers=b,json={}).status_code == 409
        assert client.patch(f"/api/projects/{pid}/applications/{aid}",headers=b,json={"status":"accepted"}).status_code == 403
        accepted = client.patch(f"/api/projects/{pid}/applications/{aid}",headers=a,json={"status":"accepted"})
        assert accepted.status_code == 200, accepted.text
        assert client.patch(f"/api/projects/{pid}/applications/{bid}",headers=a,json={"status":"accepted"}).status_code == 409
        assert client.get(f"/api/projects/{pid}").json()["spots_left"] == 0
        assert client.get(f"/api/projects/{pid}/members").status_code == 200
        assert len(client.get(f"/api/projects/{pid}/members").json()) == 2
        assert client.get("/api/projects?q=python").status_code == 200
        assert client.patch(f"/api/projects/{pid}",headers=a,json={"title":"Updated student tool"}).status_code == 200
        assert client.delete(f"/api/projects/{pid}",headers=b).status_code == 403
        assert client.delete(f"/api/projects/{pid}",headers=a).status_code == 204
        assert client.get(f"/api/projects/{pid}").status_code == 404
        print("PASS: 20 local API smoke assertions (SQLite only; PostgreSQL tests still required)")

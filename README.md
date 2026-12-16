# Team Project Finder
CSS 225 final project. A same-origin FastAPI and vanilla JavaScript student recruitment platform.

## Windows setup
From this folder in VS Code PowerShell:
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
notepad .env
```
Set JWT_SECRET_KEY to the generated secret. Create a new PostgreSQL database named `teamfinder_v2` and a separate local `teamfinder_v2_test` database using pgAdmin or psql. Set DATABASE_URL and TEST_DATABASE_URL to their own connection strings. For a hosted database use the Render external URL, replacing `postgresql://` with `postgresql+psycopg://` and adding `?sslmode=require` (or `&sslmode=require` if a query exists). Keep the test database local and never use production for tests.
```powershell
alembic upgrade head
python -m uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs. To test: `python -m pytest -q`. To seed demo data (optional): `python -m tools.seed_demo` (local/demo database only).

## Features
Register/login/logout, project CRUD, search/filter, applications, member lists, developer profiles, exact skill-overlap percentage, role-specific recruitment, available student directory, invitations, bookmarks and created/joined teams. Profile visibility is opt-in. Roles are optional, comma-separated, one seat per distinct role; unused roles may be changed if capacity permits; roles with pending or accepted applications are protected, and pending general applications must be resolved before adding roles. Invited students decide their own invitations; owners decide normal applications. Project row locks serialize approvals and capacity changes. Skill scores are calculated in the frontend, not used for authorization.

## Architecture
`app/models`: SQLAlchemy; `app/schemas`: Pydantic; `app/routers`: API; `app/services`: business rules; `frontend`: HTML/CSS/JS and SVG logo; `alembic`: migrations; `tests`: PostgreSQL integration tests. The frontend is a single-page app with dialog-based detail and edit forms.

## Collaboration
Create a private shared GitLab repository, add all four members and examiner access as required. Work in branches and review merge requests. `.gitlab-ci.yml` runs tests with PostgreSQL. Do not commit `.env`. See TEAM_TASKS.md for proposed assignments. Record actual contributions and AI assistance; starter code was generated with AI and requires team review and verification.

## Verification
17 pytest functions passed using a temporary SQLite test fixture, and the original smoke check passed. JavaScript syntax checked. Real PostgreSQL tests and migrations, browser testing and hosted deployment are still required. No cloud resources or repository have been provisioned.


### Authentication Security

- Argon2 password hashing.
- JWT authentication with HS256.
- Required expiration and subject claims.
- Dummy password verification to reduce timing attacks.
- Backend authorization and ownership checks.
- Automated authentication and security tests.
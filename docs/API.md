# API routes

Interactive API documentation: http://127.0.0.1:8000/docs

| Method | Path | Who | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | Anyone | Register and hash password |
| POST | `/api/auth/login` | Anyone | Obtain signed JWT |
| GET | `/api/auth/me` | Authenticated | Get current user |
| GET | `/api/projects` | Anyone | Browse and search (q, category, open_only) |
| GET | `/api/projects/mine` | Authenticated | See owned projects |
| POST | `/api/projects` | Authenticated | Publish project |
| GET | `/api/projects/{id}` | Anyone | See project and team |
| PATCH | `/api/projects/{id}` | Owner | Edit project |
| DELETE | `/api/projects/{id}` | Owner | Delete project and its applications |
| GET | `/api/projects/{id}/members` | Anyone | Creator + accepted members |
| POST | `/api/projects/{id}/apply` | Logged-in non-owner | Apply to project |
| GET | `/api/projects/{id}/applications` | Owner | List applicants, private messages |
| PATCH | `/api/projects/{id}/applications/{app_id}` | Owner | Accept or reject pending application |
| GET | `/api/applications/mine` | Authenticated | Applicant's application history |
| DELETE | `/api/applications/{id}` | Applicant | Withdraw pending application |
| GET | `/api/health` | Anyone | Server status |

HTTP responses: 201 created, 200 success, 204 deleted, 401 unauthenticated, 403 forbidden, 404 not found, 409 business conflict, 422 invalid input.

### Typical request flow

1. Student completes a form in `frontend/app.js`.
2. Browser `fetch()` sends JSON and an optional `Authorization: Bearer ...` token.
3. `app/routers/*.py` parses input via Pydantic v2 schemas and JWT dependency.
4. `app/services/*.py` applies authorization and business rules.
5. SQLAlchemy reads/writes PostgreSQL, commits, and returns the updated record.
6. FastAPI serializes JSON; JavaScript checks `response.ok`, rerenders the DOM and shows a toast.

## Community additions (all require authentication)
- PATCH /api/profile — update own skills, bio, preferred_role, available.
- GET /api/students?q= — opted-in students only; no email/password.
- POST /api/projects/{id}/invite — owner sends student_id, role, message.
- PATCH /api/projects/{id}/applications/{id} — invited student decides invitations; owner decides normal applications.
- GET /api/teams — owned and accepted projects.
- GET /api/saved; PUT /api/saved/{id}; DELETE /api/saved/{id} — own bookmarks.
- Project create/update accepts optional roles; apply accepts optional role (required for role-based projects).

# API routes

Interactive API documentation: http://127.0.0.1:8000/docs

| Method | Path | Who | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | Anyone | Register and hash password |
| POST | `/api/auth/login` | Anyone | Obtain signed JWT |
| GET | `/api/auth/me` | Authenticated | Get current user |
| GET | `/api/projects` | Anyone | Browse and search (q, category, open_only) |
| GET | `/api/projects/mine` | Authenticated | See projects created by the current user |
| POST | `/api/projects` | Authenticated | Publish a project |
| GET | `/api/projects/{id}` | Anyone | See project details and team |
| GET | `/api/projects/{id}/members` | Anyone | Creator + accepted members |
| PATCH | `/api/projects/{id}` | Owner | Partially update a project |
| DELETE | `/api/projects/{id}` | Owner | Delete project and dependent applications/bookmarks |
| POST | `/api/projects/{id}/apply` | Logged-in non-owner | Apply to project |
| GET | `/api/projects/{id}/applications` | Owner | List applicants, private messages |
| PATCH | `/api/projects/{id}/applications/{app_id}` | Owner | Accept or reject pending application |
| GET | `/api/applications/mine` | Authenticated | Applicant's application history |
| DELETE | `/api/applications/{id}` | Applicant | Withdraw pending application |
| GET | `/api/health` | Anyone | Server status |

HTTP responses: 201 created, 200 success, 204 success without a body (delete, save/remove bookmark), 401 unauthenticated, 403 forbidden, 404 not found, 409 business conflict, 422 invalid input.

### Typical request flow

1. Student completes a form in `frontend/app.js`.
2. Browser `fetch()` sends JSON and an optional `Authorization: Bearer ...` token.
3. `app/routers/*.py` parses input via Pydantic v2 schemas and JWT dependency.
4. `app/services/*.py` applies authorization and business rules.
5. SQLAlchemy reads/writes PostgreSQL, commits, and returns the updated record.
6. FastAPI serializes JSON; JavaScript checks `response.ok`, rerenders the DOM and shows a toast.


## Project management and discovery details

### Browse query parameters
- `q` (string, optional, maximum 120 characters): case-insensitive substring search across project title, description, and required skills. `%` and `_` are matched literally. An empty value returns all projects.
- `category` (string, optional): exact, case-sensitive category match; an unknown category returns an empty list. Supported values: `Technology`, `Research`, `Design`, `Business`, `Social Impact`, `Other`.
- `open_only` (boolean, optional, default `false`): include only projects marked open that still have an available team seat.
- Browse results are ordered newest first and limited to 100 projects.

### Project input validation
- `title`: 3–120 characters; whitespace-only values are rejected.
- `description`: 15–3000 characters; whitespace-only values are rejected.
- `skills_required`: 2–250 characters, comma-separated; values without at least one skill (only spaces or commas) are rejected.
- `category`: one of the six supported categories listed above.
- `team_size`: integer from 2 through 12.
- `roles`: up to 500 characters; at most one distinct role per non-owner seat, with each role no longer than 80 characters.
- Updates use `PATCH` and validate only supplied fields; explicit `null` values are rejected. Team size cannot be reduced below the current number of members, and role changes cannot invalidate pending or accepted applications.

### Saved projects
- `GET /api/saved` returns only the authenticated user's saved projects.
- `PUT /api/saved/{id}` saves a project; repeating the request does not create a duplicate bookmark.
- `DELETE /api/saved/{id}` removes the current user's bookmark; deleting a bookmark that is already absent is safe.
- Saving a project that does not exist returns 404.
- All three endpoints require authentication.

### Skill matching (frontend)
Project cards and the project detail view show the percentage of the project's required skills that appear in the current user's comma-separated profile skills. It is hidden for guests, for the project's owner, and for users without skills in their profile. Matching is case-insensitive and based on exact skill names; synonyms and semantic similarity are not inferred.

### Verification results — 2026-12-16 (branch `feature/project-improvements`)

`python -m pytest -v`: **58 passed, 0 failed** on PostgreSQL 16 with a separate `teamfinder_test` database (Linux, Python 3.13).

| Area | Checked | Result |
|---|---|---|
| CRUD | Create, read, full and partial update, delete, 404 for a missing project | Passed |
| Ownership | Another user gets 403 and a guest gets 401 on update/delete; the project stays unchanged | Passed |
| Validation | Length limits, blank values, category, team size, roles, `null` on update | Fixed: `skills_required` made only of commas was accepted, now 422 |
| Search | Title, description, skills, letter case, empty query; student search by name, skill, role | Fixed: `%` and `_` acted as wildcards, now literal |
| Filters | `category`, `open_only` (closed and full projects hidden), both combined with `q` | Passed |
| Saved projects | Save, repeat save, remove, repeat remove, isolation between users, 401 for guests | Fixed in UI: only the relevant Save/Remove button is shown |
| Skill matching | Letter case, spaces, duplicate skills, partial match, empty profile (checked separately, not part of pytest) | Passed |

Known limitation: a project id above 2147483647 or a NUL character in text input returns 500 instead of a 4xx response.

## Community additions (all require authentication)
- PATCH /api/profile — update own skills, bio, preferred_role, available.
- GET /api/students?q= — opted-in students only, excluding yourself; no email/password. `q` searches name, skills and preferred role (case-insensitive, `%` and `_` literal, maximum 120 characters).
- POST /api/projects/{id}/invite — owner sends student_id, role, message.
- PATCH /api/projects/{id}/applications/{id} — invited student decides invitations; owner decides normal applications.
- GET /api/teams — owned and accepted projects.
- GET /api/saved; PUT /api/saved/{id}; DELETE /api/saved/{id} — own bookmarks.
- Project create/update accepts optional roles; apply accepts optional role (required for role-based projects).

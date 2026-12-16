# 15-minute defence plan (all four students must speak)

| Time | Presenter | What to show or explain |
|---|---|---|
| 0–2 min | Student 1 | Problem, audience, three-table ERD, PostgreSQL/Alembic |
| 2–5 min | Student 3 | Browser demo: browse/search, registration/login, create and edit project |
| 5–7 min | Student 4 | Browser demo: switch user, apply, approve, member list, persistence on reload |
| 7–9 min | Student 2 | FastAPI routers/services, creator checks, 409 errors, row lock and capacity |
| 9–11 min | Student 1 | Foreign keys, unique constraint, SQLAlchemy relationships, migration |
| 11–13 min | Students 3 and 4 | Fetch/async-await, DOM, Argon2/JWT, errors/responsive accessibility |
| 13–15 min | Everyone | Teacher's individual Q&A |

**Must demonstrate:** after signing in as creator, publish a project with team size 2. Switch to applicant, apply. Switch back to creator, accept, and show member count 2/2. Try another acceptance and show 409 `Cannot accept: team capacity reached`. Try editing as the second user to show 403. Reload to show persistence.

### Questions to prepare for

- **Why SQLAlchemy?** It maps Python model classes to SQL tables and composes queries safely.
- **What is Alembic?** Schema version-control with upgrade/downgrade migrations.
- **What does Depends do?** FastAPI calls the dependency to inject a DB session or authenticated user.
- **How are passwords secured?** `argon2-cffi` hashes them with Argon2; plaintext is never stored.
- **What is a JWT?** A signed bearer token with user ID and expiry; every protected request is verified server-side.
- **Why use `with_for_update()`?** It locks the project row inside a transaction; two concurrent approval requests cannot both claim the last seat.
- **Why 403 vs 401?** 401 means no valid login, 403 means logged in but lacks permission.
- **How does creator count toward capacity?** `1 + count(accepted applications)`.
- **What is `model_dump(exclude_unset=True)`?** Only fields explicitly provided in the PATCH request are applied.
- **What is `rollback()`?** It undoes a failed transaction after a database integrity error.
- **Why no team_members table?** Team membership is derived from `accepted` applications plus the creator; 3 tables are sufficient.

Before presenting, each student should trace one click: frontend event → Fetch API → router → Pydantic → service → SQLAlchemy → PostgreSQL → JSON → DOM.

---

# Recruitment, applications and invitations

## Workflow

1. The creator publishes a project with a team size and, optionally, named roles.
2. A student applies (`POST /api/projects/{id}/apply`) or the creator invites an available student (`POST /api/projects/{id}/invite`). Both create a row in `applications` with status `pending`; an invitation has `invited = true`.
3. The request is decided with `PATCH /api/projects/{id}/applications/{application_id}`. The creator decides a normal application, the invited student decides their own invitation.
4. `accepted` makes the student a team member. `rejected` does not. Both are final.
5. While the request is `pending`, the student can remove it with `DELETE /api/applications/{id}`.

## Business rules

| Rule | Response | Where |
|---|---|---|
| Creator applies to their own project | 409 | `application_service.apply()` |
| Second application from the same student to the same project | 409 | `apply()`, plus `IntegrityError` handling for simultaneous requests |
| Applying while recruitment is closed | 409 | `apply()` |
| Applying to a full team | 409 | `apply()` |
| Role is occupied or does not exist | 409 | `apply()` + `open_roles()` |
| Inviting to someone else's project | 403 | `require_owner()` |
| Inviting a student who is not available | 409 | `apply()` |
| Outsider decides an application | 403 | `decide()` + `require_owner()` |
| Anyone except the invited student decides an invitation | 403 | `decide()` |
| Deciding a request that is not pending | 409 | `decide()` |
| Accepting when the team is full | 409 | `decide()` |
| Accepting while recruitment is closed | 409 | `decide()` |
| Decision other than `accepted` / `rejected` | 422 | `DecisionIn` (Pydantic `Literal`) |
| Withdrawing someone else's application | 403 | `withdraw()` |
| Withdrawing a request that is not pending | 409 | `withdraw()` |

## Key logic

- **Capacity** is `1 + accepted applications`, because the creator occupies one seat. It is checked twice: when applying and again when accepting, since the team may have filled up in between.
- **Open roles** are the project's roles minus the roles of accepted applications. A pending application does not reserve a role.
- **Concurrency:** `apply()` and `decide()` lock the project row with `SELECT ... FOR UPDATE`, so two simultaneous acceptances cannot both take the last seat.
- **Authentication vs authorization:** `current_user` checks who is making the request (401 without a valid token). The service then checks whether that user may perform the action (403 if not).

## Verification

Existing tests in `tests/test_workflows.py` cover self-applications, duplicates, acceptance, capacity, unauthorized decisions and withdrawal. Edge cases were added in `tests/test_recruitment.py`:

- applying for an occupied role
- an invalid decision value leaves the application pending
- a student rejects an invitation and cannot accept it afterwards
- only the invited student can decide an invitation
- inviting an unavailable student
- accepting an invitation after the team became full
- accepting while recruitment is closed
- withdrawing another student's application

Run with `python -m pytest -v` against a separate PostgreSQL test database. The review found no failures in the rules above, so no changes to the application code were needed.

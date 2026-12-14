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

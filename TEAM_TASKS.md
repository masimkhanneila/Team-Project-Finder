# Four-person collaboration plan (CSS 225)

**Important:** this is the proposed division of work. Replace `Student N` with the actual names and update the contribution table to reflect work you really did. Every teammate must commit code, review a teammate's merge request, and understand the entire application.

| Student | Main area | Concrete files and deliverables | Branch |
|---|---|---|---|
| 1 | PostgreSQL and ORM | `app/models/*`, `app/database.py`, `alembic/*`, `docs/ERD.md`, DB tests | `feature/database-migrations` |
| 2 | FastAPI services and rules | `app/services/*`, `app/routers/projects.py`, `app/routers/applications.py`, `tests/test_workflows.py` | `feature/backend-workflows` |
| 3 | Frontend HTML/CSS | `frontend/index.html`, `frontend/styles.css`, responsive layouts/accessibility | `feature/frontend-ui` |
| 4 | JWT/auth and frontend integration | `app/security.py`, `app/routers/auth.py`, `frontend/app.js`, `docs/API.md`, `README.md` | `feature/auth-integration` |

## Work plan

| Day | Milestone and expected evidence |
|---|---|
| 1 | Agree requirements, sketch pages, assign four real people and set up GitLab issues |
| 2 | ERD, models, Pydantic schemas, endpoints, first migration |
| 3 | Register/login/JWT, backend-protected routes, first tests |
| 4 | Project CRUD, `403` ownership tests, `/docs` demonstration |
| 5 | Browse/create forms connected via Fetch to PostgreSQL |
| 6 | Edit/delete; application, acceptance and capacity workflow |
| 7 | Responsive UI, empty/loading/error/success states, accessibility |
| 8 | Isolated PostgreSQL automated tests, manual role and persistence tests |
| 9 | Final README, real contribution table, prepared demo data and defence slides |
| 10 | Optional final rehearsal, resolve review comments |

## GitLab workflow

1. One student creates **a new GitLab repository** named `team-project-finder` and adds all four team members.
2. Commit the starter code to `main`. Do not commit `.env` or database passwords.
3. Each teammate creates their own `feature/*` branch, makes meaningful changes and pushes that branch.
4. Open a merge request to `main`; request review by a *different* teammate.
5. Run tests and review before merging. Pull `main` regularly and resolve conflicts.
6. Keep a simple merge request history and screenshot of the green test run for the defence.

## Actual contribution table (fill before submitting)

| Member | Actual changes (commits / MR links) | Code reviewed | Testing/defence ownership |
|---|---|---|---|
| Student 1 | To be filled by team | To be filled | ERD/migrations |
| Student 2 | To be filled by team | To be filled | Service rules/tests |
| Student 3 | To be filled by team | To be filled | Frontend/accessibility |
| Student 4 | To be filled by team | To be filled | Auth/integration/README |

### AI-use disclosure template

"We used ChatGPT to generate an initial scaffold for Team Project Finder, including sample API, UI, migrations, tests and documentation. Team members reviewed, corrected and tested the code, made additional commits and merge requests, and can explain their contributions. We did not share credentials with AI tools." Adjust to reflect only the work actually completed.

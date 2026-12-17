# Team Project Finder

CSS 225 Final Project — SDU University

Team Project Finder is a full-stack web application that helps university students discover projects, find teammates based on their skills and interests, and manage team recruitment through a structured process.

## Features

- User registration, login and logout
- Developer profiles and skill management
- Project creation, viewing, editing and deletion
- Project search and category filtering
- Skill compatibility percentage
- Role-based recruitment
- Project applications and invitations
- Available student directory
- Saved projects
- Created and joined teams
- Team capacity management
- Authentication and resource ownership checks
- Responsive user interface

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, Vanilla JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Data validation | Pydantic |
| Database migrations | Alembic |
| Authentication | JWT |
| Password hashing | Argon2 |
| Database driver | Psycopg |
| Testing | Pytest |
| API documentation | Swagger UI |
| Version control | Git, GitLab, GitHub |
| Deployment | Render |

## Architecture

The application follows a layered architecture that separates the user interface, API endpoints, business logic and database operations.

```text
Browser
   |
   | HTTP requests / JSON
   v
FastAPI Routers
   |
   v
Pydantic Validation
   |
   v
Service Layer
   |
   v
SQLAlchemy ORM
   |
   v
PostgreSQL
```

The frontend and backend are served from the same origin. JavaScript communicates with the REST API using the Fetch API and async/await.

## Project Structure

```text
TeamProjectFinder/
├── app/
│   ├── models/
│   ├── schemas/
│   ├── routers/
│   ├── services/
│   ├── config.py
│   ├── database.py
│   ├── security.py
│   └── main.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   └── logo.svg
├── alembic/
├── tests/
├── tools/
├── docs/
├── .env.example
├── .gitignore
├── .gitlab-ci.yml
├── alembic.ini
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── TEAM_TASKS.md
└── README.md
```

## Local Installation

### Prerequisites

- Python 3.12 recommended
- PostgreSQL
- Git
- VS Code or another IDE

### 1. Clone the repository

```bash
git clone https://gitlab.com/neyl20052008/team-project-finder.git
cd team-project-finder
```

### 2. Create a virtual environment

For Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

For Linux, macOS or WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

### 3. Configure PostgreSQL

Create two separate PostgreSQL databases:

- `teamfinder_v2` — application database
- `teamfinder_v2_test` — testing database

Create a `.env` file using `.env.example`.

Windows:

```powershell
Copy-Item .env.example .env
```

Linux or WSL:

```bash
cp .env.example .env
```

Generate a secure JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Configure the environment variables:

```env
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/teamfinder_v2
TEST_DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/teamfinder_v2_test
JWT_SECRET_KEY=your_generated_secret
ACCESS_TOKEN_MINUTES=120
```

Replace the example credentials with your PostgreSQL credentials.

Never commit the `.env` file or use the production database for automated testing.

### 4. Apply database migrations

```bash
alembic upgrade head
```

### 5. Start the application

```bash
python -m uvicorn app.main:app --reload
```

Open the following addresses:

- Application: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/api/health

### 6. Seed demo data (optional)

```bash
python -m tools.seed_demo
```

Only run the seed command against a local or dedicated demonstration database.

## Database Design

The PostgreSQL database contains four main tables:

| Table | Purpose |
|---|---|
| `users` | User accounts, hashed passwords and developer profiles |
| `projects` | Project information, owners, required skills and team capacity |
| `applications` | Recruitment applications, invitations and their statuses |
| `saved_projects` | Projects bookmarked by users |

SQLAlchemy manages database operations and relationships. Alembic manages schema changes through version-controlled migrations.

The database uses primary keys, foreign keys, constraints and indexes to maintain data integrity.

See `docs/ERD.md` for the entity relationship diagram.

## REST API

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| GET | `/api/auth/me` | Retrieve the authenticated user |
| GET | `/api/projects` | Browse and filter projects |
| POST | `/api/projects` | Create a project |
| GET | `/api/projects/mine` | Retrieve owned projects |
| GET | `/api/projects/{id}` | Retrieve project details |
| PATCH | `/api/projects/{id}` | Update a project |
| DELETE | `/api/projects/{id}` | Delete a project |
| POST | `/api/projects/{id}/apply` | Apply to a project |
| GET | `/api/projects/{id}/members` | Retrieve team members |
| GET | `/api/applications/mine` | Retrieve user applications |
| PATCH | `/api/profile` | Update a developer profile |
| GET | `/api/students` | Discover available students |
| GET | `/api/saved` | Retrieve saved projects |
| GET | `/api/teams` | Retrieve created and joined teams |

Additional endpoints for invitations, application decisions and bookmarks are available through Swagger UI.

## Authentication and Security

The application implements:

- Argon2 password hashing.
- JWT authentication using HS256.
- Required expiration (`exp`) and subject (`sub`) claims.
- Token expiration validation.
- Dummy password verification to reduce authentication timing differences.
- Backend authorization and project ownership checks.
- Pydantic request validation.
- Database integrity constraints.
- Environment-based secret management.
- Automated authentication and security tests.

Passwords are never stored as plaintext. Protected endpoints require a valid access token sent through the Authorization header.

The frontend stores the access token in sessionStorage and uses it for authenticated requests.

## Business Logic

Project owners can create, update and delete their projects and manage incoming applications.

Recruitment rules include:

- Prevention of duplicate applications.
- Prevention of applications to a user's own project.
- Enforcement of maximum team capacity.
- Role-specific recruitment.
- Protection of roles associated with pending or accepted applications.
- Owner approval or rejection of normal applications.
- Invited students deciding their own invitations.
- PostgreSQL row locking to serialize competing approvals and capacity changes.

The project creator counts as a team member.

Developer profile visibility is opt-in.

## Skill Matching

Skill compatibility is calculated in the frontend using the overlap between the student's skills and the project's required skills.

```text
Skill Match (%) =
    Matching Skills / Required Skills × 100
```

The percentage helps students discover relevant projects. It is a recommendation feature and is not used for authorization.

## Testing

The application uses Pytest and a separate PostgreSQL testing database.

Run all tests:

```bash
python -m pytest -v
```

Run tests with concise output:

```bash
python -m pytest -q
```

### Verified Test Results

| Test category | Passed |
|---|---:|
| Project management | 25 |
| Recruitment | 8 |
| Authentication and security | 6 |
| General application workflows | 19 |
| **Total** | **58** |

Latest recorded local test result:

```text
58 passed, 1 warning
```

The tests cover authentication, validation, CRUD operations, authorization, recruitment rules, capacity management and general application workflows.

GitLab CI configuration is included to support automated testing with PostgreSQL.

## Deployment

The application is deployed on Render as a Python web service connected to PostgreSQL.

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Production environment variables are configured through the hosting dashboard.

### Project Links

- GitLab: https://gitlab.com/neyl20052008/team-project-finder
- GitHub: https://github.com/masimkhanneila/Team-Project-Finder
- Live application: https://team-project-finder-hce9.onrender.com/
- Production API documentation: https://team-project-finder-hce9.onrender.com//docs

## Team Contributions

| Team member | Responsibility |
|---|---|
| Neila | Authentication, security, developer profiles and application integration |
| Sanzhar | PostgreSQL, database architecture, migrations and database verification |
| Nurdaulet | Project CRUD, search, filtering and project management testing |
| Yerdaulet | Recruitment, applications, invitations, team capacity and recruitment testing |

The team used GitLab feature branches and merge requests to organize and integrate individual contributions.

Additional contribution details are documented in `TEAM_TASKS.md`.

## Documentation

- `docs/API.md` — API documentation
- `docs/ERD.md` — database design
- `docs/TESTING_NOTES.md` — testing documentation
- `docs/DEFENCE.md` — project defence preparation
- `TEAM_TASKS.md` — team responsibilities

## AI Assistance Statement

AI tools were used to assist with initial code generation, implementation guidance, debugging, testing, user interface design and documentation.

Team members reviewed, modified, integrated and tested the application. They are responsible for understanding their contributions, verifying functionality and explaining implementation decisions during the project defence.

## Academic Purpose

Developed as a final team project for the CSS 225 course at SDU University.

**Great ideas need great teammates.**
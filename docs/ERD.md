# ER diagram

```mermaid
erDiagram
 USERS ||--o{ PROJECTS : owns
 USERS ||--o{ APPLICATIONS : applies
 PROJECTS ||--o{ APPLICATIONS : receives
 USERS ||--o{ SAVED_PROJECTS : saves
 PROJECTS ||--o{ SAVED_PROJECTS : bookmarked
 USERS { int id PK
 string email UK
 string full_name
 string password_hash
 string skills
 string bio
 string preferred_role
 boolean available
 datetime created_at
 }
 PROJECTS { int id PK
 int owner_id FK
 string title
 text description
 string skills_required
 string category
 int team_size
 string roles
 boolean is_open
 datetime created_at
 datetime updated_at
 }
 APPLICATIONS { int id PK
 int project_id FK
 int applicant_id FK
 text message
 string status
 string role
 boolean invited
 datetime created_at
 }
 SAVED_PROJECTS { int user_id PK,FK
 int project_id PK,FK
 }
```

## Tables

The schema has **4 tables**: `users`, `projects`, `applications` and `saved_projects`.

| Table | Purpose |
|---|---|
| `users` | Account (email, Argon2 password hash) and developer profile (skills, bio, preferred role, availability). |
| `projects` | A project post created by one user (the owner). |
| `applications` | One student's request to join a project. Invitations use the same table with `invited = true`. |
| `saved_projects` | Bookmarks: a many-to-many link between users and projects. |

## Relationships

- **User 1 — N Project** (`projects.owner_id -> users.id`): a user can own many projects; each project has exactly one owner.
- **User 1 — N Application** (`applications.applicant_id -> users.id`): a user can apply to many projects.
- **Project 1 — N Application** (`applications.project_id -> projects.id`): a project can receive many applications.
- **User N — M Project** through `saved_projects` (bookmarks).

There is no separate `team_members` table. Team membership is derived: **members = the project owner + applications with `status = 'accepted'`**. This avoids storing the same fact twice.

## Constraints

| Constraint | Table | Rule |
|---|---|---|
| Primary keys | all | `id` (integer) for users, projects and applications; composite `(user_id, project_id)` for `saved_projects`. |
| `UNIQUE (email)` | `users` | One account per email. Emails are lower-cased before saving. |
| `uq_application_project_applicant` | `applications` | `UNIQUE (project_id, applicant_id)`: a student cannot apply to the same project twice. |
| `ck_application_status` | `applications` | `status IN ('pending', 'accepted', 'rejected')`. |
| `ck_project_team_size` | `projects` | `team_size BETWEEN 2 AND 12` (the owner counts as one member). |
| `NOT NULL` | all | Every column is required; text fields default to an empty string. |

## Foreign keys and deletion

| Foreign key | On delete | Effect |
|---|---|---|
| `projects.owner_id -> users.id` | `RESTRICT` | A user who owns projects cannot be deleted. |
| `applications.project_id -> projects.id` | `CASCADE` | Deleting a project deletes its applications. |
| `applications.applicant_id -> users.id` | `RESTRICT` | A user with applications cannot be deleted. |
| `saved_projects.user_id -> users.id` | `CASCADE` | Deleting a user removes their bookmarks. |
| `saved_projects.project_id -> projects.id` | `CASCADE` | Deleting a project removes its bookmarks. |

## Indexes

- `ix_users_email` (unique)
- `ix_projects_owner_id`
- `ix_applications_project_id`, `ix_applications_applicant_id`
- the unique constraint `(project_id, applicant_id)` also creates an index
- primary-key indexes on every table

## Design notes and known limitations

- **Roles and skills are stored as comma-separated text** (for example `"frontend,designer"`), not in a separate table. This is a deliberate simplification: a project has at most 11 roles, and the service layer parses, normalizes (trim + lower-case) and validates them. A fully normalized design would use a `project_roles` table.
- **One accepted member per role** and **team capacity** are enforced in the service layer, not by a database constraint. Concurrent approvals are serialized with a PostgreSQL row lock (`SELECT ... FOR UPDATE` via `with_for_update()`) on the project row, so two requests cannot take the last seat at the same time.
- `category` is validated by Pydantic against a fixed list; there is no database `CHECK` for it.
- Default values for `created_at`, `status` and `is_open` are set by SQLAlchemy (Python side), not by the database.

## Migrations

| Revision | Changes |
|---|---|
| `001_initial` | Creates `users`, `projects`, `applications`, keys, constraints and indexes. |
| `002_community` | Adds profile fields to `users`, `roles` to `projects`, `role` and `invited` to `applications`, and creates `saved_projects`. |

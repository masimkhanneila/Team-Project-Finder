# ER diagram
```mermaid
erDiagram
 USERS ||--o{ PROJECTS : owns
 USERS ||--o{ APPLICATIONS : applicant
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
 }
 PROJECTS { int id PK
 int owner_id FK
 string title
 string description
 string skills_required
 string category
 int team_size
 string roles
 boolean is_open
 }
 APPLICATIONS { int id PK
 int applicant_id FK
 int project_id FK
 string message
 string status
 string role
 boolean invited
 }
 SAVED_PROJECTS { int user_id PK,FK
 int project_id PK,FK
 }
```
Unique applicant/project pair. Owner plus accepted applicants are team members. Invitations use the same application record with invited=true. Bookmarks have a composite primary key. Roles are normalized text, with approval serialized by project row locks.

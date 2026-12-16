"""Project CRUD, search and ownership rules."""
from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, selectinload
from app.models import Application, Project, User, SavedProject
from app.schemas.project import ProjectCreate, ProjectUpdate


def require_project(db: Session, project_id: int, *, lock: bool = False) -> Project:
    stmt = select(Project).where(Project.id == project_id)
    if lock:
        stmt = stmt.with_for_update()
    project = db.scalar(stmt)
    if not project:
        raise HTTPException(404, "Project not found")
    return project


def require_owner(project: Project, user: User) -> None:
    if project.owner_id != user.id:
        raise HTTPException(403, "Only the project creator can perform this action")


def accepted_count(db: Session, project_id: int) -> int:
    return db.scalar(select(func.count(Application.id)).where(
        Application.project_id == project_id, Application.status == "accepted"
    )) or 0


def role_names(text: str) -> list[str]:
    return list(dict.fromkeys(x.strip().casefold() for x in text.split(",") if x.strip()))


def open_roles(db: Session, project: Project) -> list[str]:
    filled = set(db.scalars(select(Application.role).where(Application.project_id == project.id, Application.status == "accepted")).all())
    return [r for r in role_names(project.roles) if r not in filled]


def validate_roles(text, size):
    roles = role_names(text)
    if len(roles) > size - 1 or any(len(r) > 80 for r in roles):
        raise HTTPException(422, "List at most one role per available seat; each role must be 80 characters or fewer")


def project_out(db: Session, project: Project) -> dict:
    n = 1 + accepted_count(db, project.id)
    return {
        "id": project.id, "owner_id": project.owner_id,
        "owner_name": project.owner.full_name, "title": project.title,
        "description": project.description, "skills_required": project.skills_required,
        "category": project.category, "roles": project.roles, "open_roles": open_roles(db, project), "team_size": project.team_size,
        "is_open": project.is_open, "members_count": n,
        "spots_left": max(0, project.team_size - n),
        "created_at": project.created_at, "updated_at": project.updated_at,
    }


def detail_out(db: Session, project: Project) -> dict:
    data = project_out(db, project)
    members = [{"id": project.owner.id, "full_name": project.owner.full_name, "is_creator": True}]
    accepted = db.scalars(select(Application).options(selectinload(Application.applicant)).where(
        Application.project_id == project.id, Application.status == "accepted"
    ).order_by(Application.created_at, Application.id)).all()
    members.extend({"id": app.applicant.id, "full_name": app.applicant.full_name, "is_creator": False, "role": app.role} for app in accepted)
    return {**data, "members": members}


def list_projects(db: Session, q: str = "", category: str = "", open_only: bool = False, owner_id: int | None = None) -> list[dict]:
    stmt = select(Project).options(selectinload(Project.owner)).order_by(Project.created_at.desc(), Project.id.desc()).limit(100)
    if q.strip():
        # autoescape: "%" and "_" typed by the user are literal text, not SQL wildcards.
        term = q.strip()
        stmt = stmt.where(or_(*(column.icontains(term, autoescape=True)
                                for column in (Project.title, Project.description, Project.skills_required))))
    if category:
        stmt = stmt.where(Project.category == category)
    if open_only:
        accepted = (select(func.count(Application.id))
                    .where(Application.project_id == Project.id, Application.status == "accepted")
                    .correlate(Project).scalar_subquery())
        stmt = stmt.where(Project.is_open.is_(True), Project.team_size > 1 + accepted)
    if owner_id is not None:
        stmt = stmt.where(Project.owner_id == owner_id)
    return [project_out(db, p) for p in db.scalars(stmt).all()]


def create_project(db: Session, data: ProjectCreate, user: User) -> dict:
    validate_roles(data.roles, data.team_size)
    project = Project(**data.model_dump(), owner_id=user.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project_out(db, project)


def update_project(db: Session, project_id: int, data: ProjectUpdate, user: User) -> dict:
    project = require_project(db, project_id, lock=True)
    require_owner(project, user)
    changes = data.model_dump(exclude_unset=True)
    if "team_size" in changes and changes["team_size"] < 1 + accepted_count(db, project_id):
        raise HTTPException(409, "Team size cannot be below current accepted members")
    size = changes.get("team_size", project.team_size)
    role_text = changes.get("roles", project.roles)
    validate_roles(role_text, size)
    proposed_roles = set(role_names(role_text))
    active = db.scalars(select(Application).where(
        Application.project_id == project_id,
        Application.status.in_(("pending", "accepted")),
    )).all()
    if proposed_roles != set(role_names(project.roles)):
        if any(a.role and a.role not in proposed_roles for a in active):
            raise HTTPException(409, "Keep roles with pending applications or accepted members")
        if proposed_roles and any(not a.role and a.status == "pending" for a in active):
            raise HTTPException(409, "Resolve pending applications without a role before adding positions")
    general_members = sum(a.status == "accepted" and not a.role for a in active)
    if len(proposed_roles) + general_members > size - 1:
        raise HTTPException(409, "Not enough team seats for these roles and existing members")
    for name, value in changes.items():
        setattr(project, name, value)
    db.commit()
    db.refresh(project)
    return project_out(db, project)


def delete_project(db: Session, project_id: int, user: User) -> None:
    project = require_project(db, project_id, lock=True)
    require_owner(project, user)
    # Remove dependent records in the same transaction, even on SQLite.
    db.execute(delete(Application).where(Application.project_id == project_id))
    db.execute(delete(SavedProject).where(SavedProject.project_id == project_id))
    db.delete(project)
    db.commit()

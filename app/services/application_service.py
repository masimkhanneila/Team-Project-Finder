"""Applications and capacity-safe decisions."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from app.models import Application, Project, User
from .project_service import accepted_count, require_owner, require_project, open_roles, role_names


def application_out(app: Application) -> dict:
    return {
        "id": app.id, "project_id": app.project_id,
        "project_title": app.project.title, "applicant_id": app.applicant_id,
        "applicant_name": app.applicant.full_name, "message": app.message,
        "status": app.status, "role": app.role, "invited": app.invited, "created_at": app.created_at,
    }


def apply(db: Session, project_id: int, message: str, user: User, role: str = "", invited: bool = False, target: User | None = None) -> dict:
    # Lock the project row to synchronize with acceptance and size changes.
    project = require_project(db, project_id, lock=True)
    if invited:
        require_owner(project, user)
        if target is None or not target.available:
            raise HTTPException(409, "Student is not available")
        user = target
    if project.owner_id == user.id:
        raise HTTPException(409, "You cannot apply to your own project")
    if not project.is_open:
        raise HTTPException(409, "Applications are closed")
    if 1 + accepted_count(db, project.id) >= project.team_size:
        raise HTTPException(409, "This team is already full")
    role = role.strip().casefold()
    if (role_names(project.roles) and role not in open_roles(db, project)) or (role and not role_names(project.roles)):
        raise HTTPException(409, "Select an available role")
    existing = db.scalar(select(Application.id).where(
        Application.project_id == project_id, Application.applicant_id == user.id
    ))
    if existing:
        raise HTTPException(409, "You already applied to this project")
    app = Application(project_id=project_id, applicant_id=user.id, message=message.strip(), role=role, invited=invited)
    db.add(app)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "You already applied to this project") from None
    db.refresh(app)
    return application_out(app)


def list_for_project(db: Session, project_id: int, user: User) -> list[dict]:
    project = require_project(db, project_id)
    require_owner(project, user)
    items = db.scalars(select(Application).options(
        selectinload(Application.applicant), selectinload(Application.project)
    ).where(Application.project_id == project_id).order_by(Application.created_at.desc(), Application.id.desc())).all()
    return [application_out(a) for a in items]


def list_mine(db: Session, user: User) -> list[dict]:
    items = db.scalars(select(Application).options(
        selectinload(Application.applicant), selectinload(Application.project)
    ).where(Application.applicant_id == user.id).order_by(Application.created_at.desc(), Application.id.desc())).all()
    return [application_out(a) for a in items]


def decide(db: Session, project_id: int, application_id: int, decision: str, user: User) -> dict:
    # PostgreSQL SELECT FOR UPDATE serializes both owners' capacity-dependent changes.
    project = require_project(db, project_id, lock=True)
    app = db.scalar(select(Application).where(
        Application.id == application_id, Application.project_id == project_id
    ).with_for_update())
    if app is None:
        raise HTTPException(404, "Application not found")
    if app.invited:
        if app.applicant_id != user.id:
            raise HTTPException(403, "Only the invited student can decide")
    else:
        require_owner(project, user)
    if app.status != "pending":
        raise HTTPException(409, "Only pending applications can be decided")
    if decision == "accepted":
        if not project.is_open:
            raise HTTPException(409, "Reopen the project before accepting applicants")
        if 1 + accepted_count(db, project_id) >= project.team_size:
            raise HTTPException(409, "Cannot accept: team capacity reached")
        if app.role and app.role not in open_roles(db, project):
            raise HTTPException(409, "This role is already filled")
    app.status = decision
    db.commit()
    db.refresh(app)
    return application_out(app)


def withdraw(db: Session, application_id: int, user: User) -> None:
    app = db.scalar(select(Application).where(Application.id == application_id).with_for_update())
    if not app:
        raise HTTPException(404, "Application not found")
    if app.applicant_id != user.id:
        raise HTTPException(403, "You can withdraw only your own application")
    if app.status != "pending":
        raise HTTPException(409, "Only pending applications can be withdrawn")
    db.delete(app)
    db.commit()

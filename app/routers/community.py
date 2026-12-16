"""Profiles, invitations, saved projects and recommendations."""
from fastapi import APIRouter, Depends, HTTPException, Response, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Project, Application, SavedProject
from app.security import current_user
from app.services import application_service, project_service
from app.schemas.application import ApplyIn
from app.schemas.auth import UserOut
from app.schemas.project import ProjectOut

router = APIRouter(prefix="/api", tags=["Community"])

class ProfileIn(BaseModel):
    skills: str = Field(default="", max_length=250)
    bio: str = Field(default="", max_length=500)
    preferred_role: str = Field(default="", max_length=80)
    available: bool = False

class PublicProfile(ProfileIn):
    id: int
    full_name: str
    model_config = {"from_attributes": True}

class InviteIn(ApplyIn):
    student_id: int = Field(gt=0)

@router.patch("/profile", response_model=UserOut)
def update_profile(data: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for key, value in data.model_dump().items():
        setattr(user, key, value.strip() if isinstance(value, str) else value)
    db.commit()
    return user

@router.get("/students", response_model=list[PublicProfile])
def students(q: str = Query(default="", max_length=120), user: User = Depends(current_user), db: Session = Depends(get_db)):
    stmt = select(User).where(User.available.is_(True), User.id != user.id)
    if q.strip():
        # autoescape: "%" and "_" typed by the user are literal text, not SQL wildcards.
        term = q.strip()
        stmt = stmt.where(or_(*(column.icontains(term, autoescape=True)
                                for column in (User.full_name, User.skills, User.preferred_role))))
    return db.scalars(stmt.order_by(User.full_name).limit(100)).all()

@router.post("/projects/{project_id}/invite", status_code=201)
def invite(project_id: int, data: InviteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return application_service.apply(db, project_id, data.message, user, data.role, True, db.get(User, data.student_id))

@router.get("/saved", response_model=list[ProjectOut])
def saved(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Project).join(SavedProject).where(SavedProject.user_id == user.id)).all()
    return [project_service.project_out(db, p) for p in rows]

@router.put("/saved/{project_id}", status_code=204)
def save(project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    project_service.require_project(db, project_id)
    if not db.get(SavedProject, (user.id, project_id)):
        db.add(SavedProject(user_id=user.id, project_id=project_id))
        try: db.commit()
        except IntegrityError: db.rollback()
    return Response(status_code=204)

@router.delete("/saved/{project_id}", status_code=204)
def unsave(project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(SavedProject, (user.id, project_id))
    if row:
        db.delete(row)
        db.commit()
    return Response(status_code=204)

@router.get("/teams", response_model=list[ProjectOut])
def teams(user: User = Depends(current_user), db: Session = Depends(get_db)):
    joined = select(Application.project_id).where(Application.applicant_id == user.id, Application.status == "accepted")
    rows = db.scalars(select(Project).where(or_(Project.owner_id == user.id, Project.id.in_(joined)))).all()
    return [project_service.project_out(db, p) for p in rows]

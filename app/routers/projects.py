from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas.project import ProjectCreate, ProjectDetailOut, ProjectOut, ProjectUpdate, TeamMemberOut
from app.security import current_user
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.get("", response_model=list[ProjectOut])
def browse(q: str = Query(default="", max_length=120), category: str = "", open_only: bool = False, db: Session = Depends(get_db)):
    return project_service.list_projects(db, q, category, open_only)


@router.get("/mine", response_model=list[ProjectOut])
def mine(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return project_service.list_projects(db, owner_id=user.id)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create(data: ProjectCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return project_service.create_project(db, data, user)


@router.get("/{project_id}", response_model=ProjectDetailOut)
def detail(project_id: int, db: Session = Depends(get_db)):
    return project_service.detail_out(db, project_service.require_project(db, project_id))


@router.get("/{project_id}/members", response_model=list[TeamMemberOut])
def members(project_id: int, db: Session = Depends(get_db)):
    return project_service.detail_out(db, project_service.require_project(db, project_id))["members"]


@router.patch("/{project_id}", response_model=ProjectOut)
def update(project_id: int, data: ProjectUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return project_service.update_project(db, project_id, data, user)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    project_service.delete_project(db, project_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas.application import ApplicationOut, ApplyIn, DecisionIn
from app.security import current_user
from app.services import application_service

router = APIRouter(tags=["Applications"])


@router.post("/api/projects/{project_id}/apply", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def apply(project_id: int, data: ApplyIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return application_service.apply(db, project_id, data.message, user, data.role)


@router.get("/api/projects/{project_id}/applications", response_model=list[ApplicationOut])
def project_applications(project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return application_service.list_for_project(db, project_id, user)


@router.patch("/api/projects/{project_id}/applications/{application_id}", response_model=ApplicationOut)
def decide(project_id: int, application_id: int, data: DecisionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return application_service.decide(db, project_id, application_id, data.status, user)


@router.get("/api/applications/mine", response_model=list[ApplicationOut])
def mine(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return application_service.list_mine(db, user)


@router.delete("/api/applications/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def withdraw(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application_service.withdraw(db, application_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

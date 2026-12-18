from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.tables import User
from app.schemas.auth import RoleChangeRequest, UserResponse
from app.security import require_roles


router = APIRouter(prefix="/users", tags=["users"])
admin_only = require_roles("Admin")
management_roles = require_roles("Admin", "Maintenance Manager")


@router.get("", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only),
) -> list[User]:
    return list(db.scalars(select(User).order_by(User.created_at, User.email)).all())


@router.get("/technicians", response_model=list[UserResponse])
def list_technicians(
    db: Session = Depends(get_db),
    current_user: User = Depends(management_roles),
) -> list[User]:
    query = (
        select(User)
        .where(User.role == "Technician", User.is_active.is_(True))
        .order_by(User.full_name, User.email)
    )
    return list(db.scalars(query).all())


@router.patch("/{user_id}/role", response_model=UserResponse)
def change_role(
    user_id: str,
    payload: RoleChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only),
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.role = payload.role
    db.commit()
    db.refresh(user)
    return user

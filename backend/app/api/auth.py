from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    COOKIE_NAME,
    create_session_token,
    get_current_user,
    hash_password,
    log_audit,
    verify_password,
)
from app.models.entities import Business, User

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    preferred_language: str = Field(default="en", pattern="^(en|ta|hi)$")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def _user_response(user: User, db: Session) -> dict:
    biz = db.query(Business).filter(Business.owner_id == user.id).first()
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "preferred_language": user.preferred_language,
        "business_id": biz.id if biz else None,
        "business_name": biz.name if biz else None,
        "onboarding_completed": biz.onboarding_completed if biz else False,
    }


def _set_cookie(response: Response, token: str):
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=72 * 3600,
        path="/",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == req.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=req.email.lower(),
        password_hash=hash_password(req.password),
        full_name=req.full_name.strip(),
        role="MSME_OWNER",  # Never allow self-assigning ADMIN
        preferred_language=req.preferred_language,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_session_token(user.id, user.role)
    _set_cookie(response, token)
    log_audit(db, "user_registered", user_id=user.id, details={"email": user.email})
    return _user_response(user, db)


@router.post("/login")
def login(req: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email.lower()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

    token = create_session_token(user.id, user.role)
    _set_cookie(response, token)
    log_audit(db, "user_login", user_id=user.id)
    return _user_response(user, db)


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"status": "logged_out"}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _user_response(user, db)


@router.patch("/language")
def update_language(
    preferred_language: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if preferred_language not in ("en", "ta", "hi"):
        raise HTTPException(status_code=400, detail="Unsupported language")
    user.preferred_language = preferred_language
    db.commit()
    return {"preferred_language": user.preferred_language}

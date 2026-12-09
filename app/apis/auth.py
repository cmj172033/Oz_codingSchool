"""[B · cmj172033] 회원가입 · 로그인

- POST /api/v1/users/signup  (REQ-USER-001) JSON body, 가입 직후 권한은 Role.PENDING
- POST /api/v1/users/login   (REQ-USER-002) form 데이터 username(=이메일), password
                                            # -> access_token(body) + refresh_token(HttpOnly 쿠키)
"""
from fastapi import APIRouter, Depends, HTTPException, Response

from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    PASSWORD_POLICY_MESSAGE,
    create_access_token,
    create_refresh_token,
    hash_password,
    is_valid_password,
    set_refresh_token_cookie,
    verify_password,
)
from app.models.enums import Role
from app.schemas.user import UserResponse

from app.core.db.databases import async_get_db
from app.models.user import User
from app.schemas.auth import SignupRequest, TokenResponse


router = APIRouter(prefix="/api/v1/users", tags=["users"])

# [8일차] 5일차 명세서(1-3)의 409 문구
DUPLICATE_EMAIL_MESSAGE = "이미 가입된 이메일입니다."
DUPLICATE_PHONE_MESSAGE = "이미 등록된 휴대폰 번호입니다."

# 회원가입
@router.post("/signup", response_model=UserResponse, status_code=201)
async def signup(data: SignupRequest, db: AsyncSession = Depends(async_get_db)):
    # 여기에 위 두 덩어리를 넣기    
    result = await db.execute(select(User).where(User.email == data.email))
    existing_email = result.scalar_one_or_none()

    result2 = await db.execute(select(User).where(User.phone_number == data.phone_number))
    
    existing_phone = result2.scalar_one_or_none()

    # 이메일, 핸드폰 번호 중복인 경우 가입 못하게 막아놓음
    if existing_email is not None:
        raise HTTPException(status_code=409, detail=DUPLICATE_EMAIL_MESSAGE)

    if existing_phone is not None:
            raise HTTPException(status_code=409, detail=DUPLICATE_PHONE_MESSAGE)

    # [8일차] 비밀번호 규칙: 비밀번호 변경(me.py)과 같은 함수를 쓴다. (공백 금지 포함)
    if not is_valid_password(data.password):
        raise HTTPException(status_code=400, detail=PASSWORD_POLICY_MESSAGE)

    new_user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        name=data.name,
        phone_number=data.phone_number,
        gender=data.gender,
        department=data.department,
        role=Role.PENDING,
    )
    db.add(new_user)
    # [8일차] 중복 확인과 저장 사이에 같은 값이 먼저 저장되면(동시 가입) 500 대신 409 로 응답한다.
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        detail = DUPLICATE_PHONE_MESSAGE if "phone_number" in str(exc.orig) else DUPLICATE_EMAIL_MESSAGE
        raise HTTPException(status_code=409, detail=detail) from exc
    await db.refresh(new_user)
    return new_user

# 로그인
@router.post("/login", response_model=TokenResponse)
async def login(
    response: Response,
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(async_get_db),
):
    result = await db.execute(select(User).where(User.email == form.username))
    user = result.scalar_one_or_none()

    if user is None or user.hashed_password is None or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="이메일 또는 비밀번호가 일치하지 않습니다.")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="비활성화된 사용자입니다.")

    set_refresh_token_cookie(response, create_refresh_token(user.id, user.token_version))
    return TokenResponse(access_token=create_access_token(user.id, user.token_version))
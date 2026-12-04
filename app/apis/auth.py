"""[B · cmj172033] 회원가입 · 로그인

- POST /api/v1/users/signup  (REQ-USER-001) JSON body, 가입 직후 권한은 Role.PENDING
- POST /api/v1/users/login   (REQ-USER-002) form 데이터 username(=이메일), password
                                            # -> access_token(body) + refresh_token(HttpOnly 쿠키)
"""
from fastapi import APIRouter, Depends, HTTPException, Response

from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    set_refresh_token_cookie,
    verify_password,
)
from app.models.enums import Role
from app.schemas.user import UserResponse

from app.core.db.databases import async_get_db
from app.models.user import User
from app.schemas.auth import SignupRequest, TokenResponse


router = APIRouter(prefix="/api/v1/users", tags=["users"])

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
        raise HTTPException(status_code=409, detail="해당 이메일은 이미 가입되어있습니다.")

    if existing_phone is not None:
            raise HTTPException(status_code=409, detail="해당 번호는 이미 가입되어있습니다.")

    # 비밀번호 규칙 
    if len(data.password) < 8:
        raise HTTPException(status_code=400, detail="비밀번호는 8자 이상이어야 합니다.")

    # 소문자 규칙
    if not any(c.islower() for c in data.password):
        raise HTTPException(status_code=400, detail="비밀번호에 소문자가 1개 이상 있어야 합니다.")

    # 대문자 규칙
    if not any(c.isupper() for c in data.password):
        raise HTTPException(status_code=400, detail="비밀번호에 대문자가 1개 이상 있어야 합니다.")
    
    # 숫자 규칙
    if not any(c.isdigit() for c in data.password):
        raise HTTPException(status_code=400, detail="비밀번호에 숫자가 1개 이상 있어야 합니다.")

    # 특수문자 규칙
    if not any(not c.isalnum() for c in data.password):
        raise HTTPException(status_code=400, detail="비밀번호에 특수문자가 1개 이상 있어야 합니다.")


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
    await db.commit()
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
        raise HTTPException(status_code=401, detail="이메일 또는 비밀번호가 올바르지 않습니다.")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="비활성화된 계정입니다.")

    set_refresh_token_cookie(response, create_refresh_token(user.id))
    return TokenResponse(access_token=create_access_token(user.id))
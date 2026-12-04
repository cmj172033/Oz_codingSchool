"""API 에서 공통으로 쓰는 의존성 (공통 기반)

사용 예)
    from app.core.dependencies import DbSession, CurrentUser, AdminUser

    @router.get("/me")
    async def get_me(current_user: CurrentUser): ...          # 로그인 필요 (C)

    @router.get("/users")
    async def list_users(admin: AdminUser, db: DbSession): ... # 관리자만 (D)
"""
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.databases import async_get_db
from app.core.security import ACCESS_TOKEN_TYPE, decode_token_claims, is_token_issued_before_signup
from app.models.enums import Role
from app.models.user import User

# 로그인 API 가 form(username, password)을 받으므로 Swagger 의 Authorize 버튼으로 바로 로그인할 수 있다.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/users/login")

DbSession = Annotated[AsyncSession, Depends(async_get_db)]


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    """Authorization: Bearer <access_token> 으로 현재 로그인한 사용자를 찾는다.

    - 토큰이 없거나 잘못됐거나 만료됨 -> 401 (프론트엔드가 401 을 받으면 /users/refresh 로 재발급을 시도함)
    - 토큰이 회원 가입 전에 발급됨(탈퇴 회원의 id 재사용) -> 401
    - 비활성화된 계정 -> 403
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        claims = decode_token_claims(token, ACCESS_TOKEN_TYPE)
    except jwt.InvalidTokenError:
        raise credentials_exception

    user = await db.get(User, claims.user_id)
    if user is None:
        raise credentials_exception
    if is_token_issued_before_signup(claims.issued_at, user.created_at):
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="비활성화된 사용자입니다.",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_admin(current_user: CurrentUser) -> User:
    """관리자(admin) 권한이 없으면 403"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="관리자 권한이 필요합니다.",
        )
    return current_user


AdminUser = Annotated[User, Depends(require_admin)]

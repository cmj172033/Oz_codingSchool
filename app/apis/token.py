"""[A · roberthoh-hub] 토큰 재발급 · 로그아웃

- POST /api/v1/users/refresh  (NFR-USER-001) 리프레시 토큰 쿠키 검증 -> 새 access_token 발급
- POST /api/v1/users/logout   (REQ-USER-003) 리프레시 토큰 쿠키 삭제
"""
from typing import Annotated

import jwt
from fastapi import APIRouter, Cookie, HTTPException, Response, status
from pydantic import BaseModel

from app.core.dependencies import DbSession
from app.core.security import (
    REFRESH_TOKEN_COOKIE_NAME,
    REFRESH_TOKEN_TYPE,
    create_access_token,
    decode_token_claims,
    delete_refresh_token_cookie,
    is_token_issued_before_signup,
)
from app.models.user import User

router = APIRouter(prefix="/api/v1/users", tags=["users"])


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MessageResponse(BaseModel):
    detail: str


@router.post(
    "/refresh",
    response_model=AccessTokenResponse,
    summary="액세스 토큰 재발급 (NFR-USER-001)",
)
async def refresh_access_token(
    db: DbSession,
    refresh_token: Annotated[str | None, Cookie(alias=REFRESH_TOKEN_COOKIE_NAME)] = None,
):
    """HttpOnly 쿠키의 리프레시 토큰을 검증해 새 액세스 토큰을 발급한다.

    쿠키가 없거나, 만료·위조됐거나, 회원이 없거나 비활성이거나,
    회원 가입 전에 발급된 토큰(탈퇴 회원의 id 재사용)이면 401 -> 프론트엔드가 재로그인을 유도한다.
    """
    relogin_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="로그인이 만료되었습니다. 다시 로그인해 주세요.",
    )
    if not refresh_token:
        raise relogin_exception

    try:
        claims = decode_token_claims(refresh_token, REFRESH_TOKEN_TYPE)
    except jwt.InvalidTokenError:
        raise relogin_exception

    user = await db.get(User, claims.user_id)
    if user is None or not user.is_active:
        raise relogin_exception
    if is_token_issued_before_signup(claims.issued_at, user.created_at):
        raise relogin_exception

    return AccessTokenResponse(access_token=create_access_token(user.id))


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="로그아웃 (REQ-USER-003)",
)
async def logout(response: Response):
    """리프레시 토큰 쿠키를 삭제한다.

    액세스 토큰을 검사하지 않는다. 회원 탈퇴 직후나 토큰이 만료된 뒤에도 로그아웃이 항상 성공해야
    프론트엔드의 '401 -> 재발급 실패 -> 로그아웃' 반복이 생기지 않는다.
    """
    delete_refresh_token_cookie(response)
    return MessageResponse(detail="로그아웃되었습니다.")
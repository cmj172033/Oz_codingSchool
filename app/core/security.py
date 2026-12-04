"""비밀번호 해싱과 JWT 토큰 생성·검증 (공통 기반)

모든 조원이 가져다 쓰는 함수 모음입니다. 수정이 필요하면 A(roberthoh-hub)에게 요청해 주세요.
- B(auth.py) : hash_password, verify_password, create_access_token, create_refresh_token, set_refresh_token_cookie
- A(token.py): decode_token, create_access_token, delete_refresh_token_cookie, REFRESH_TOKEN_COOKIE_NAME
- C(me.py)   : hash_password, verify_password, delete_refresh_token_cookie (탈퇴 시)
"""
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Response
from pwdlib import PasswordHash

from app.core.config import settings

ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"
REFRESH_TOKEN_COOKIE_NAME = "refresh_token"
REFRESH_TOKEN_COOKIE_PATH = "/api/v1/users"  # 리프레시 토큰은 /api/v1/users/* 요청에만 실려 간다

# Argon2 기반 권장 해시 설정
_password_hash = PasswordHash.recommended()


# --- 비밀번호 ---
def hash_password(password: str) -> str:
    """평문 비밀번호 -> 해시 문자열 (DB 에는 이 값만 저장)"""
    return _password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """입력한 평문 비밀번호가 저장된 해시와 일치하는지 확인"""
    return _password_hash.verify(plain_password, hashed_password)


# --- JWT ---
def _create_token(user_id: int, token_type: str, expires_delta: timedelta) -> str:
    # payload 에는 최소 식별 정보인 user_id(sub)만 담는다. (NFR-USER-001)
    # type 은 액세스/리프레시 토큰을 구분하기 위한 값, exp 는 만료 시각이다.
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "exp": datetime.now(UTC) + expires_delta,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: int) -> str:
    return _create_token(
        user_id, ACCESS_TOKEN_TYPE, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )


def create_refresh_token(user_id: int) -> str:
    return _create_token(
        user_id, REFRESH_TOKEN_TYPE, timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )


def decode_token(token: str, expected_type: str) -> int:
    """토큰을 검증하고 user_id 를 돌려준다.

    만료됐거나, 위조됐거나, 종류(access/refresh)가 다르면 jwt.InvalidTokenError 를 발생시킨다.
    """
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError("토큰 종류가 올바르지 않습니다.")
    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise jwt.InvalidTokenError("토큰에 사용자 정보가 없습니다.") from exc


# --- 리프레시 토큰 쿠키 (HttpOnly) ---
def set_refresh_token_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        httponly=True,  # 자바스크립트에서 읽을 수 없게
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path=REFRESH_TOKEN_COOKIE_PATH,
    )


def delete_refresh_token_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path=REFRESH_TOKEN_COOKIE_PATH,
    )

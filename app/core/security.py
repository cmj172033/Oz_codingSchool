"""비밀번호 해싱과 JWT 토큰 생성·검증 (공통 기반)

모든 조원이 가져다 쓰는 함수 모음입니다. 수정이 필요하면 A(roberthoh-hub)에게 요청해 주세요.
- B(auth.py) : hash_password, verify_password, create_access_token, create_refresh_token, set_refresh_token_cookie
- A(token.py): decode_token_claims, is_token_issued_before_signup, create_access_token,
               delete_refresh_token_cookie, REFRESH_TOKEN_COOKIE_NAME
- 공통 인증(dependencies.py): decode_token_claims, is_token_issued_before_signup
- C(me.py)   : hash_password, verify_password, delete_refresh_token_cookie (탈퇴 시)
"""
import string
from dataclasses import dataclass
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

PASSWORD_POLICY_MESSAGE = "비밀번호는 대소문자, 특수문자, 숫자를 각 1개씩 포함한 8자리 이상이어야 합니다."


# --- 비밀번호 ---
def hash_password(password: str) -> str:
    """평문 비밀번호 -> 해시 문자열 (DB 에는 이 값만 저장)"""
    return _password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """입력한 평문 비밀번호가 저장된 해시와 일치하는지 확인"""
    return _password_hash.verify(plain_password, hashed_password)


def is_valid_password(password: str) -> bool:
    """[8일차] 비밀번호 규칙. 회원가입(auth.py)과 비밀번호 변경(me.py)이 함께 쓴다.

    8자 이상, 대문자·소문자·숫자·특수문자(string.punctuation) 각 1개 이상, 공백은 허용하지 않는다.
    """
    return (
        len(password) >= 8
        and not any(c.isspace() for c in password)
        and any(c.isupper() for c in password)
        and any(c.islower() for c in password)
        and any(c.isdigit() for c in password)
        and any(c in string.punctuation for c in password)
    )


# --- JWT ---
@dataclass(frozen=True)
class TokenClaims:
    """검증을 통과한 토큰에서 꺼낸 값"""

    user_id: int
    issued_at: datetime  # 토큰 발급 시각 (UTC)
    token_version: int   # [8일차] 발급 당시 users.token_version (DB 값과 다르면 무효)


def _create_token(user_id: int, token_version: int, token_type: str, expires_delta: timedelta) -> str:
    # 사용자 정보는 최소 식별 정보인 user_id(sub)만 담는다. (NFR-USER-001)
    # 나머지는 토큰 자체에 대한 정보다: type(액세스/리프레시 구분), iat(발급 시각), exp(만료 시각),
    # ver([8일차] 발급 당시 users.token_version. 로그아웃·비밀번호 변경 후에는 DB 값과 달라져 거절된다).
    # iat 는 탈퇴 회원의 id 가 새 회원에게 재사용될 때 옛 토큰을 거르기 위해 쓴다. (is_token_issued_before_signup)
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "ver": token_version,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: int, token_version: int) -> str:
    return _create_token(
        user_id, token_version, ACCESS_TOKEN_TYPE, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )


def create_refresh_token(user_id: int, token_version: int) -> str:
    return _create_token(
        user_id, token_version, REFRESH_TOKEN_TYPE, timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )


def decode_token_claims(token: str, expected_type: str) -> TokenClaims:
    """토큰을 검증하고 user_id 와 발급 시각(iat)을 돌려준다.

    만료됐거나, 위조됐거나, 종류(access/refresh)가 다르거나, sub·iat·exp·ver 가 없으면
    jwt.InvalidTokenError 를 발생시킨다. (iat·ver 를 넣기 전에 발급된 옛 토큰도 거부 -> 다시 로그인)
    """
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp", "ver"]},
    )
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError("토큰 종류가 올바르지 않습니다.")
    try:
        user_id = int(payload["sub"])
        issued_at = datetime.fromtimestamp(payload["iat"], UTC)
        token_version = payload["ver"]
        if type(token_version) is not int:
            raise TypeError("ver 는 정수여야 합니다.")
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        raise jwt.InvalidTokenError("토큰 정보가 올바르지 않습니다.") from exc
    return TokenClaims(user_id=user_id, issued_at=issued_at, token_version=token_version)


def decode_token(token: str, expected_type: str) -> int:
    """토큰을 검증하고 user_id 만 돌려준다. (기존 코드 호환용, 내부적으로 decode_token_claims 사용)"""
    return decode_token_claims(token, expected_type).user_id


def is_token_issued_before_signup(issued_at: datetime, user_created_at: datetime) -> bool:
    """토큰이 회원 가입 시각보다 먼저 발급됐는지 확인한다. True 면 그 회원의 토큰이 아니다.

    SQLite 는 가장 큰 id 의 회원이 삭제되면 다음 가입자에게 같은 id 를 다시 준다.
    탈퇴 회원이 갖고 있던 토큰은 새 회원의 가입 시각보다 먼저 발급됐으므로 여기서 걸러진다.
    created_at 은 DB 가 UTC 로 저장한 값(timezone 정보 없음)이라 UTC 로 맞춰 비교한다.
    두 값 모두 초 단위라, 가입한 같은 초에 로그인한 토큰은 통과한다.
    """
    if user_created_at.tzinfo is None:
        user_created_at = user_created_at.replace(tzinfo=UTC)
    return issued_at < user_created_at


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

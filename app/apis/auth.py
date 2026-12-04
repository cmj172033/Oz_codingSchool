"""[B · cmj172033] 회원가입 · 로그인

- POST /api/v1/users/signup  (REQ-USER-001) JSON body, 가입 직후 권한은 Role.PENDING
- POST /api/v1/users/login   (REQ-USER-002) form 데이터 username(=이메일), password
                                             -> access_token(body) + refresh_token(HttpOnly 쿠키)
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/users", tags=["users"])

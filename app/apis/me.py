"""[C · vancouver1126] 마이페이지 · 회원 탈퇴

- GET    /api/v1/users/me           (REQ-USER-006) 내 정보 조회
- PATCH  /api/v1/users/me           (REQ-USER-007) 부서, 휴대폰 번호만 부분 수정
- PATCH  /api/v1/users/me/password  (REQ-USER-008) body: current_password, new_password
- DELETE /api/v1/users/me           (REQ-USER-009) 회원 탈퇴
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/users", tags=["users"])

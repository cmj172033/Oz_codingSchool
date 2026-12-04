"""[D · Chae-Eun Seo] 관리자 회원 관리 (Admin 전용)

- GET   /api/v1/admin/users?query=&department=  (REQ-USER-004) 이메일·이름 검색, 부서 필터
- PATCH /api/v1/admin/users/role                (REQ-USER-005) body: user_id, new_role
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

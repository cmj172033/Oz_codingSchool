"""[D · Chae-Eun Seo] 관리자 API 요청 스키마 (REQ-USER-004, REQ-USER-005)"""
from pydantic import BaseModel, Field

from app.models.enums import Department, Role


class AdminUserFilter(BaseModel):
    """회원 목록 조회 필터 (Query Parameter)"""

    query: str | None = Field(default=None, description="이메일 또는 이름 검색어")
    department: Department | None = Field(
        default=None,
        description="부서 필터 (developer, medical team, researcher)",
    )


class RoleUpdateRequest(BaseModel):
    """회원 권한 변경 요청 (Request Body)"""

    user_id: int = Field(..., description="권한을 변경할 대상 회원의 고유 ID")
    new_role: Role = Field(..., description="변경할 권한 (pending, staff, admin)")
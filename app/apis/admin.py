"""[D · Chae-Eun Seo] 관리자 회원 관리 (Admin 전용)

- GET   /api/v1/admin/users?query=&department=  (REQ-USER-004) 이메일·이름 검색, 부서 필터
- PATCH /api/v1/admin/users/role                (REQ-USER-005) body: user_id, new_role
"""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from app.core.dependencies import AdminUser, DbSession
from app.models.user import User
from app.schemas.admin import AdminUserFilter, RoleUpdateRequest
from app.schemas.user import UserResponse

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.get(
    "/users",
    response_model=list[UserResponse],
    summary="회원 목록 조회 (REQ-USER-004)",
)
async def get_users(
    filters: Annotated[AdminUserFilter, Query()],
    admin: AdminUser,
    db: DbSession,
):
    """관리자(Admin) 권한으로 전체 회원 목록을 조회한다. (이메일·이름 검색 및 부서 필터 지원)"""
    stmt = select(User).order_by(User.id.asc())

    if filters.query and filters.query.strip():
        keyword = f"%{filters.query.strip()}%"
        stmt = stmt.where(
            or_(
                User.email.ilike(keyword),
                User.name.ilike(keyword),
            )
        )

    if filters.department is not None:
        stmt = stmt.where(User.department == filters.department)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.patch(
    "/users/role",
    response_model=UserResponse,
    summary="회원 권한 변경 (REQ-USER-005)",
)
async def update_user_role(
    body: RoleUpdateRequest,
    admin: AdminUser,
    db: DbSession,
):
    """관리자(Admin) 권한으로 특정 회원의 권한(pending, staff, admin)을 변경한다."""
    if body.user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="자기 자신의 권한은 변경할 수 없습니다.",
        )

    target_user = await db.get(User, body.user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="해당 사용자를 찾을 수 없습니다.",
        )

    target_user.role = body.new_role
    await db.commit()
    await db.refresh(target_user)
    return target_user
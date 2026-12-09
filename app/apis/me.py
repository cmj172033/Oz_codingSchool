"""[C · vancouver1126] 마이페이지 · 회원 탈퇴

- GET    /api/v1/users/me           (REQ-USER-006)
- PATCH  /api/v1/users/me           (REQ-USER-007)
- PATCH  /api/v1/users/me/password  (REQ-USER-008)
- DELETE /api/v1/users/me           (REQ-USER-009)
"""

from fastapi import APIRouter, HTTPException, Response, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.dependencies import CurrentUser, DbSession
from app.core.security import (
    PASSWORD_POLICY_MESSAGE,
    delete_refresh_token_cookie,
    hash_password,
    is_valid_password,
    verify_password,
)
from app.models.user import User
from app.schemas.me import (
    PasswordChangeRequest,
    UserUpdateRequest,
)
from app.schemas.user import UserResponse


router = APIRouter(
    prefix="/api/v1/users",
    tags=["users"],
)


# ==================================================
# REQ-USER-006: 마이페이지 조회
# ==================================================

@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
async def get_me(current_user: CurrentUser):
    return current_user


# ==================================================
# REQ-USER-007: 회원 정보 수정
# ==================================================

@router.patch(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
async def update_me(
    request: UserUpdateRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    # 사용자가 실제 요청한 필드만 추출
    update_data = request.model_dump(exclude_unset=True)

    # 수정할 항목이 없는 경우
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="수정할 항목이 없습니다.",
        )

    # 전화번호 중복 확인
    if "phone_number" in update_data:
        result = await db.execute(
            select(User.id).where(
                User.phone_number == update_data["phone_number"],
                User.id != current_user.id,
            )
        )

        if result.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="이미 등록된 휴대폰 번호입니다.",
            )

    # 요청에 포함된 필드만 수정
    for field, value in update_data.items():
        setattr(current_user, field, value)

    try:
        await db.commit()

    except IntegrityError as exc:
        await db.rollback()

        # 동시 요청으로 전화번호 중복이 발생한 경우
        if "UNIQUE constraint failed: users.phone_number" in str(exc.orig):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="이미 등록된 휴대폰 번호입니다.",
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="회원 정보 수정 중 오류가 발생했습니다.",
        ) from exc

    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="회원 정보 수정 중 오류가 발생했습니다.",
        ) from exc

    await db.refresh(current_user)

    return current_user


# ==================================================
# REQ-USER-008: 비밀번호 변경
# ==================================================

@router.patch(
    "/me/password",
    status_code=status.HTTP_200_OK,
)
async def change_password(
    request: PasswordChangeRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    current_password = request.current_password.get_secret_value()
    new_password = request.new_password.get_secret_value()

    # 1. 기존 비밀번호 검증
    if not current_user.hashed_password or not await run_in_threadpool(
        verify_password,
        current_password,
        current_user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="현재 비밀번호가 일치하지 않습니다.",
        )

    # 2. 새 비밀번호 정책 검증
    # [8일차] 회원가입(auth.py)과 같은 규칙 함수를 쓴다. (app/core/security.py, 공백 금지 포함)
    if not is_valid_password(new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=PASSWORD_POLICY_MESSAGE,
        )

    # 3. 새 비밀번호 해싱
    current_user.hashed_password = await run_in_threadpool(
        hash_password,
        new_password,
    )
    # [8일차] 기존 토큰(다른 기기 포함)을 모두 무효로 만든다. 화면은 변경 후 다시 로그인하게 한다.
    current_user.token_version += 1

    # 4. DB 저장
    try:
        await db.commit()

    except SQLAlchemyError as exc:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="비밀번호 변경 중 오류가 발생했습니다.",
        ) from exc

    # 5. 변경 완료 응답
    return {"detail": "비밀번호가 변경되었습니다."}


# ==================================================
# REQ-USER-009: 회원 탈퇴
# ==================================================

@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def delete_me(
    current_user: CurrentUser,
    db: DbSession,
):
    # 회원 계정 Hard Delete
    # X-ray 영상은 보존하고 uploader_id만 NULL 처리
    # DB의 ON DELETE SET NULL 정책 사용

    try:
        await db.delete(current_user)
        await db.commit()

    except SQLAlchemyError as exc:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="회원 탈퇴 처리 중 오류가 발생했습니다.",
        ) from exc

    # 응답 본문 없이 204 반환
    response = Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )

    # 리프레시 토큰 쿠키 제거
    delete_refresh_token_cookie(response)

    return response

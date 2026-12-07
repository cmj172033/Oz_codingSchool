"""[6일차] 진료기록 API

담당자는 자기 함수의 본문(raise not_implemented(...) 줄)만 바꾸면 된다.

- POST /api/v1/medical-records                      (REQ-MDR-001) roberthoh-hub  진료기록 등록 (X-Ray 업로드)  MedicalUser
- GET  /api/v1/medical-records/{record_id}          (REQ-MDR-003) Chae-Eun Seo   진료기록 상세 조회           StaffUser
- GET  /api/v1/medical-records/{record_id}/analyses (범위 밖)                   임시 API: 웹 화면 테스트용 빈 배열

쓸 수 있는 공통 도구
- 권한        : app.core.dependencies       -> StaffUser, MedicalUser, DbSession
- 응답 스키마 : app.schemas.medical_record  -> MedicalRecordDetailResponse.from_record(record)
- 404 조회    : app.services.lookups        -> get_patient_or_404, get_record_or_404 (xray_images 함께 로드)
- 파일 저장   : app.services.xray_storage   -> save_xray_image(file) -> image_url, delete_xray_files([...])
"""
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.core.dependencies import DbSession, MedicalUser, StaffUser
from app.schemas.medical_record import MedicalRecordDetailResponse
from app.services.lookups import get_record_or_404

router = APIRouter(prefix="/api/v1/medical-records", tags=["medical-records"])


def not_implemented(owner: str) -> HTTPException:
    """구현 전 임시 응답 (501). 담당자가 본문을 채우면서 지운다."""
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"아직 구현되지 않은 API 입니다. (담당: {owner})",
    )


# ==================================================
# REQ-MDR-001: 진료기록 등록 (X-Ray 업로드) — roberthoh-hub
# ==================================================
@router.post(
    "",
    response_model=MedicalRecordDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="진료기록 등록 (REQ-MDR-001)",
)
async def create_medical_record(
    medical_user: MedicalUser,
    db: DbSession,
    # 프론트엔드(pages.js handleRecordCreate)가 보내는 FormData 이름 그대로
    patient_id: Annotated[int, Form(description="환자 고유 ID")],
    chart_number: Annotated[str, Form(min_length=1, max_length=50, description="진료 차트 번호")],
    symptoms: Annotated[str, Form(min_length=1, description="진료된 증상")],
    xray_image: Annotated[UploadFile, File(description="흉부 X-Ray 이미지 (jpg, jpeg, png)")],
):
    # TODO(roberthoh-hub): get_patient_or_404 -> chart_number 중복이면 409 -> image_url = await save_xray_image(xray_image)
    #          MedicalRecord + XrayImage(image_url, shooting_datetime=업로드 시각, uploader_id=medical_user.id)
    #          한 트랜잭션으로 저장 (IntegrityError 는 409, 실패 시 delete_xray_files([image_url]))
    #          return MedicalRecordDetailResponse.from_record(await get_record_or_404(db, record.id))
    raise not_implemented("roberthoh-hub")


# ==================================================
# REQ-MDR-003: 진료기록 상세 조회 — Chae-Eun Seo
# ==================================================
@router.get(
    "/{record_id}",
    response_model=MedicalRecordDetailResponse,
    summary="진료기록 상세 조회 (REQ-MDR-003)",
)
async def get_medical_record(record_id: int, staff_user: StaffUser, db: DbSession):
    record = await get_record_or_404(db, record_id)
    return MedicalRecordDetailResponse.from_record(record)


# ==================================================
# (범위 밖) AI 분석 결과 목록 — 임시
# ==================================================
@router.get(
    "/{record_id}/analyses",
    response_model=list[dict],
    summary="[임시] AI 분석 결과 목록 — 웹 화면 테스트용 빈 배열",
)
async def list_medical_record_analyses(record_id: int, staff_user: StaffUser):
    """진료기록 상세 화면(pages.js renderRecordDetail)이 이 API 도 호출하므로,
    없으면 화면이 열리지 않는다. AI 예측 과제(REQ-PRED) 전까지 빈 배열을 돌려준다."""
    return []
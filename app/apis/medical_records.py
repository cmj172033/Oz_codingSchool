"""[6일차] 진료기록 API

담당자는 자기 함수의 본문(raise not_implemented(...) 줄)만 바꾸면 된다.

- POST /api/v1/medical-records                      (REQ-MDR-001) roberthoh-hub  진료기록 등록 (X-Ray 업로드)  MedicalUser
- GET  /api/v1/medical-records/{record_id}          (REQ-MDR-003) Chae-Eun Seo   진료기록 상세 조회           StaffUser
- [7일차] POST /api/v1/medical-records/{record_id}/predict  (REQ-PRED-001) cmj172033    폐렴 예측 실행   StaffUser
- [7일차] GET  /api/v1/medical-records/{record_id}/analyses (REQ-PRED-002) Chae-Eun Seo 예측 결과 목록   StaffUser

쓸 수 있는 공통 도구
- 권한        : app.core.dependencies       -> StaffUser, MedicalUser, DbSession
- 응답 스키마 : app.schemas.medical_record  -> MedicalRecordDetailResponse.from_record(record)
- 404 조회    : app.services.lookups        -> get_patient_or_404, get_record_or_404 (xray_images 함께 로드)
- 파일 저장   : app.services.xray_storage   -> save_xray_image(file) -> image_url, delete_xray_files([...])
"""
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.dependencies import DbSession, MedicalUser, StaffUser
from app.models.medical_record import MedicalRecord
from app.models.xray_image import XrayImage
from app.schemas.ai_analysis_result import AiAnalysisResponse
from app.schemas.medical_record import MedicalRecordDetailResponse
from app.services import ai_analysis_service
from app.services.lookups import get_patient_or_404, get_record_or_404
from app.services.xray_storage import delete_xray_files, save_xray_image

DUPLICATE_CHART_MESSAGE = "이미 등록된 차트 번호입니다."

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
    # 1. 입력값 정리 (공백만 입력한 경우도 거절)
    chart_number = chart_number.strip()
    symptoms = symptoms.strip()
    if not chart_number or not symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="차트 번호와 증상을 입력해 주세요.",
        )

    # 2. 환자 존재 확인 (없으면 404)
    await get_patient_or_404(db, patient_id)

    # 3. 차트 번호 중복 확인 (409)
    duplicate = await db.scalar(
        select(MedicalRecord.id).where(MedicalRecord.chart_number == chart_number)
    )
    if duplicate is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=DUPLICATE_CHART_MESSAGE)

    # 4. X-Ray 파일 저장 (형식·용량이 맞지 않으면 400, 파일은 남지 않음)
    image_url = await save_xray_image(xray_image)

    # 5. 진료기록 + X-Ray 이미지를 한 트랜잭션으로 저장
    record = MedicalRecord(patient_id=patient_id, chart_number=chart_number, symptoms=symptoms)
    record.xray_images.append(
        XrayImage(
            image_url=image_url,
            # 프론트엔드가 촬영일시를 보내지 않으므로 업로드 시각(UTC, created_at 과 같은 기준)으로 저장
            shooting_datetime=datetime.now(UTC).replace(tzinfo=None),
            uploader_id=medical_user.id,
        )
    )
    db.add(record)
    try:
        await db.commit()
    except IntegrityError as exc:
        # 동시 요청으로 같은 차트 번호가 먼저 저장된 경우
        await db.rollback()
        delete_xray_files([image_url])
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=DUPLICATE_CHART_MESSAGE) from exc
    except SQLAlchemyError as exc:
        await db.rollback()
        delete_xray_files([image_url])
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="진료기록 등록 중 오류가 발생했습니다.",
        ) from exc

    # 6. 상세 조회와 같은 형태로 응답 (xray_image_url 포함)
    saved = await get_record_or_404(db, record.id)
    return MedicalRecordDetailResponse.from_record(saved)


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
# [7일차] REQ-PRED-001: 폐렴 예측 실행 — cmj172033
# ==================================================
@router.post(
    "/{record_id}/predict",
    response_model=AiAnalysisResponse,
    summary="폐렴 예측 실행 (REQ-PRED-001)",
)
async def predict_pneumonia(record_id: int, staff_user: StaffUser, db: DbSession):
    # TODO [CMJ] 아래 한 줄을 지우고 서비스 결과를 return
    #   return await ai_analysis_service.predict(db, record_id)
    raise not_implemented("cmj172033")


# ==================================================
# [7일차] REQ-PRED-002: 예측 결과 목록 — Chae-Eun Seo
# ==================================================
@router.get(
    "/{record_id}/analyses",
    response_model=list[AiAnalysisResponse],
    summary="예측 결과 목록 (REQ-PRED-002)",
)
async def get_record_analyses(record_id: int, staff_user: StaffUser, db: DbSession):
    # TODO [CES] 아래 한 줄을 지우고 서비스 결과를 return
    #   return await ai_analysis_service.list_by_record(db, record_id)
    # (구현 전에도 웹 진료기록 상세 화면이 열리도록 6일차 임시 API 처럼 빈 배열을 돌려줌)
    return []

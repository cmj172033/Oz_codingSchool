"""[6일차] 환자 관리 API (+ 환자별 진료기록 목록)

담당자는 자기 함수의 본문(raise not_implemented(...) 줄)만 바꾸면 된다.
권한·응답 스키마·404 처리·라우터 등록은 공통 기반에 이미 들어 있다.

- POST   /api/v1/patients                               (REQ-PTNT-001) cmj172033      환자 등록       MedicalUser
- GET    /api/v1/patients?name=&gender=&min_age=&max_age= (REQ-PTNT-002) Chae-Eun Seo   환자 목록 조회  StaffUser
- GET    /api/v1/patients/{patient_id}                  (REQ-PTNT-003) vancouver1126  환자 상세 조회  StaffUser
- PATCH  /api/v1/patients/{patient_id}                  (REQ-PTNT-004) vancouver1126  환자 정보 수정  StaffUser
- DELETE /api/v1/patients/{patient_id}                  (REQ-PTNT-005) roberthoh-hub  환자 삭제 StaffUser
- GET    /api/v1/patients/{patient_id}/medical-records  (REQ-MDR-002)  cmj172033      진료기록 목록 StaffUser

쓸 수 있는 공통 도구
- 권한        : app.core.dependencies  -> StaffUser, MedicalUser, DbSession
- 응답 스키마 : app.schemas.patient     -> PatientResponse (Patient 객체를 그대로 return)
                app.schemas.medical_record -> MedicalRecordListItem
- 검증 타입   : app.schemas.patient     -> PatientName, PatientAge, PhoneNumber
- 404 조회    : app.services.lookups    -> get_patient_or_404(db, patient_id)
- 파일 삭제   : app.services.xray_storage -> delete_xray_files(image_urls)
"""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import select

from app.core.dependencies import DbSession, MedicalUser, StaffUser
from app.models.enums import Gender
from app.models.medical_record import MedicalRecord
from app.models.patient import Patient
from app.schemas.medical_record import MedicalRecordListItem
from app.schemas.patient import PatientResponse, PatientUpdateRequest
from app.schemas.patient import PatientCreateRequest, PatientResponse
from app.services.lookups import get_patient_or_404

# [roberthoh-hub] 환자 삭제(REQ-PTNT-005)에서 사용
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.models.medical_record import MedicalRecord
from app.models.xray_image import XrayImage
from app.services.lookups import get_patient_or_404
from app.services.xray_storage import delete_xray_files

router = APIRouter(prefix="/api/v1/patients", tags=["patients"])


def not_implemented(owner: str) -> HTTPException:
    """구현 전 임시 응답 (501). 담당자가 본문을 채우면서 지운다."""
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"아직 구현되지 않은 API 입니다. (담당: {owner})",
    )


# ==================================================
# REQ-PTNT-001: 환자 등록 — cmj172033
# ==================================================
@router.post(
    "",
    response_model=PatientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="환자 등록 (REQ-PTNT-001)",
)
async def create_patient(body: PatientCreateRequest, medical_user: MedicalUser, db: DbSession):
    patient = Patient(
        name=body.name,
        age=body.age,
        gender=body.gender,
        phone=body.phone_number,  # API phone_number -> DB phone
    )
    db.add(patient)
    await db.commit()
    await db.refresh(patient)  # id, created_at 채우기
    return patient  # PatientResponse 가 phone -> phone_number 로 내보냄


# ==================================================
# REQ-PTNT-002: 환자 목록 조회 (검색 · 필터) — Chae-Eun Seo
# ==================================================
@router.get(
    "",
    response_model=list[PatientResponse],
    summary="환자 목록 조회 (REQ-PTNT-002)",
)
async def list_patients(
    staff_user: StaffUser,
    db: DbSession,
    name: Annotated[str | None, Query(description="이름 검색어 (부분 일치)")] = None,
    gender: Annotated[Gender | None, Query(description="male | female")] = None,
    min_age: Annotated[int | None, Query(ge=0, description="최소 나이 (포함)")] = None,
    max_age: Annotated[int | None, Query(ge=0, description="최대 나이 (포함)")] = None,
):
    if min_age is not None and max_age is not None and min_age > max_age:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="최소 나이는 최대 나이보다 클 수 없습니다.",
        )

    stmt = select(Patient)

    if name and name.strip():
        stmt = stmt.where(Patient.name.ilike(f"%{name.strip()}%"))
    if gender is not None:
        stmt = stmt.where(Patient.gender == gender)
    if min_age is not None:
        stmt = stmt.where(Patient.age >= min_age)
    if max_age is not None:
        stmt = stmt.where(Patient.age <= max_age)

    stmt = stmt.order_by(Patient.created_at.desc(), Patient.id.desc())
    result = await db.scalars(stmt)
    return list(result.all())


# ==================================================
# REQ-PTNT-003: 환자 상세 조회 — vancouver1126
# ==================================================
@router.get(
    "/{patient_id}",
    response_model=PatientResponse,
    summary="환자 상세 조회 (REQ-PTNT-003)",
)
async def get_patient(patient_id: int, staff_user: StaffUser, db: DbSession):
    return await get_patient_or_404(db, patient_id)


# ==================================================
# REQ-PTNT-004: 환자 정보 수정 — vancouver1126
# ==================================================
@router.patch(
    "/{patient_id}",
    response_model=PatientResponse,
    summary="환자 정보 수정 (REQ-PTNT-004)",
)
async def update_patient(
    patient_id: int,
    body: PatientUpdateRequest,
    staff_user: StaffUser,
    db: DbSession,
):
    # 환자가 존재하지 않으면 공통 함수가 404를 반환한다.
    patient = await get_patient_or_404(db, patient_id)

    # 요청에 실제 포함된 필드만 추출한다.
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="수정할 정보를 입력해 주세요.",
        )

    if "name" in changes:
        patient.name = changes["name"]
    if "phone_number" in changes:
        # API 필드명과 DB 컬럼명이 다르다.
        patient.phone = changes["phone_number"]

    await db.commit()
    await db.refresh(patient)
    return patient


# ==================================================
# REQ-PTNT-005: 환자 삭제 (진료기록 · X-Ray 함께 삭제) — roberthoh-hub
# ==================================================
@router.delete(
    "/{patient_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="환자 삭제 (REQ-PTNT-005)",
)
async def delete_patient(patient_id: int, staff_user: StaffUser, db: DbSession):
    # 1. 환자 존재 확인 (없으면 404)
    patient = await get_patient_or_404(db, patient_id)

    # 2. 지우기 전에 이 환자의 X-Ray 파일 경로를 모아 둔다
    #    (DB CASCADE 는 행만 지우고 media/xray/ 의 파일은 지우지 않음)
    result = await db.execute(
        select(XrayImage.image_url)
        .join(MedicalRecord, XrayImage.record_id == MedicalRecord.id)
        .where(MedicalRecord.patient_id == patient_id)
    )
    image_urls = list(result.scalars().all())

    # 3. 환자 삭제 -> DB 의 ON DELETE CASCADE 가 진료기록 · X-Ray · AI 분석 결과 행을 함께 삭제
    try:
        await db.delete(patient)
        await db.commit()
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="환자 삭제 중 오류가 발생했습니다.",
        ) from exc

    # 4. DB 삭제가 확정된 뒤에 파일 삭제 (DB 실패 시 파일만 지워지는 일을 막음)
    delete_xray_files(image_urls)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==================================================
# REQ-MDR-002: 환자별 진료기록 목록 조회 — cmj172033
# ==================================================
@router.get(
    "/{patient_id}/medical-records",
    response_model=list[MedicalRecordListItem],
    summary="환자별 진료기록 목록 조회 (REQ-MDR-002)",
)
async def list_patient_medical_records(patient_id: int, staff_user: StaffUser, db: DbSession):
    await get_patient_or_404(db, patient_id)  # 없는 환자면 404
    result = await db.execute(
        select(MedicalRecord)
        .where(MedicalRecord.patient_id == patient_id)
        .order_by(MedicalRecord.created_at.desc(), MedicalRecord.id.desc())  # 최신 등록순
    )
    return result.scalars().all()  # 증상 100자 생략은 MedicalRecordListItem 이 처리

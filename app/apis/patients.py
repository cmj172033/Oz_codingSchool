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
from app.schemas.patient import PatientCreateRequest, PatientResponse
from app.services.lookups import get_patient_or_404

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
    # TODO(Chae-Eun Seo): min_age > max_age 이면 400, 조건을 WHERE 로 걸고 최신 등록순 정렬, 배열 그대로 return
    raise not_implemented("Chae-Eun Seo")


# ==================================================
# REQ-PTNT-003: 환자 상세 조회 — vancouver1126
# ==================================================
@router.get(
    "/{patient_id}",
    response_model=PatientResponse,
    summary="환자 상세 조회 (REQ-PTNT-003)",
)
async def get_patient(patient_id: int, staff_user: StaffUser, db: DbSession):
    # TODO(vancouver1126): return await get_patient_or_404(db, patient_id)
    raise not_implemented("vancouver1126")


# ==================================================
# REQ-PTNT-004: 환자 정보 수정 — vancouver1126
# ==================================================
@router.patch(
    "/{patient_id}",
    response_model=PatientResponse,
    summary="환자 정보 수정 (REQ-PTNT-004)",
)
async def update_patient(patient_id: int, staff_user: StaffUser, db: DbSession):
    # TODO(vancouver1126): 요청 스키마 PatientUpdateRequest(name, phone_number) 를 만들고 인자에 body 로 추가
    #          보낸 필드만 수정(model_dump(exclude_unset=True)), phone_number -> phone 으로 옮겨 저장
    raise not_implemented("vancouver1126")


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
    # TODO(roberthoh-hub): 1) get_patient_or_404  2) 이 환자의 xray_images.image_url 목록 조회
    #             3) db.delete(patient) -> commit (DB CASCADE 가 진료기록·X-Ray·AI 결과 행 삭제)
    #             4) 커밋 후 delete_xray_files(urls)  5) Response(status_code=204)
    raise not_implemented("roberthoh-hub")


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

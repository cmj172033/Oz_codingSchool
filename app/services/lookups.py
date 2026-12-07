"""[6일차] 환자 · 진료기록 조회 공통 함수 (공통 기반)

"없으면 404" 처리가 환자 상세·수정·삭제, 진료기록 목록·등록·상세에서 반복되므로 한 곳에 모았다.

사용 예)
    patient = await get_patient_or_404(db, patient_id)
    record = await get_record_or_404(db, record_id)   # xray_images 까지 함께 로드됨
"""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.medical_record import MedicalRecord
from app.models.patient import Patient

PATIENT_NOT_FOUND = "환자를 찾을 수 없습니다."
RECORD_NOT_FOUND = "진료기록을 찾을 수 없습니다."


async def get_patient_or_404(db: AsyncSession, patient_id: int) -> Patient:
    patient = await db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=PATIENT_NOT_FOUND)
    return patient


async def get_record_or_404(db: AsyncSession, record_id: int) -> MedicalRecord:
    result = await db.execute(
        select(MedicalRecord)
        .options(selectinload(MedicalRecord.xray_images))
        .where(MedicalRecord.id == record_id)
    )
    record = result.scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=RECORD_NOT_FOUND)
    return record

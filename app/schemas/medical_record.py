"""[6일차] 진료기록 응답 스키마 (공통 기반)

- MedicalRecordListItem       : 환자별 진료기록 목록 (REQ-MDR-002, cmj172033)
- MedicalRecordDetailResponse : 진료기록 상세 (REQ-MDR-003, Chae-Eun Seo) + 진료기록 등록 응답 (REQ-MDR-001, roberthoh-hub)

진료기록 등록 요청은 multipart/form-data 라서 스키마 없이 Form()/File() 로 받는다. (roberthoh-hub)
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer

from app.models.medical_record import MedicalRecord

SYMPTOMS_PREVIEW_LENGTH = 100  # REQ-MDR-002: 증상 100자 초과 시 … 생략


class MedicalRecordListItem(BaseModel):
    """진료기록 목록 한 줄. MedicalRecord 객체를 그대로 넘기면 된다.

    프론트엔드가 symptoms 를 그대로 출력하므로 서버에서 100자 + … 로 잘라 보낸다.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    chart_number: str
    symptoms: str
    created_at: datetime

    @field_serializer("symptoms")
    def _shorten_symptoms(self, value: str) -> str:
        if len(value) > SYMPTOMS_PREVIEW_LENGTH:
            return value[:SYMPTOMS_PREVIEW_LENGTH] + "…"
        return value


class MedicalRecordDetailResponse(BaseModel):
    """진료기록 상세 응답. 프론트엔드는 X-Ray 를 record.xray_image_url 하나로 읽는다.

    xray_images 는 1:N 테이블이지만 화면은 1장만 쓰므로 첫 번째(id 가 가장 작은) 이미지 URL 을 보낸다.
    ORM 객체에서 바로 만들 수 없으므로 아래 from_record() 를 사용한다.
    """

    id: int
    patient_id: int
    chart_number: str
    symptoms: str
    xray_image_url: str | None
    created_at: datetime

    @classmethod
    def from_record(cls, record: MedicalRecord) -> "MedicalRecordDetailResponse":
        """record.xray_images 가 미리 로드되어 있어야 한다.

        async 세션에서는 관계를 나중에 읽으면 오류가 나므로 조회할 때 selectinload 를 쓴다.
        -> app.services.lookups.get_record_or_404() 가 이미 함께 불러온다.
        """
        images = sorted(record.xray_images, key=lambda image: image.id)
        return cls(
            id=record.id,
            patient_id=record.patient_id,
            chart_number=record.chart_number,
            symptoms=record.symptoms,
            xray_image_url=images[0].image_url if images else None,
            created_at=record.created_at,
        )

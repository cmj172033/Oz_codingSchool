"""[6일차] 환자 스키마 (공통 기반)

- PatientResponse : 환자 등록·목록·상세·수정 4개 API 가 함께 쓰는 응답 스키마
- PatientName, PatientAge, PhoneNumber : 등록·수정 요청이 같은 규칙으로 검증하도록 만든 필드 타입

각자 요청 스키마는 이 파일 아래쪽 "담당자 작성" 칸에 만든다. (5일차와 같은 방식)
- cmj172033    : PatientCreateRequest   (REQ-PTNT-001)
- Chae-Eun Seo : PatientFilter          (REQ-PTNT-002, 쿼리 파라미터, 선택)
- vancouver1126: PatientUpdateRequest   (REQ-PTNT-004)
"""
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

from app.models.enums import Gender


# --- 공통 검증 규칙 (설계 문서 0-5) ------------------------------------------
def _check_name(value: str) -> str:
    value = value.strip()
    if not 1 <= len(value) <= 30:
        raise ValueError("이름은 1자 이상 30자 이하로 입력해 주세요.")
    return value


def _check_phone(value: str) -> str:
    if not (value.isascii() and value.isdigit() and len(value) == 11):
        raise ValueError("연락처는 하이픈 없이 숫자 11자리로 입력해 주세요.")
    return value


def _check_age(value: int) -> int:
    if not 0 <= value <= 150:
        raise ValueError("나이는 0세 이상 150세 이하로 입력해 주세요.")
    return value


# 사용 예) class PatientCreateRequest(BaseModel):
#              name: PatientName
#              phone_number: PhoneNumber
PatientName = Annotated[str, AfterValidator(_check_name)]
PhoneNumber = Annotated[str, AfterValidator(_check_phone)]
PatientAge = Annotated[int, AfterValidator(_check_age)]


# --- 공통 응답 스키마 (설계 문서 0-3) ----------------------------------------
class PatientResponse(BaseModel):
    """환자 정보 응답.

    DB 컬럼은 phone 이지만 프론트엔드(static/pages.js)는 phone_number 를 읽으므로
    ORM 객체의 phone 을 읽어서(validation_alias) phone_number 로 내보낸다.
    -> API 에서는 Patient 객체를 그대로 return 하면 된다.
    """

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    name: str
    age: int
    gender: Gender | None  # DB 는 nullable. 새로 등록하는 환자는 요청 검증에서 필수로 받는다.
    phone_number: str = Field(validation_alias="phone")
    created_at: datetime
    updated_at: datetime | None


# ===========================================================================
# 담당자 작성 칸 (요청 스키마)
# 등록 요청의 phone_number 는 모델에 넣을 때 Patient(phone=body.phone_number) 로 옮긴다.
# ===========================================================================


# REQ-PTNT-004: 환자 정보 수정 — vancouver1126
class PatientUpdateRequest(BaseModel):
    """이름과 연락처만 부분 수정한다. 생략은 허용하지만 null은 허용하지 않는다."""

    model_config = ConfigDict(extra="forbid")

    name: PatientName | None = None
    phone_number: PhoneNumber | None = None

    @field_validator("name", "phone_number", mode="before")
    @classmethod
    def reject_null(cls, value):
        # 필드가 생략되면 검증 함수는 호출되지 않는다.
        if value is None:
            raise ValueError("null 값은 허용하지 않습니다.")
        return value
class PatientCreateRequest(BaseModel):
    """환자 등록 요청 (REQ-PTNT-001) — cmj172033"""

    name: PatientName
    age: PatientAge
    gender: Gender
    phone_number: PhoneNumber

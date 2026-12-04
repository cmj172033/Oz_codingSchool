"""[C · vancouver1126] 마이페이지 요청 스키마"""

from pydantic import BaseModel, ConfigDict, SecretStr, field_validator

from app.models.enums import Department


# REQ-USER-007: 회원 정보 수정 요청
class UserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    department: Department | None = None
    phone_number: str | None = None

    # 명시적인 null 입력 방지
    @field_validator("department", "phone_number")
    @classmethod
    def validate_not_null(cls, value):
        if value is None:
            raise ValueError("null 값은 입력할 수 없습니다.")
        return value

    # 전화번호 형식 검증
    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value):
        if not value.isascii() or not value.isdigit():
            raise ValueError(
                "휴대폰 번호는 숫자만 입력해야 합니다."
            )

        if len(value) > 20:
            raise ValueError(
                "휴대폰 번호는 20자를 초과할 수 없습니다."
            )

        return value


# REQ-USER-008: 비밀번호 변경 요청
class PasswordChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: SecretStr
    new_password: SecretStr

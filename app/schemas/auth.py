from pydantic import BaseModel, EmailStr, field_validator

from app.models.enums import Department, Gender


class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    phone_number: str
    department: Department
    gender: Gender

    # [8일차] 이름: 앞뒤 공백을 지운 뒤 1~20자 (users.name 열이 String(20))
    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        value = value.strip()
        if not 1 <= len(value) <= 20:
            raise ValueError("이름은 1자 이상 20자 이하로 입력해 주세요.")
        return value

    # [8일차] 휴대폰 번호: 하이픈 없는 숫자 11자리 (5일차 명세서)
    @field_validator("phone_number")
    @classmethod
    def check_phone_number(cls, value: str) -> str:
        if not (value.isascii() and value.isdigit() and len(value) == 11):
            raise ValueError("휴대폰 번호는 하이픈 없이 숫자 11자리로 입력해 주세요.")
        return value


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

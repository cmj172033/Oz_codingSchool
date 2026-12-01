import re
from string import punctuation

from fastapi import HTTPException, status
from pydantic import BaseModel, Field, field_validator

from app.apis.practice_apis import router, user_list

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=10)
    age: int = Field(ge=14)
    email: str = Field(max_length=30)
    password: str = Field(min_length=8, max_length=20)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("이메일 형식이 올바르지 않습니다.")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not re.search(r"[A-Z]", value):
            raise ValueError("비밀번호에 영문 대문자가 1개 이상 포함되어야 합니다.")
        if not re.search(r"[a-z]", value):
            raise ValueError("비밀번호에 영문 소문자가 1개 이상 포함되어야 합니다.")
        if not any(char in punctuation for char in value):
            raise ValueError("비밀번호에 특수문자가 1개 이상 포함되어야 합니다.")
        return value


class UserResponse(BaseModel):
    id: int
    name: str
    age: int
    email: str


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate):
    # 이메일 중복 확인 (대소문자 구분 없이 비교)
    if any(u["email"].lower() == user.email.lower() for u in user_list):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="이미 사용 중인 이메일입니다.")

    # id 자동 증가: 현재 가장 큰 id + 1 (목록이 비어 있으면 1)
    new_id = max((u["id"] for u in user_list), default=0) + 1

    new_user = {"id": new_id, **user.model_dump()}
    user_list.append(new_user)
    return new_user

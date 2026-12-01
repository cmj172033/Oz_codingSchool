# 비밀번호에 특수문자가 한 개 이상 있어야 함
# Python이 만들어 놓은 기호 모음
from string import punctuation

# 기존 app/main.py에 FastAPI 앱이 있기 때문에 APIRouter를 사용
# HTTPException은 클라이언트에게 오류를 알려야 할 때 사용
from fastapi import APIRouter, HTTPException

# BaseModel은 age, email, password의 이름과 자료형을 한 곳에 정할 때 사용
# Field는 최솟값, 글자 수 같은 조건을 붙일 때 사용
# field_validator는 직접 만든 검사 함수를 항목에 적용할 때 사용
from pydantic import BaseModel, Field, field_validator

# practice_apis.py에 있는 공용 회원 목록 가져오기
from app.apis.practice_apis import user_list

# 수정 API 주소 앞에 /practice_api 붙이기
router = APIRouter(prefix="/practice_api")


class UserAmend(BaseModel):
    # 수정할 항목만 입력할 수 있도록 기본값을 None으로 설정
    # ge=14는 나이가 14 이상이어야 한다는 뜻
    age: int | None = Field(default=None, ge=14)

    # 이메일은 최대 30자, 정규식으로 이메일 형식 확인
    # \.은 실제 점 하나, {2,}는 영문자 두 글자 이상이라는 뜻
    email: str | None = Field(
        default=None,
        max_length=30,
        pattern=r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
    )

    # 비밀번호는 최소 8자, 최대 20자
    password: str | None = Field(default=None, min_length=8, max_length=20)

    # age, email, password에 같은 검사 적용
    @field_validator("age", "email", "password")
    @classmethod
    def check_value(cls, value):
        # 항목 생략은 가능하지만 {"age": null}처럼 빈 값을 보내면 오류 처리
        if value is None:
            raise ValueError("수정할 값을 입력해 주세요.")

        # 검사 통과한 값 그대로 반환
        return value

    # 비밀번호를 입력한 경우에만 대문자, 소문자, 특수문자 확인
    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        # any()는 한 글자씩 확인해서 하나라도 있으면 True
        has_upper = any(char.isupper() for char in value)
        has_lower = any(char.islower() for char in value)
        has_special = any(char in punctuation for char in value)

        # 세 가지 중 하나라도 없으면 오류 처리
        if not (has_upper and has_lower and has_special):
            raise ValueError("비밀번호에 대문자, 소문자, 특수문자가 각각 필요합니다.")

        return value


# 회원 정보 중 입력한 항목만 수정하기 때문에 PATCH 사용
# summary는 Swagger UI에 보이는 제목
@router.patch("/users/{user_id}", summary="회원 정보 수정")
def amend_user(user_id: int, body: UserAmend | None = None):
    # user_id는 주소에서 받은 회원 번호, body는 수정할 내용
    # exclude_unset=True는 실제로 입력한 항목만 가져올 때 사용
    # 예를 들어 {"age": 25}를 보내면 changes에는 나이만 들어감
    # 요청 본문이 없으면 빈 딕셔너리 {} 사용
    changes = body.model_dump(exclude_unset=True) if body is not None else {}

    # 수정할 항목이 하나도 없으면 400 반환
    if not changes:
        raise HTTPException(status_code=400, detail="수정할 항목을 입력해 주세요.")

    # user_list에서 id가 같은 회원 한 명 찾기
    # 해당하는 회원이 없으면 None
    user = next((item for item in user_list if item["id"] == user_id), None)

    # 회원이 없으면 404 반환
    if user is None:
        raise HTTPException(status_code=404, detail="회원을 찾을 수 없습니다.")

    # changes에 들어 있는 항목만 수정
    user.update(changes)

    # 비밀번호를 빼고 id, name, age, email만 반환
    return {key: user[key] for key in ("id", "name", "age", "email")}
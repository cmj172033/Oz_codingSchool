"""회원 공통 응답 스키마 (공통 기반)

각자 요청 스키마는 자기 파일에 만든다.
- B: schemas/auth.py  (SignupRequest, TokenResponse)
- C: schemas/me.py    (UserUpdateRequest, PasswordChangeRequest)
- D: schemas/admin.py (AdminUserFilter, RoleUpdateRequest)
"""
from pydantic import BaseModel, ConfigDict

from app.models.enums import Department, Gender, Role


class UserResponse(BaseModel):
    """회원 정보 응답. 비밀번호(hashed_password)는 절대 포함하지 않는다.

    - 마이페이지(REQ-USER-006): name, email, department, gender, phone_number, role
    - 회원 목록(REQ-USER-004): id, email, name, department, gender, phone_number, is_active
    """

    model_config = ConfigDict(from_attributes=True)  # ORM 객체(User)를 그대로 넘겨도 변환됨

    id: int
    email: str | None
    name: str | None
    department: Department
    gender: Gender
    phone_number: str | None
    role: Role
    is_active: bool

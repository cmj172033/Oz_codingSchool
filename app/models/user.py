from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.databases import Base
from app.models.enums import Department, Gender, Role

if TYPE_CHECKING:
    from app.models.xray_image import XrayImage


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    # 평문 저장 x -> 해쉬화 된 비밀번호 저장
    hashed_password: Mapped[str | None] = mapped_column(String(255))
    name: Mapped[str | None] = mapped_column(String(20))
    # 유저 휴대폰 번호
    phone_number: Mapped[str | None] = mapped_column(String(20), unique=True)
    gender: Mapped[Gender] = mapped_column(Enum(Gender, name="gender"), nullable=False)
    department: Mapped[Department] = mapped_column(Enum(Department, name="department"), nullable=False)
    # 부여된 역할 권한
    role: Mapped[Role] = mapped_column(Enum(Role, name="role"), nullable=False)
    # 계정 활성화 여부
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    # [8일차] 토큰 버전. 로그아웃·비밀번호 변경 때 +1 하면 그 전에 발급된 액세스·리프레시 토큰이 모두 무효가 된다.
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())

    # 유저가 업로드한 X-ray 이미지들 (유저 삭제 시 uploader_id 는 NULL 처리)
    xray_images: Mapped[list["XrayImage"]] = relationship(back_populates="uploader", passive_deletes=True)
from datetime import datetime

from sqlalchemy import String, Text, Integer, Boolean, DateTime, func # 추가
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column # 추가

class Base(DeclarativeBase):
    ...

class Users(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)        # unique : 중복 가입 막기
    hashed_password:  Mapped[str] = mapped_column(String(255))          # 평문저장x, 해쉬화 된 비밀번호 저장
    name: Mapped[str] = mapped_column(String(20))
    phone_number: Mapped[str] = mapped_column(String(20))
    gender: Mapped[str] = mapped_column(Text)
    department: Mapped[str] = mapped_column(Text)                       # 부서 선택
    role: Mapped[str] = mapped_column(Text)                             # 부여된 역할 권한
    is_active: Mapped[bool] = mapped_column(Boolean)                       # 계정 활성화 여부
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.databases import Base

if TYPE_CHECKING:
    from app.models.medical_record import MedicalRecord
    from app.models.user import User


class XrayImage(Base):
    __tablename__ = "xray_images"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    # 진료 기록 id
    record_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("medical_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # X-ray 이미지를 업로드한 유저의 id
    # ERD 상 NOT NULL 이지만 ON DELETE SET NULL 과 함께 쓰면 유저 삭제 시 에러가 나므로 nullable 로 둠
    uploader_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # 이미지 url
    image_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    # X-ray 촬영일시
    shooting_datetime: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    record: Mapped["MedicalRecord"] = relationship(back_populates="xray_images")
    uploader: Mapped["User | None"] = relationship(back_populates="xray_images")

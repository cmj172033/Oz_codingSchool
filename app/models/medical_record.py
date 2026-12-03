from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.databases import Base

if TYPE_CHECKING:
    from app.models.ai_analysis_result import AiAnalysisResult
    from app.models.patient import Patient
    from app.models.xray_image import XrayImage


class MedicalRecord(Base):
    __tablename__ = "medical_records"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    # 환자 정보 테이블 FK
    patient_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 환자 진료 차트 번호
    chart_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    # 환자 증상 기록
    symptoms: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())

    patient: Mapped["Patient"] = relationship(back_populates="medical_records")
    # 진료 기록 삭제 시 X-ray 이미지, AI 분석 결과도 함께 삭제 (DB: ON DELETE CASCADE)
    xray_images: Mapped[list["XrayImage"]] = relationship(
        back_populates="record", cascade="all, delete-orphan", passive_deletes=True
    )
    ai_analysis_results: Mapped[list["AiAnalysisResult"]] = relationship(
        back_populates="record", cascade="all, delete-orphan", passive_deletes=True
    )

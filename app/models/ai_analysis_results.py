cat << 'EOF' > ai_analysis_results.py
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.databases import Base

if TYPE_CHECKING:
    from app.models.medical_record import MedicalRecord


class AiAnalysisResult(Base):
    __tablename__ = "ai_analysis_results"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    # 진료 기록 id
    record_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("medical_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 폐렴 진단 여부
    is_pneumonia: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # AI 예측 신뢰도
    confidence: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    # AI가 판별한 병변 표시 이미지 url
    heatmap_url: Mapped[str] = mapped_column(String(255), nullable=False)
    # AI 예측에 사용된 모델명 혹은 모델파일
    ai_model: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())

    record: Mapped["MedicalRecord"] = relationship(back_populates="ai_analysis_results")
EOF
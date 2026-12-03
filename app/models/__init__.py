# Alembic 이 Base.metadata 에서 모든 테이블을 인식할 수 있도록
# 여기서 모든 모델을 import 해둔다. (alembic/env.py 에서 `from app import models` 로 불러옴)
# 새 모델 파일을 만들면 반드시 이곳에 추가할 것.
from app.core.db.databases import Base
from app.models.enums import Department, Gender, Role
from app.models.user import User
from app.models.patient import Patient
from app.models.medical_record import MedicalRecord
from app.models.xray_image import XrayImage
from app.models.ai_analysis_result import AiAnalysisResult

__all__ = [
    "Base",
    "Gender",
    "Role",
    "Department",
    "User",
    "Patient",
    "MedicalRecord",
    "XrayImage",
    "AiAnalysisResult",
]

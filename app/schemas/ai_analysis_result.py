"""[7일차] AI 분석 결과 응답 스키마 (공통 기반)

- AiAnalysisResponse : 폐렴 예측 실행(REQ-PRED-001, cmj172033) · 예측 결과 목록(REQ-PRED-002, Chae-Eun Seo) 공통 응답
- 화면(static/pages.js renderRecordDetail)이 쓰는 칸: created_at, is_pneumonia, confidence(뒤에 % 붙임), ai_model

TODO [VAN] vancouver1126: empty_heatmap_to_none 만 채운다.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer


class AiAnalysisResponse(BaseModel):
    """AiAnalysisResult 객체를 그대로 넘기면 된다. (from_attributes)"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    record_id: int
    is_pneumonia: bool
    confidence: float  # DB 는 Decimal(77.09) → JSON 숫자 77.09 로 보냄
    heatmap_url: str | None
    ai_model: str
    created_at: datetime

    # ==================================================
    # TODO [VAN] vancouver1126 — 히트맵이 없으면 null
    # ==================================================
    @field_serializer("heatmap_url")
    def empty_heatmap_to_none(self, value: str | None) -> str | None:
        """DB 에는 히트맵이 없으면 "" 이 저장돼 있다. 응답에서는 "" 대신 None(JSON null)으로 보낸다.

        힌트: app/schemas/medical_record.py 의 _shorten_symptoms 와 같은 방식
        """
        # TODO [VAN] 여기부터 작성 (지금은 받은 값을 그대로 돌려줌)
        return value

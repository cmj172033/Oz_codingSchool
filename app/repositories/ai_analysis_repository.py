"""[7일차] AI 분석 결과(ai_analysis_results) DB 조회 · 저장 (공통 기반)

담당자는 자기 함수의 TODO 블록만 채운다. (raise NotImplementedError 줄을 지우고 작성)
- get_by_record_and_model() : cmj172033  (REQ-PRED-001 예측 실행에서 "이미 있는지" 확인)
- list_by_record()          : Chae-Eun Seo (REQ-PRED-002 예측 결과 목록)
- create()                  : 공통 (완성)

DB 조회 · 저장만 하고, 404 · 400 같은 업무 규칙은 services/ai_analysis_service.py 에서 처리한다.
"""
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_analysis_result import AiAnalysisResult


# ==================================================
# TODO [CMJ] cmj172033 — 같은 진료기록 + 같은 모델의 결과 한 개
# ==================================================
async def get_by_record_and_model(
    db: AsyncSession, record_id: int, ai_model: str
) -> AiAnalysisResult | None:
    """record_id 와 ai_model 이 둘 다 같은 결과 한 개. 없으면 None.

    힌트: select(AiAnalysisResult).where(조건1, 조건2) → await db.scalar(...)
        혹시 여러 개가 있어도 하나만 오도록 .limit(1)
    """

    stmt = (
        select(AiAnalysisResult)
        .where(AiAnalysisResult.record_id == record_id, AiAnalysisResult.ai_model == ai_model)
        .limit(1)
    )
    return await db.scalar(stmt)









# ==================================================
# TODO [CES] Chae-Eun Seo — 진료기록의 예측 결과 목록 (최신순)
# ==================================================
async def list_by_record(db: AsyncSession, record_id: int) -> list[AiAnalysisResult]:
    """record_id 의 결과 전체. created_at 최신순, 같으면 id 큰 순.

    힌트: 6일차 cmj172033 님의 "환자별 진료기록 목록"(app/apis/patients.py)과 같은 모양
        select(...).where(...).order_by(A.desc(), B.desc()) → (await db.scalars(...)).all()
    """
    stmt = (
        select(AiAnalysisResult)
        .where(AiAnalysisResult.record_id == record_id)
        .order_by(AiAnalysisResult.created_at.desc(), AiAnalysisResult.id.desc())
    )
    return list((await db.scalars(stmt)).all())


# ==================================================
# 공통 (완성) — 예측 결과 저장
# ==================================================
async def create(
    db: AsyncSession,
    *,
    record_id: int,
    is_pneumonia: bool,
    confidence: Decimal,
    ai_model: str,
    heatmap_url: str = "",
) -> AiAnalysisResult:
    """결과 한 줄을 저장하고 돌려준다. (commit 까지 함)

    heatmap_url: 이번 과제는 히트맵을 만들지 않으므로 "" 저장 (DB 칸이 NOT NULL).
                 응답에서는 schemas/ai_analysis_result.py 가 null 로 바꿔 보낸다.
    """
    result = AiAnalysisResult(
        record_id=record_id,
        is_pneumonia=is_pneumonia,
        confidence=confidence,
        heatmap_url=heatmap_url,
        ai_model=ai_model,
    )
    db.add(result)
    await db.commit()
    await db.refresh(result)  # DB 가 채운 id, created_at 을 다시 읽어 옴
    return result
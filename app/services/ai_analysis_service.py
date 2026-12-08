"""[7일차] 폐렴 예측 업무 규칙 (공통 기반)

담당자는 자기 함수의 TODO 블록만 채운다.
- predict()        : cmj172033    (REQ-PRED-001 폐렴 예측 실행)
- list_by_record() : Chae-Eun Seo (REQ-PRED-002 예측 결과 목록)

불러 쓰기만 하면 되는 공통 도구 (완성)
- get_record_or_404(db, record_id) : app.services.lookups      진료기록 없으면 404, xray_images 함께 로드
- xray_path_from_url(image_url)    : app.services.xray_storage  /media/xray/abc.png → media/xray/abc.png
- run_prediction(image_path)       : 이 파일 아래             모델 실행 → (폐렴 여부, confidence 0~100)
- ai_analysis_repository           : app.repositories          DB 조회 · 저장
"""
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from fastapi import HTTPException, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_analysis_result import AiAnalysisResult
from app.repositories import ai_analysis_repository
from app.services.lookups import get_record_or_404
from app.services.xray_storage import xray_path_from_url
from worker.model import MODEL_NAME, predict_image

NO_XRAY_MESSAGE = "진료기록에 X-Ray 이미지가 없어 예측할 수 없습니다."
XRAY_FILE_NOT_FOUND_MESSAGE = "X-Ray 이미지 파일을 찾을 수 없습니다."


# ==================================================
# 공통 (완성) — 모델 실행 + confidence 변환
# ==================================================
async def run_prediction(image_path: Path) -> tuple[bool, Decimal]:
    """이미지 경로 → (폐렴 여부, confidence 0~100 소수 둘째 자리)

    - 모델은 0~1 확률을 준다 → ×100 → 반올림 (예: 0.77094 → Decimal("77.09"))
    - 모델 계산은 CPU 를 쓰는 일이라 run_in_threadpool 로 돌려 서버가 다른 요청을 계속 받게 한다.
    """
    is_pneumonia, probability = await run_in_threadpool(predict_image, image_path)
    confidence = (Decimal(str(probability)) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return is_pneumonia, confidence


# ==================================================
# TODO [CMJ] cmj172033 — REQ-PRED-001 폐렴 예측 실행
# ==================================================
async def predict(db: AsyncSession, record_id: int) -> AiAnalysisResult:
    """주석 순서 1~5 그대로 작성한다.

    1. 진료기록 찾기 (없으면 404)           → record = await get_record_or_404(db, record_id)
    2. 같은 모델 결과가 이미 있으면 그대로 return (모델을 다시 돌리지 않음)
                                            → ai_analysis_repository.get_by_record_and_model(db, record_id, MODEL_NAME)
    3. X-Ray 가 없으면 400 (NO_XRAY_MESSAGE)
        - record.xray_images 중 id 가 가장 작은 것 (진료기록 상세 화면과 같은 이미지)
    4. 이미지 파일이 디스크에 없으면 404 (XRAY_FILE_NOT_FOUND_MESSAGE)
                                            → path = xray_path_from_url(image.image_url); path.is_file()
    5. 예측 → 저장 → return
                                            → is_pneumonia, confidence = await run_prediction(path)
                                            → ai_analysis_repository.create(db, record_id=..., ...)
    """

    # 1. 진료기록 찾기 (없으면 404)
    record = await get_record_or_404(db, record_id)

    # 2. 같은 모델 결과가 있으면 그대로 반환 (AI 추론 안 함)
    saved = await ai_analysis_repository.get_by_record_and_model(db, record_id, MODEL_NAME)
    if saved is not None:
        return saved

    # 3. X-ray 없으면 400 · 여러 장이면 id 가장 작은 것 (상세 화면과 같은 사진)
    if not record.xray_images:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=NO_XRAY_MESSAGE)
    image = min(record.xray_images, key=lambda img: img.id)

    # 4. 파일이 디스크에 없으면 404
    path = xray_path_from_url(image.image_url)
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=XRAY_FILE_NOT_FOUND_MESSAGE)

    # 5. 예측 → 저장 → 반환
    is_pneumonia, confidence = await run_prediction(path)
    return await ai_analysis_repository.create(
        db,
        record_id=record_id,
        is_pneumonia=is_pneumonia,
        confidence=confidence,
        ai_model=MODEL_NAME,
    )






# ==================================================
# TODO [CES] Chae-Eun Seo — REQ-PRED-002 예측 결과 목록
# ==================================================
async def list_by_record(db: AsyncSession, record_id: int) -> list[AiAnalysisResult]:
    """1. 진료기록 찾기 (없으면 404)  → await get_record_or_404(db, record_id)
    2. 목록 return               → ai_analysis_repository.list_by_record(db, record_id)
    """
    await get_record_or_404(db, record_id)
    return await ai_analysis_repository.list_by_record(db, record_id)
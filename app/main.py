import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from starlette.staticfiles import StaticFiles
from starlette.responses import FileResponse

from app.apis import update  # noqa: F401  # update.py의 엔드포인트를 라우터에 등록하기 위해 import
from app.apis.practice_apis import router as practice_router
# 추가
from app.apis.amend import router as amend_router
from app.apis.remove import router as remove_router
# [5일차] User API 라우터 (각자 자기 파일 안에 엔드포인트만 추가하면 됨)
from app.apis.token import router as token_router  # A
from app.apis.auth import router as auth_router    # B
from app.apis.me import router as me_router        # C
from app.apis.admin import router as admin_router  # D
# [6일차] 환자 관리 · 진료기록 API 라우터 (각자 자기 함수 본문만 채우면 됨)
from app.apis.patients import router as patients_router
from app.apis.medical_records import router as medical_records_router
from app.core.config import settings
from worker.model import load_model


# [7일차] 폐렴 예측 모델은 서버가 켜질 때 한 번만 메모리에 올린다. (요청마다 읽으면 느림)
@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()
    yield


app = FastAPI(lifespan=lifespan)

# [5일차] NFR-USER-003 · [6일차] NFR-PTNT-001, NFR-MDR-001 API 성능 측정
# 모든 요청에 처리 시간을 X-Process-Time 헤더(초)로 붙이고,
# 아래 API 가 기준 시간(SLOW_API_THRESHOLD_SECONDS)을 넘으면 서버 로그에 경고를 남긴다.
# 미들웨어라서 각 API 코드는 바꿀 필요가 없다.
perf_logger = logging.getLogger("uvicorn.error")
SLOW_API_PREFIXES = (
    "/api/v1/users",
    "/api/v1/admin",
    "/api/v1/patients",         # 6일차
    "/api/v1/medical-records",  # 6일차
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}"
    threshold = settings.SLOW_API_THRESHOLD_SECONDS
    if request.url.path.startswith(SLOW_API_PREFIXES) and elapsed > threshold:
        perf_logger.warning(
            "API 응답 시간 초과(NFR): %s %s %.4f초 (기준 %.1f초)",
            request.method,
            request.url.path,
            elapsed,
            threshold,
        )
    return response

app.include_router(amend_router)
app.include_router(remove_router, prefix="/practice_api")



# practice API 라우터 등록 (catch-all 라우트보다 먼저 등록해야 함)
app.include_router(practice_router)

# [5일차] User API 라우터 등록 (catch-all 라우트보다 먼저 등록해야 함)
app.include_router(token_router)
app.include_router(auth_router)
app.include_router(me_router)
app.include_router(admin_router)

# [6일차] 환자 관리 · 진료기록 API 라우터 등록 (catch-all 라우트보다 먼저 등록해야 함)
app.include_router(patients_router)
app.include_router(medical_records_router)

BASE_DIR = Path(__file__).resolve().parent.parent

# 만약 static, media 폴더가 존재하지 않으면 생성
if not (BASE_DIR / "static").exists():
    os.mkdir(BASE_DIR / "static")
if not (BASE_DIR / "media").exists():
    os.mkdir(BASE_DIR / "media")
# [6일차] X-Ray 업로드 폴더 (media/xray)
(BASE_DIR / settings.XRAY_UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

# 'static' 폴더를 '/static' 경로로 마운트 (CSS, JS 파일 서빙용)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
# 'media' 폴더를 '/media' 경로로 마운트 (사용자 업로드 파일 서빙용)
app.mount("/media", StaticFiles(directory=BASE_DIR / "media"), name="media")


@app.get(path="/healthcheck", status_code=200, include_in_schema=False)
async def healthcheck():
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/{path:path}", include_in_schema=False)
async def catch_all(path: str):
    # API나 정적 파일 경로는 제외 (FastAPI가 먼저 매칭하지 못한 경우에만 실행됨)
    if (
        path.startswith("api/v1")
        or path.startswith("static/")
        or path.startswith("media/")
    ):
        from fastapi import HTTPException

        raise HTTPException(status_code=404)
    return FileResponse(BASE_DIR / "static" / "index.html")

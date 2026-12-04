import os
from pathlib import Path

from fastapi import FastAPI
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

app = FastAPI()
app.include_router(amend_router)
app.include_router(remove_router, prefix="/practice_api")



# practice API 라우터 등록 (catch-all 라우트보다 먼저 등록해야 함)
app.include_router(practice_router)

# [5일차] User API 라우터 등록 (catch-all 라우트보다 먼저 등록해야 함)
app.include_router(token_router)
app.include_router(auth_router)
app.include_router(me_router)
app.include_router(admin_router)

BASE_DIR = Path(__file__).resolve().parent.parent

# 만약 static, media 폴더가 존재하지 않으면 생성
if not (BASE_DIR / "static").exists():
    os.mkdir(BASE_DIR / "static")
if not (BASE_DIR / "media").exists():
    os.mkdir(BASE_DIR / "media")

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

"""[6일차] X-Ray 이미지 파일 저장 · 삭제 (공통 기반)

- save_xray_image()   : 진료기록 등록(REQ-MDR-001, D)에서 사용
- delete_xray_files() : 환자 삭제(REQ-PTNT-005)에서 사용 (DB CASCADE 는 파일까지 지우지 않음)
- xray_path_from_url(): [7일차] 폐렴 예측(REQ-PRED-001)에서 사용 (DB 의 image_url → 디스크 경로)

저장 규칙 (설계 문서 0-7)
- 저장 폴더: settings.XRAY_UPLOAD_DIR (기본 media/xray)
- 파일 이름: <uuid4 hex>.<확장자>  (원본 파일명은 쓰지 않음)
- DB 저장 값: settings.XRAY_URL_PREFIX + "/" + 파일 이름  (예: /media/xray/3f2a....png)
"""
import io
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from PIL import Image, UnidentifiedImageError

from app.core.config import settings

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # 프로젝트 루트
UPLOAD_DIR = BASE_DIR / settings.XRAY_UPLOAD_DIR

# 확장자 -> 허용하는 content_type
ALLOWED_TYPES = {
    "jpg": {"image/jpeg"},
    "jpeg": {"image/jpeg"},
    "png": {"image/png"},
}
CHUNK_SIZE = 1024 * 1024  # 1MB 씩 읽어서 용량 확인

INVALID_TYPE_MESSAGE = "X-Ray 이미지는 jpg, jpeg, png 파일만 업로드할 수 있습니다."
TOO_LARGE_MESSAGE = (
    f"X-Ray 이미지는 {settings.XRAY_MAX_BYTES // (1024 * 1024)}MB 이하만 업로드할 수 있습니다."
)


async def save_xray_image(file: UploadFile) -> str:
    """이미지 형식·용량을 검사하고 저장한 뒤, DB 에 넣을 image_url 을 돌려준다.

    - 형식이 맞지 않거나 용량을 넘으면 400 (파일은 남기지 않음)
    - 이후 DB 저장이 실패하면 호출한 쪽에서 delete_xray_files([image_url]) 로 지운다.
    """
    extension = Path(file.filename or "").suffix.lower().lstrip(".")
    if extension not in ALLOWED_TYPES or file.content_type not in ALLOWED_TYPES[extension]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=INVALID_TYPE_MESSAGE)

    data = bytearray()
    while chunk := await file.read(CHUNK_SIZE):
        data.extend(chunk)
        if len(data) > settings.XRAY_MAX_BYTES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=TOO_LARGE_MESSAGE)
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=INVALID_TYPE_MESSAGE)
    # [8일차 RH-A] 확장자만 png 인 가짜 파일은 예측(REQ-PRED-001)에서 500 이 나므로 저장 전에 실제 이미지인지 확인한다.
    if not await run_in_threadpool(_is_real_image, bytes(data)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=INVALID_TYPE_MESSAGE)

    file_name = f"{uuid.uuid4().hex}.{extension}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    await run_in_threadpool((UPLOAD_DIR / file_name).write_bytes, bytes(data))
    return f"{settings.XRAY_URL_PREFIX}/{file_name}"


def _is_real_image(data: bytes) -> bool:
    """[8일차 RH-A] 파일 내용이 실제 JPEG 또는 PNG 이미지인지 Pillow 로 확인한다. (확장자만 바꾼 텍스트 파일 등 차단)"""
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
            return image.format in {"JPEG", "PNG"}
    except (UnidentifiedImageError, OSError, SyntaxError):
        return False


def delete_xray_files(image_urls: list[str]) -> None:
    """image_url 목록에 해당하는 파일을 지운다. 이미 없는 파일은 무시한다.

    URL 의 마지막 이름만 사용하므로 UPLOAD_DIR 밖의 파일은 지워지지 않는다.
    """
    for image_url in image_urls:
        file_name = Path(image_url).name
        if file_name:
            (UPLOAD_DIR / file_name).unlink(missing_ok=True)


def xray_path_from_url(image_url: str) -> Path:
    """[7일차] DB 의 image_url(/media/xray/<파일명>) → 실제 파일 경로(media/xray/<파일명>).

    delete_xray_files() 와 같이 URL 의 마지막 이름만 쓰므로 UPLOAD_DIR 밖의 파일은 가리키지 않는다.
    파일이 실제로 있는지는 호출한 쪽에서 path.is_file() 로 확인한다.
    """
    return UPLOAD_DIR / Path(image_url).name

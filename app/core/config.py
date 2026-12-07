from pydantic import field_validator
from pydantic_settings import BaseSettings

DEV_SECRET_KEY = "local-dev-only-secret-key-change-me-in-env"


class Settings(BaseSettings):
    DB_USER: str = "root"
    DB_PASSWORD: str = "password1234"
    DB_HOST: str = "localhost"
    DB_PORT: str = "3306"
    DB_NAME: str = "ai_health"

    # --- JWT 인증 (NFR-USER-001) ---
    # 실제 값은 .env 의 SECRET_KEY 로 덮어쓴다. (아래 기본값은 로컬 개발용이며 배포 환경에서 사용 금지)
    SECRET_KEY: str = DEV_SECRET_KEY
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # 액세스 토큰 30분
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7     # 리프레시 토큰 7일
    # 리프레시 토큰 쿠키의 Secure 옵션. HTTPS 로 배포할 때 .env 에서 True 로 바꾼다.
    COOKIE_SECURE: bool = False

    # --- API 성능 (NFR-USER-003) ---
    # User API 응답 시간 기준(초). 넘으면 서버 로그에 경고를 남긴다. (요청은 중단하지 않음)
    SLOW_API_THRESHOLD_SECONDS: float = 3.0

    # --- [6일차] X-Ray 이미지 저장 (REQ-MDR-001) ---
    # 서버가 실행되는 로컬 저장소에 저장한다. main.py 가 media/ 를 /media 로 서빙하므로
    # 파일은 media/xray/ 에, DB(xray_images.image_url)에는 /media/xray/<파일명> 을 저장한다.
    XRAY_UPLOAD_DIR: str = "media/xray"
    XRAY_URL_PREFIX: str = "/media/xray"
    XRAY_MAX_BYTES: int = 10 * 1024 * 1024  # 10MB

    @field_validator("SECRET_KEY", mode="before")
    @classmethod
    def _empty_secret_key_to_default(cls, value):
        # .env.example 을 그대로 복사해 SECRET_KEY= 가 비어 있으면 JWT 생성이 실패(500)하므로 개발용 기본값을 쓴다.
        if value is None or not str(value).strip():
            return DEV_SECRET_KEY
        return value

    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }


settings = Settings()

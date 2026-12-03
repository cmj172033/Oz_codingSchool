from typing import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
# declarative_base()는 SQLAlchemy 2.0에서 권장되지 않아 DeclarativeBase 사용함,
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


# SQLite 사용: 프로젝트 루트에 ai_health.db 파일로 생성됨
DATABASE_PREFIX = "sqlite+aiosqlite:///"
DATABASE_URI = f"./{settings.DB_NAME}.db"
DATABASE_URL = f"{DATABASE_PREFIX}{DATABASE_URI}"

# 비동기 엔진 생성
async_engine = create_async_engine(DATABASE_URL, echo=False, future=True)


# SQLite는 기본적으로 FK 제약(ON DELETE CASCADE / SET NULL)이 꺼져 있으므로 연결마다 켜줌
@event.listens_for(async_engine.sync_engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# 비동기 세션 팩토리 생성
AsyncSessionLocal = async_sessionmaker(bind=async_engine, autoflush=False, expire_on_commit=False)

# 모든 모델이 상속하는 공통 Base (모델 파일에서 Base를 새로 만들지 말 것)
class Base(DeclarativeBase):
    pass


# 세션 생성 함수
async def async_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as db:
        yield db

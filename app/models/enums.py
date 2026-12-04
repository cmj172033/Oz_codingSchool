import enum

# [5일차] 값(value)을 프론트엔드(static/*.js, templates/*.html)가 보내고 받는 문자열에 맞춤.
# - API 요청/응답(JSON)에는 값(value)이 쓰이고, DB에는 SQLAlchemy Enum 기본 동작대로 이름(name)이 저장된다.
# - 이름(M, DEV, PENDING ...)은 그대로 두었으므로 DB 구조와 기존 데이터는 바뀌지 않는다.


class Gender(str, enum.Enum):
    M = "male"    # 남성
    F = "female"  # 여성


class Role(str, enum.Enum):
    PENDING = "pending"  # 권한 부여 대기 (회원가입 직후 기본값)
    STAFF = "staff"      # 폐렴 추적 관련 데이터 CRUD 허용
    ADMIN = "admin"      # 전체 데이터 CRUD 허용


class Department(str, enum.Enum):
    MEDICAL = "medical team"  # 의료진
    DEV = "developer"         # 개발팀
    RESEARCH = "researcher"   # 연구진

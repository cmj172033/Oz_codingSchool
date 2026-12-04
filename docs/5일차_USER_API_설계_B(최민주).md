# 5일차 UserAPI 설계 - B (회원가입 · 로그인)

담당: cmj172033 · 파일: `apis/auth.py`, `schemas/auth.py`
공통 prefix: `/api/v1/users`

> 문서에서 이미 정해진 내용은 채워 두었고, `✏️ 직접 작성` 표시는 직접 정해서 채우는 칸입니다.

---

## 1. 회원가입 (REQ-USER-001)

### 개요
- `POST /api/v1/users/signup`
- 이메일, 비밀번호, 이름, 부서, 성별, 휴대폰으로 가입한다.
- 이메일·휴대폰 중복을 검사하고, 비밀번호는 해싱해서 저장한다.
- 가입 직후 권한(role)은 `PENDING`이다.

### 요청 (JSON body)

| 필드 | 타입 | 설명 |
|---|---|---|
| email | string | 이메일 (중복 불가) |
| password | string | 대문자·소문자·숫자·특수문자 각 1개 이상, 8자 이상 |
| name | string | 이름 |
| phone_number | string | 하이픈 없이 숫자만 (중복 불가) |
| department | string | `developer` / `medical team` / `researcher` |
| gender | string | `male` / `female` |

### 응답

성공: ✏️ 직접 작성 (상태코드는? 돌려줄 body는? A가 만드는 `UserResponse`를 쓸지 생각해 보기)

실패:

| 상태코드 | 상황 | detail (한국어) |
|---|---|---|
| 400 | 비밀번호 규칙 위반 | ✏️ 직접 작성 |
| 409 | 이메일 또는 휴대폰 중복 | ✏️ 직접 작성 |
| 422 | 필수값 누락, 허용되지 않은 부서/성별 | FastAPI 기본 |

### 비고
- 응답에 `hashed_password`는 절대 포함하지 않는다.
- ✏️ 직접 작성 (더 적고 싶은 내용)

---

## 2. 로그인 (REQ-USER-002)

### 개요
- `POST /api/v1/users/login`
- 이메일과 비밀번호로 로그인하고 토큰을 발급한다.
- Swagger의 Authorize 버튼과 연동된다 (`OAuth2PasswordBearer`).

### 요청 (form 데이터, JSON 아님)

| 필드 | 타입 | 설명 |
|---|---|---|
| username | string | 이메일 값을 넣는다 |
| password | string | 비밀번호 |

### 응답

성공 (200):
- body: ✏️ 직접 작성 (프론트가 기대하는 키 이름은 문서 3페이지 표에 있음)
- 쿠키: `refresh_token` (HttpOnly, 7일)
- access 토큰 유효 시간: 30분, payload는 `{"sub": str(user_id)}`만

실패:

| 상태코드 | 상황 | detail (한국어) |
|---|---|---|
| 401 | 이메일 없음 또는 비밀번호 불일치 | ✏️ 직접 작성 |
| 403 | 비활성(`is_active=False`) 계정 | ✏️ 직접 작성 |

### 비고
- 이메일이 없는 경우와 비밀번호가 틀린 경우의 detail을 다르게 할지 같게 할지 ✏️ 직접 정하기

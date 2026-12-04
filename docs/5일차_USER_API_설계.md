# 5일차 USER API 설계

> 흉부 X-Ray AI 진단 서비스 · User API 명세 (REQ-USER-001 ~ 009, NFR-USER-001 ~ 003)
> 작성: A roberthoh-hub · B cmj172033(팀장) · C vancouver1126 · D Chae-Eun Seo
> 기준: 공통 기반(PR #21, `main`·`dev` c1ad37d), 프론트엔드 `static/apis.js`

---

## 목차

| 순서 | 요구사항 | 구분 | API | 담당 |
| ---- | -------- | ---- | --- | ---- |
| 1 | REQ-USER-001 회원가입 | 기능 | `POST /api/v1/users/signup` | B |
| 2 | REQ-USER-002 로그인 | 기능 | `POST /api/v1/users/login` | B |
| 3 | NFR-USER-001 인증/인가 (토큰 재발급) | 비기능 | `POST /api/v1/users/refresh` | A |
| 4 | REQ-USER-003 로그아웃 | 기능 | `POST /api/v1/users/logout` | A |
| 5 | REQ-USER-004 회원 목록 조회 | 기능 | `GET /api/v1/admin/users` | D |
| 6 | REQ-USER-005 회원 권한 변경 | 기능 | `PATCH /api/v1/admin/users/role` | D |
| 7 | REQ-USER-006 마이페이지 조회 | 기능 | `GET /api/v1/users/me` | C |
| 8 | REQ-USER-007 회원 정보 수정 | 기능 | `PATCH /api/v1/users/me` | C |
| 9 | REQ-USER-008 비밀번호 변경 | 기능 | `PATCH /api/v1/users/me/password` | C |
| 10 | REQ-USER-009 회원 탈퇴 | 기능 | `DELETE /api/v1/users/me` | C |
| - | NFR-USER-002 비밀번호 입력 보안 | 비기능 | 해당 없음 (화면: login, signup, my-page 템플릿) | 미정 |
| 11 | NFR-USER-003 API 성능 (3초 이내) | 비기능 | 모든 User API에 적용 (측정: `X-Process-Time` 헤더) | A |

---

## 0. 공통 설계 규칙

### 0-1. 기본 정보

| 항목 | 내용 |
| ---- | ---- |
| Base URL | `/api/v1/users` (A·B·C), `/api/v1/admin` (D) |
| 인증 방식 | JWT. `Authorization: Bearer <access_token>` 헤더 (`OAuth2PasswordBearer`, tokenUrl `/api/v1/users/login`) |
| Access Token | 30분, 응답 body로 전달 |
| Refresh Token | 7일, HttpOnly 쿠키 `refresh_token` (Path `/api/v1/users`, SameSite lax) |
| JWT payload | 사용자 정보는 `sub`(user_id)만 저장. 그 밖에 토큰 정보인 `type`(access/refresh), `iat`(발급 시각), `exp`(만료 시각) |
| 탈퇴 회원 토큰 차단 | 토큰의 `iat`가 회원의 `created_at`보다 이르면 401 (탈퇴 회원의 id가 재사용돼도 옛 토큰은 통과하지 못함, 쟁점 5) |
| 비밀번호 저장 | Argon2 해시(`pwdlib`). 평문과 `hashed_password`는 응답에 절대 포함하지 않음 |
| 공통 의존성 | `app/core/dependencies.py`의 `DbSession`, `CurrentUser`, `AdminUser` |
| API 응답 시간 | 모든 User API 3초 이내 (NFR-USER-003) |

### 0-2. 공통 응답 스키마 `UserResponse` (`app/schemas/user.py`)

```python
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str | None
    name: str | None
    department: Department
    gender: Gender
    phone_number: str | None
    role: Role
    is_active: bool
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| id | integer | 회원 고유 ID |
| email | string | 이메일 |
| name | string | 이름 |
| department | string | `developer` \| `medical team` \| `researcher` |
| gender | string | `male` \| `female` |
| phone_number | string | 하이픈 없는 숫자 문자열 |
| role | string | `pending`(대기자) \| `staff`(스태프) \| `admin`(어드민) |
| is_active | boolean | 계정 활성화 여부 |

- `created_at`, `updated_at`은 DB가 자동으로 관리하며 응답에 포함하지 않는다.

### 0-3. Enum 값 (`app/models/enums.py`)

| Enum | API 값 (value) | DB 저장 값 (name) |
| ---- | -------------- | ----------------- |
| Gender | `male`, `female` | `M`, `F` |
| Department | `developer`, `medical team`, `researcher` | `DEV`, `MEDICAL`, `RESEARCH` |
| Role | `pending`, `staff`, `admin` | `PENDING`, `STAFF`, `ADMIN` |

- 요청과 응답 JSON에는 값(value)을 쓴다. DB에는 이름(name)이 저장된다.

### 0-4. 오류 응답 형식과 공통 상태 코드

- 오류 응답은 `{"detail": "한국어 메시지"}` 형식이다. 422는 FastAPI 기본 형식(`detail` 배열)을 따른다.
- 인증이 필요한 API는 공통 의존성이 아래 응답을 자동으로 보낸다.

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | 토큰 없음·만료·위조, 토큰의 회원이 없음, 회원 가입 전에 발급된 토큰(`iat` < `created_at`) | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 403 | 관리자 API에 관리자가 아닌 회원이 접근 | `관리자 권한이 필요합니다.` |

- **400 사용 규칙:** 400은 API마다 상황에 맞는 `detail` 메시지로 쓴다. 단, 비밀번호 변경 API의 400은 비밀번호 규칙 위반에만 쓴다. (쟁점 4 반영)
  - 비밀번호 변경 화면은 400을 받으면 메시지와 상관없이 비밀번호 규칙 안내를 띄운다. 그래서 현재 비밀번호 불일치는 403으로 보낸다.
  - 회원가입 화면은 400 메시지에 "비밀번호"라는 단어가 있으면 규칙 안내로 바꾼다. 그래서 비밀번호와 관련 없는 400 메시지에는 "비밀번호"를 넣지 않는다.
  - 권한 변경과 정보 수정 화면은 400의 `detail`을 그대로 보여 준다.
- 비밀번호 규칙 위반 문구는 프론트엔드가 그대로 찾아 쓰므로 정확히 이 문장을 사용한다: `비밀번호는 대소문자, 특수문자, 숫자를 각 1개씩 포함한 8자리 이상이어야 합니다.`
- 프론트엔드는 401을 받으면 토큰 재발급을 시도하고 실패하면 로그아웃시킨다(로그인 API 제외). 401은 토큰 문제에만 사용한다.

### 0-5. 테스트용 Admin 계정

DB는 각자 로컬(`ai_health.db`)이므로 회원가입 후 각자 아래 명령으로 권한을 바꾼다. DB에는 이름이 저장되므로 대문자 `ADMIN`을 쓴다.

```bash
sqlite3 ai_health.db "UPDATE users SET role='ADMIN' WHERE email='내이메일@example.com';"
```

---

## 1. 회원가입 API (REQ-USER-001) — B · cmj172033

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 회원가입 API |
| 설명 | 사내 의료인, 개발·연구 실무진이 이메일, 비밀번호, 이름, 부서, 성별, 휴대폰 번호로 가입한다. 이메일·휴대폰 중복을 검사하고 비밀번호는 해싱해서 저장한다. |
| 엔드포인트(Endpoint) | `/api/v1/users/signup` |
| 메서드(Method) | `POST` |
| 인증 필요 여부 | N |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Content-Type | application/json | JSON 요청 본문 |

#### 본문 필드

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| email | string | Y | 이메일 (중복 불가) |
| password | string | Y | 대문자·소문자·숫자·특수문자 각 1개 이상, 8자 이상 |
| name | string | Y | 이름 |
| phone_number | string | Y | 하이픈 없이 숫자만 (중복 불가) |
| department | string | Y | `developer` \| `medical team` \| `researcher` |
| gender | string | Y | `male` \| `female` |

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 | 설명 |
| --------------- | ---- | ---- | ---- |
| 없음 | - | N | 쿼리 파라미터를 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 201 Created · 공통 `UserResponse`

```json
{
  "id": 1,
  "email": "example@example.com",
  "name": "홍길동",
  "department": "developer",
  "gender": "male",
  "phone_number": "01012345678",
  "role": "pending",
  "is_active": true
}
```

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 400 | 비밀번호 규칙 위반 | `비밀번호는 대소문자, 특수문자, 숫자를 각 1개씩 포함한 8자리 이상이어야 합니다.` |
| 409 | 이메일 중복 | `이미 가입된 이메일입니다.` |
| 409 | 휴대폰 번호 중복 | `이미 등록된 휴대폰 번호입니다.` |
| 422 | 필수값 누락, 허용되지 않은 부서·성별 | FastAPI 기본 형식 |

### 4. 비고

- 가입 직후 권한(role)은 `pending`(대기자)이다. User 모델의 `role`에는 기본값이 없으므로 코드에서 `Role.PENDING`을 직접 지정한다.
- 응답에 `hashed_password`는 절대 포함하지 않는다.
- 비밀번호 규칙 위반은 422가 아니라 400으로 응답한다. 프론트엔드가 400일 때 안내 문구를 보여 준다.

---

## 2. 로그인 API (REQ-USER-002) — B · cmj172033

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 로그인 API |
| 설명 | 이메일과 비밀번호로 로그인하고 액세스 토큰과 리프레시 토큰을 발급한다. Swagger의 Authorize 버튼과 연동된다. |
| 엔드포인트(Endpoint) | `/api/v1/users/login` |
| 메서드(Method) | `POST` |
| 인증 필요 여부 | N |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Content-Type | multipart/form-data 또는 application/x-www-form-urlencoded | form 데이터 (JSON 아님). 프론트엔드는 FormData로 보낸다 |

#### 본문 필드 (form)

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| username | string | Y | 이메일 값을 넣는다 |
| password | string | Y | 비밀번호 |

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 | 설명 |
| --------------- | ---- | ---- | ---- |
| 없음 | - | N | 쿼리 파라미터를 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 200 OK

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| access_token | string | 액세스 토큰 (30분 유효). 프론트엔드가 이 키 이름을 사용한다 |
| token_type | string | 항상 `bearer` |

#### 응답 Headers

| Key | 예시 값 | 설명 |
| --- | ------- | ---- |
| Set-Cookie | `refresh_token=<JWT>; HttpOnly; Max-Age=604800; Path=/api/v1/users; SameSite=lax` | 7일 유효 리프레시 토큰 |

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | 이메일이 없거나 비밀번호 불일치 | `이메일 또는 비밀번호가 일치하지 않습니다.` |
| 403 | 비활성(`is_active=false`) 계정 | `비활성화된 사용자입니다.` |
| 422 | username 또는 password 누락 | FastAPI 기본 형식 |

### 4. 비고

- 이메일이 없는 경우와 비밀번호가 틀린 경우의 detail을 같게 한다. 어느 쪽이 틀렸는지 알려 주면 가입된 이메일을 추측할 수 있기 때문이다.
- 토큰은 `create_access_token`, `create_refresh_token`, 쿠키는 `set_refresh_token_cookie`(`app/core/security.py`)로 만든다. 그래야 재발급 API와 쿠키 이름·경로가 맞는다.
- 프론트엔드는 로그인 API의 401을 토큰 재발급 대상으로 보지 않고 로그인 실패 메시지를 보여 준다.

---

## 3. 액세스 토큰 재발급 API (NFR-USER-001) — A · roberthoh-hub

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 액세스 토큰 재발급 API |
| 설명 | 액세스 토큰이 만료되면, HttpOnly 쿠키에 담긴 리프레시 토큰을 검증해 새 액세스 토큰을 발급한다. |
| 엔드포인트(Endpoint) | `/api/v1/users/refresh` |
| 메서드(Method) | `POST` |
| 인증 필요 여부 | N (액세스 토큰 불필요, 리프레시 토큰 쿠키 필요) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Cookie | `refresh_token=<JWT>` | 로그인 시 발급된 리프레시 토큰. 브라우저가 자동으로 전송한다 |
| Content-Type | application/json | 프론트엔드가 보내는 값. 본문은 사용하지 않는다 |

#### 본문 필드

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| - | - | - | 요청 본문을 사용하지 않음 |

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 | 설명 |
| --------------- | ---- | ---- | ---- |
| 없음 | - | N | 쿼리 파라미터를 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 200 OK

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| access_token | string | 새로 발급된 액세스 토큰 (30분 유효) |
| token_type | string | 토큰 인증 방식, 항상 `bearer` |

#### 실패

- 401 Unauthorized

```json
{
  "detail": "로그인이 만료되었습니다. 다시 로그인해 주세요."
}
```

| 발생하는 경우 |
| ------------- |
| `refresh_token` 쿠키가 없음 (로그아웃했거나 로그인한 적 없음) |
| 리프레시 토큰이 만료됨 (7일 경과) |
| 토큰이 위조되었거나 형식이 잘못됨 |
| 리프레시 토큰이 아닌 액세스 토큰을 쿠키로 보냄 |
| 토큰의 회원이 존재하지 않음 (탈퇴) |
| 회원 계정이 비활성화됨 (`is_active = false`) |
| 회원 가입 전에 발급된 토큰 (`iat` < `created_at`, 탈퇴 회원의 id 재사용) |

- 보안을 위해 실패 이유를 구분하지 않고 같은 메시지를 보낸다.

### 4. 비고

- 액세스 토큰 유효기간은 30분, 리프레시 토큰 유효기간은 7일이다.
- 리프레시 토큰은 재발급하지 않는다. 로그인 후 7일이 지나면 401을 받아 재로그인해야 한다.
- 프론트엔드(`static/apis.js`)는 API에서 401을 받으면 이 API를 자동으로 호출하고, 성공하면 원래 요청을 다시 보낸다. 이 API도 401이면 로그아웃 후 로그인 페이지로 이동한다.
- 토큰은 DB에 저장하지 않는다(stateless). 대신 재발급할 때 DB에서 회원 존재 여부, 활성 상태, 토큰 발급 시각(`iat`)이 회원 가입 시각(`created_at`) 이후인지를 확인한다.

---

## 4. 로그아웃 API (REQ-USER-003) — A · roberthoh-hub

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 로그아웃 API |
| 설명 | 로그인 유저가 헤더의 로그아웃 버튼으로 로그아웃한다. 서버는 리프레시 토큰 쿠키를 삭제한다. |
| 엔드포인트(Endpoint) | `/api/v1/users/logout` |
| 메서드(Method) | `POST` |
| 인증 필요 여부 | N (액세스 토큰을 검사하지 않음, 비고 참고) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Cookie | `refresh_token=<JWT>` | 있으면 삭제 대상. 브라우저가 자동으로 전송한다. 없어도 된다 |
| Authorization | `Bearer <access_token>` | 프론트엔드가 보내지만 서버는 검사하지 않는다. 없어도 된다 |

#### 본문 필드

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| - | - | - | 요청 본문을 사용하지 않음 |

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 | 설명 |
| --------------- | ---- | ---- | ---- |
| 없음 | - | N | 쿼리 파라미터를 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 200 OK

```json
{
  "detail": "로그아웃되었습니다."
}
```

#### 응답 Headers

| Key | 예시 값 | 설명 |
| --- | ------- | ---- |
| Set-Cookie | `refresh_token=""; Max-Age=0; HttpOnly; Path=/api/v1/users; SameSite=lax` | 리프레시 토큰 쿠키를 즉시 만료시켜 삭제 |

#### 실패

- 없음. 토큰이 없거나 만료되어도 항상 200을 응답한다.

### 4. 비고

- **액세스 토큰을 검사하지 않는 이유:** 프론트엔드는 회원 탈퇴 직후와 리프레시 토큰 만료 시 `logout()`을 호출한다. 이때 로그아웃 API가 401을 보내면 "401 → 재발급 시도 → 실패 → 다시 로그아웃"이 끝없이 반복된다.
- 서버는 리프레시 토큰 쿠키만 삭제한다. 액세스 토큰은 프론트엔드가 `localStorage`에서 지운다.
- 서버가 액세스 토큰을 강제로 무효화할 수는 없다(stateless). 이미 발급된 액세스 토큰은 남은 시간(최대 30분) 동안 유효하다.
- 헤더의 로그아웃 버튼과 로그아웃 후 로그인 페이지 이동은 프론트엔드(`static/app.js`)에 이미 구현되어 있다.

---

## 5. 회원 목록 조회 API (REQ-USER-004) — D · Chae-Eun Seo

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 회원 목록 조회 API |
| 설명 | 관리자(Admin) 권한 사용자가 전체 회원 목록을 조회하며, 이메일·이름 검색 및 부서별 필터링을 수행한다. |
| 엔드포인트(Endpoint) | `/api/v1/admin/users` |
| 메서드(Method) | `GET` |
| 인증 필요 여부 | Y (Admin 권한 필수) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | 관리자(Admin) 계정의 유효한 액세스 토큰 |

#### 본문 필드

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| 없음 | - | N | `GET` 요청이므로 요청 본문을 사용하지 않음 |

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| --------------- | ---- | ------------ | ---- |
| query | string | N | 이메일 또는 이름 검색어 (앞뒤 공백 제거 후 대소문자 무관 부분 일치 검색) |
| department | string | N | 부서 필터 (`developer`, `medical team`, `researcher` 중 택 1) |

### 3. 응답(Response)

#### 성공

- 200 OK · `UserResponse` 배열

```json
[
  {
    "id": 1,
    "email": "doctor@hospital.com",
    "name": "김의사",
    "department": "medical team",
    "gender": "female",
    "phone_number": "01012345678",
    "role": "staff",
    "is_active": true
  }
]
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| [].id | integer | 회원 고유 ID |
| [].email | string | 회원 이메일 |
| [].name | string | 회원 이름 |
| [].department | string | 소속 부서 (`developer` \| `medical team` \| `researcher`) |
| [].gender | string | 성별 (`male` \| `female`) |
| [].phone_number | string | 휴대폰 번호 (하이픈 제외 숫자 문자열) |
| [].role | string | 회원 권한 (`pending` \| `staff` \| `admin`) |
| [].is_active | boolean | 계정 활성화 여부 |

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | 토큰 누락, 변조 또는 만료 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | 관리자가 아닌 회원 | `관리자 권한이 필요합니다.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 422 | 허용되지 않은 `department` 값 | FastAPI 기본 형식 (아래 예시) |

```json
{
  "detail": [
    {
      "loc": ["query", "department"],
      "msg": "Input should be 'developer', 'medical team' or 'researcher'",
      "type": "enum"
    }
  ]
}
```

### 4. 비고

- JWT 액세스 토큰 검증과 `admin` 권한 확인은 공통 `AdminUser` 의존성으로 처리하고, 공통 `UserResponse` 형태로 반환한다. 응답에 `hashed_password`는 절대 포함하지 않는다.
- `query`와 `department`가 모두 전달되면 AND 조건으로 필터링하고, 둘 다 생략되면 전체 회원 목록을 반환한다.
- 조건에 맞는 회원이 없어도 404가 아니라 **200 OK와 빈 배열(`[]`)**을 반환한다.
- 권한 변경 후 다시 조회해도 순서가 바뀌지 않도록 기본 정렬은 회원 고유 `id` 오름차순이다.
- NFR-USER-003에 따라 최대 3초 이내에 응답한다.

---

## 6. 회원 권한 변경 API (REQ-USER-005) — D · Chae-Eun Seo

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 회원 권한 변경 API |
| 설명 | 관리자(Admin) 권한 사용자가 특정 회원의 권한(`pending`, `staff`, `admin`)을 변경한다. |
| 엔드포인트(Endpoint) | `/api/v1/admin/users/role` |
| 메서드(Method) | `PATCH` |
| 인증 필요 여부 | Y (Admin 권한 필수) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | 관리자(Admin) 계정의 유효한 액세스 토큰 |
| Content-Type | application/json | JSON 요청 본문 |

#### 본문 필드

```json
{
  "user_id": 2,
  "new_role": "staff"
}
```

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| user_id | integer | Y | 권한을 변경할 대상 회원의 고유 ID |
| new_role | string | Y | 변경할 권한 (`pending` \| `staff` \| `admin`) |

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| --------------- | ---- | ------------ | ---- |
| 없음 | - | N | 쿼리 파라미터를 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 200 OK · 권한이 변경된 회원의 `UserResponse`

```json
{
  "id": 2,
  "email": "dev@hospital.com",
  "name": "이개발",
  "department": "developer",
  "gender": "male",
  "phone_number": "01098765432",
  "role": "staff",
  "is_active": true
}
```

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 400 | 관리자가 자기 자신의 권한을 변경하려 함 (400 사용 규칙 0-4) | `자기 자신의 권한은 변경할 수 없습니다.` |
| 401 | 토큰 누락, 변조 또는 만료 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | 관리자가 아닌 회원 | `관리자 권한이 필요합니다.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | `user_id`에 해당하는 회원이 없음 | `해당 사용자를 찾을 수 없습니다.` |
| 422 | 필수 값 누락 또는 허용되지 않은 `new_role` 값 | FastAPI 기본 형식 (아래 예시) |

```json
{
  "detail": [
    {
      "loc": ["body", "new_role"],
      "msg": "Input should be 'pending', 'staff' or 'admin'",
      "type": "enum"
    }
  ]
}
```

### 4. 비고

- 프론트엔드(`static/apis.js`) 요청 규격에 맞춰 한 번에 한 명씩(`user_id`, `new_role`) 변경한다.
- 관리자가 0명이 되는 상황을 막기 위해, 로그인한 관리자 본인의 `user_id`를 대상으로 하면 400을 반환한다. (프론트엔드도 본인 행의 권한 선택을 비활성화한다.)
- 이미 같은 권한(`role == new_role`)이면 오류 없이 200 OK와 현재 회원 정보를 반환한다(멱등성).
- 권한별 서비스 접근 범위:
  - `pending`: 대기자 (마이페이지 외 모든 서비스 접근 불가)
  - `staff`: 스태프 (내부 직원, 흉부 X-ray 관련 읽기·쓰기·수정 가능)
  - `admin`: 어드민 (시스템 관리자, 모든 데이터 접근 가능)
- NFR-USER-003에 따라 최대 3초 이내에 응답한다.

---

## 7. 마이페이지 조회 API (REQ-USER-006) — C · vancouver1126

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 마이페이지 조회 API |
| 설명 | 로그인한 사용자가 본인의 회원 정보를 조회한다. |
| 엔드포인트(Endpoint) | `/api/v1/users/me` |
| 메서드(Method) | `GET` |
| 인증 필요 여부 | Y |
| CRUD | Read |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer <access_token>` | 로그인한 사용자의 액세스 토큰 |

#### 본문 필드 · 쿼리 파라미터 · 경로 파라미터

- 없음

### 3. 응답(Response)

#### 성공

- 200 OK · 공통 `UserResponse`

```json
{
  "id": 1,
  "email": "example@example.com",
  "name": "홍길동",
  "phone_number": "01012345678",
  "gender": "male",
  "department": "researcher",
  "role": "staff",
  "is_active": true
}
```

#### 실패

| 상태 코드 | 상황 |
| --------- | ---- |
| 401 | 인증 정보가 없거나 유효하지 않음 (공통 규칙 0-4) |
| 403 | 비활성화된 계정 (공통 규칙 0-4) |

### 4. 비고

- 처리 순서: 액세스 토큰 검증 → 토큰에서 사용자 ID 확인 → `users` 테이블에서 조회 → `UserResponse`로 반환.
- 공통 `CurrentUser`(`get_current_user`) 의존성을 사용하며, 다른 사용자의 정보는 조회할 수 없다.
- 요구사항의 화면 표시 항목은 이름, 이메일, 부서, 성별, 전화번호, 권한 6개다. API는 공통 `UserResponse`의 8개 필드를 반환하고, 화면에는 6개 항목을 표시한다.

---

## 8. 회원 정보 수정 API (REQ-USER-007) — C · vancouver1126

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 회원 정보 수정 API |
| 설명 | 로그인한 사용자가 본인의 부서와 전화번호를 부분 수정(Partial)한다. |
| 엔드포인트(Endpoint) | `/api/v1/users/me` |
| 메서드(Method) | `PATCH` |
| 인증 필요 여부 | Y |
| CRUD | Update |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer <access_token>` | 로그인한 사용자의 액세스 토큰 |
| Content-Type | application/json | JSON 요청 본문 |

#### 본문 필드

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| department | string | N | 변경할 부서 (`developer` \| `medical team` \| `researcher`) |
| phone_number | string | N | 변경할 전화번호 (하이픈 없이 숫자) |

두 필드 중 최소 하나를 요청에 포함한다.

```json
{
  "department": "medical team",
  "phone_number": "01098765432"
}
```

### 3. 응답(Response)

#### 성공

- 200 OK · 수정된 회원의 `UserResponse`

```json
{
  "id": 1,
  "email": "example@example.com",
  "name": "홍길동",
  "phone_number": "01098765432",
  "gender": "male",
  "department": "medical team",
  "role": "staff",
  "is_active": true
}
```

#### 실패

| 상태 코드 | 상황 |
| --------- | ---- |
| 400 | 수정할 항목이 없는 경우 (400 사용 규칙 0-4, 메시지 예: `수정할 항목이 없습니다.`) |
| 401 | 인증 실패 (공통 규칙 0-4) |
| 403 | 비활성화된 계정 (공통 규칙 0-4) |
| 409 | 다른 회원의 전화번호와 중복 |
| 422 | 입력 데이터 형식 오류 (허용되지 않은 부서 등) |

### 4. 비고

- 처리 순서: 토큰 검증 → 현재 사용자 확인 → 부서·전화번호 유효성 검증 → 전화번호 중복 확인 → 요청에 포함된 필드만 수정(`model_dump(exclude_unset=True)`) → 저장 → 수정된 정보 반환.
- 부서와 전화번호만 수정할 수 있다. 이름, 이메일, 성별, 권한은 수정할 수 없다.
- 요청하지 않은 필드는 기존 값을 유지한다.
- 전화번호는 DB에서 Unique 제약조건을 가진다.

---

## 9. 비밀번호 변경 API (REQ-USER-008) — C · vancouver1126

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 비밀번호 변경 API |
| 설명 | 기존 비밀번호를 검증한 후 새 비밀번호로 변경한다. |
| 엔드포인트(Endpoint) | `/api/v1/users/me/password` |
| 메서드(Method) | `PATCH` |
| 인증 필요 여부 | Y |
| CRUD | Update |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer <access_token>` | 로그인한 사용자의 액세스 토큰 |
| Content-Type | application/json | JSON 요청 본문 |

#### 본문 필드

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| current_password | string | Y | 기존 비밀번호 |
| new_password | string | Y | 새 비밀번호 |

```json
{
  "current_password": "OldPassword123!",
  "new_password": "NewPassword456!"
}
```

(요청 예시의 비밀번호는 가상 데이터)

### 3. 응답(Response)

#### 성공

- 200 OK

```json
{
  "detail": "비밀번호가 변경되었습니다."
}
```

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 400 | 새 비밀번호 정책 위반 | `비밀번호는 대소문자, 특수문자, 숫자를 각 1개씩 포함한 8자리 이상이어야 합니다.` |
| 401 | 인증 실패 (공통 규칙 0-4) | |
| 403 | 현재 비밀번호 불일치 | `현재 비밀번호가 일치하지 않습니다.` |
| 403 | 비활성화된 계정 (공통 규칙 0-4) | `비활성화된 사용자입니다.` |
| 422 | 필수 입력값 누락 또는 데이터 타입 오류 | FastAPI 기본 형식 |

### 4. 비고

- 처리 순서: 토큰 검증 → 현재 사용자 확인 → 기존 비밀번호를 `hashed_password`와 검증(불일치 시 403) → 새 비밀번호 정책 검증(위반 시 400) → 해싱 → `hashed_password` 업데이트 후 Commit → `detail` 키로 완료 응답(200).
- 비밀번호는 8자 이상, 대문자·소문자·숫자·특수문자를 각각 1개 이상 포함해야 한다.
- 공통 `security.py`의 `verify_password`, `hash_password`를 사용한다. 원본 비밀번호는 DB에 저장하지 않는다.
- 프론트엔드는 비밀번호 변경 화면에서 400 응답을 비밀번호 규칙 위반으로 안내하므로, 기존 비밀번호 불일치는 403으로 구분한다. (쟁점 1 반영)
- 성공 응답의 키는 다른 API와 같이 `detail`로 통일한다. (쟁점 2 반영)
- 비밀번호 변경 후 기존 토큰의 무효화 여부는 팀 협의가 필요하다. (결정 5 추천안: 유지)

---

## 10. 회원 탈퇴 API (REQ-USER-009) — C · vancouver1126

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 회원 탈퇴 API |
| 설명 | 로그인한 사용자의 계정과 개인정보를 즉시 삭제하고, 환자의 의료 데이터는 보존한다. (팀 최종 승인 전 설계안) |
| 엔드포인트(Endpoint) | `/api/v1/users/me` |
| 메서드(Method) | `DELETE` |
| 인증 필요 여부 | Y |
| CRUD | Delete |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer <access_token>` | 로그인한 사용자의 액세스 토큰 |

#### 본문 필드 · 쿼리 파라미터 · 경로 파라미터

- 없음

### 3. 응답(Response)

#### 성공

- 204 No Content (응답 본문 없음)

#### 실패

| 상태 코드 | 상황 |
| --------- | ---- |
| 401 | 인증 실패 또는 존재하지 않는 회원 (공통 규칙 0-4) |
| 403 | 비활성화된 계정 (공통 규칙 0-4) |
| 500 | 탈퇴 처리 중 서버 오류 |

- `ON DELETE SET NULL` 정책을 유지하는 설계안에서는 X-ray 업로드 기록 때문에 참조 무결성 충돌이 생기지 않으므로 409를 제외한다. 다른 FK 제약조건 확인과 팀 최종 승인 후 확정한다. (쟁점 3 반영)

### 4. 비고

- 처리 순서: 토큰 검증 → 현재 사용자 확인 → 연결된 데이터와 FK 관계 확인 → `users` 행 Hard Delete → `ON DELETE SET NULL`로 `xray_images.uploader_id`가 NULL로 변경 → Commit(실패 시 Rollback) → `delete_refresh_token_cookie()`로 리프레시 토큰 쿠키 제거 → 204 반환. 클라이언트는 액세스 토큰과 로그인 상태를 정리한다.
- 요구사항에 따라 회원 계정과 개인정보는 즉시 Hard Delete한다. 환자의 의료 데이터는 회원 개인의 계정 데이터와 구분해서 보존한다.
- 기존 `xray_images.uploader_id`의 `ON DELETE SET NULL` 정책을 유지한다. SQLite 외래키 활성화(`PRAGMA foreign_keys=ON`, `databases.py`에서 연결마다 적용)와 실제 DB 제약조건을 확인한다.
- 탈퇴한 사용자의 기존 토큰으로는 API 접근과 재발급이 불가능해야 한다. 공통 인증과 재발급 API는 DB에서 회원 존재 여부를 확인하므로 401이 된다. 단, 쿠키 제거만으로 이미 발급된 JWT 자체가 무효화되지는 않는다.
- **삭제된 ID 재사용 대응(쟁점 5 반영):** SQLite는 가장 큰 id의 회원이 삭제되면 다음 가입자에게 같은 id를 다시 준다(테스트로 확인). 공통 인증과 재발급 API는 토큰의 발급 시각(`iat`)이 회원의 가입 시각(`created_at`)보다 이르면 401을 보낸다. 그래서 탈퇴 회원의 남은 토큰은 같은 id의 새 회원으로 인증되지 않는다. C의 코드는 바꿀 필요가 없다.
- 회원 탈퇴 테스트는 전체 API 테스트 중 마지막으로 진행한다.

#### 회원 탈퇴 데이터 처리 범위 (설계안, 팀 최종 승인 필요)

| 대상 | 처리 정책 |
| ---- | --------- |
| `users` | 탈퇴 회원 행과 해당 행의 개인정보 Hard Delete |
| `patients` | 보존 |
| `medical_records` | 보존 |
| `xray_images` | 영상과 영상 기록 보존, 탈퇴 회원의 `uploader_id`만 NULL 처리 |
| `ai_analysis_results` | 보존 |
| Refresh Token 쿠키 | 공통 함수로 제거 |
| Access Token | 클라이언트에서 제거, 서버 인증 시 탈퇴 회원 접근 차단 |

의료진 등 서비스 이용자가 탈퇴해도 환자의 의료 데이터가 삭제되지 않도록 기존 DB 설계를 유지하는 방향이다.

#### C 담당 테스트 시나리오 (아직 실행 전)

| Test ID | 테스트 항목 | 기대 결과 |
| ------- | ----------- | --------- |
| TC-C-001 | 정상 토큰으로 회원 정보 조회 | 200 |
| TC-C-002 | 인증 토큰 없이 조회 | 401 |
| TC-C-003 | 부서만 수정 | 200, 전화번호 유지 |
| TC-C-004 | 전화번호만 수정 | 200, 부서 유지 |
| TC-C-005 | 중복 전화번호로 변경 | 409 |
| TC-C-006 | 허용되지 않은 부서 입력 | 422 |
| TC-C-007 | 권한 변경 요청 | 변경 차단 |
| TC-C-008 | 정상 비밀번호 변경 | 200, `detail` 키 반환 |
| TC-C-009 | 기존 비밀번호 불일치 | 403, 현재 비밀번호 불일치 안내 |
| TC-C-010 | 새 비밀번호 정책 위반 | 400 |
| TC-C-011 | 변경된 비밀번호로 로그인 | 로그인 성공 |
| TC-C-012 | 회원 탈퇴 | 204 |
| TC-C-013 | 탈퇴 후 기존 계정으로 로그인 | 로그인 실패 |
| TC-C-014 | 탈퇴 후 기존 토큰 사용 | 인증 실패 |
| TC-C-015 | API 응답 시간 측정 | 3초 이내 |
| TC-C-016 | X-ray 업로드 이력이 있는 회원 탈퇴 | 204, 회원 행 삭제와 `uploader_id` NULL |
| TC-C-017 | 탈퇴 후 의료 데이터 확인 | 환자 정보, 진료 기록, X-ray 영상, AI 분석 결과 보존 |
| TC-C-018 | 탈퇴 후 Refresh Token 확인 | 쿠키 삭제, 기존 토큰 재발급 실패 |

---

## 11. API 성능 (NFR-USER-003) — A · roberthoh-hub

> 비기능 요구사항이라 새 API가 아니라, 모든 User API에 적용되는 측정 방법을 정의한다. (구현: A, `feat/ryunghoh-perf` 브랜치에서 dev로 PR)

### 1. 개요

| 항목 | 내용 |
| ---- | ---- |
| 요구사항 | 모든 유저 API는 최대 3초 이내에 로직을 처리하고 응답한다. |
| 적용 대상 | `/api/v1/users/*`, `/api/v1/admin/*` (User API 10개 전체) |
| 구현 방식 | `app/main.py`에 응답 시간 측정 미들웨어 추가 |
| 기준 시간 | 3초 (`config.py`의 `SLOW_API_THRESHOLD_SECONDS`, 기본 3.0초. `.env`에서 바꿀 수 있음) |
| 담당 | A (roberthoh-hub). B·C·D 코드는 변경 없음 (미들웨어가 모든 요청에 자동 적용) |

### 2. 동작

1. 요청이 들어오면 처리 시작 시각을 기록한다.
2. API 처리가 끝나면 걸린 시간(초)을 계산한다.
3. 응답 헤더 `X-Process-Time`에 걸린 시간을 넣는다. (모든 요청)
4. User API(`/api/v1/users`, `/api/v1/admin`)가 기준 시간(3초)을 넘으면 서버 로그에 경고를 남긴다.
5. 응답 본문과 상태 코드는 바꾸지 않는다.

### 3. 응답 Headers (모든 API에 추가)

| Key | 예시 값 | 설명 |
| --- | ------- | ---- |
| X-Process-Time | `0.0123` | 서버가 요청을 처리하는 데 걸린 시간(초, 소수점 4자리) |

#### 서버 로그 예시 (3초 초과 시)

```text
WARNING  NFR-USER-003 응답 시간 초과: POST /api/v1/users/login 3.2140초 (기준 3.0초)
```

### 4. 확인 방법

| 방법 | 내용 |
| ---- | ---- |
| Swagger | 각 API 실행 후 Responses의 응답 헤더에서 `x-process-time` 확인 |
| 통합 테스트 (5단계) | 10개 API의 `X-Process-Time`을 아래 표에 기록하고 모두 3초 미만인지 확인 |
| 서버 로그 | 테스트 중 "응답 시간 초과" 경고가 없는지 확인 |

#### 통합 테스트 기록표 (5단계에서 작성)

| API | X-Process-Time (초) | 3초 이내 |
| --- | ------------------- | -------- |
| POST /users/signup | | |
| POST /users/login | | |
| POST /users/refresh | | |
| POST /users/logout | | |
| GET /admin/users | | |
| PATCH /admin/users/role | | |
| GET /users/me | | |
| PATCH /users/me | | |
| PATCH /users/me/password | | |
| DELETE /users/me | | |

### 5. 비고

- 비밀번호 해싱(Argon2)은 무차별 대입을 막기 위해 일부러 느리게 만든 계산이라, 회원가입·로그인·비밀번호 변경이 가장 오래 걸리는 API가 된다. 이 세 API를 중점적으로 확인한다.
- 회원 목록 조회(D)는 DB를 한 번의 쿼리로 조회하고, 회원 수가 늘어나도 3초를 넘지 않는지 확인한다.
- `X-Process-Time`은 서버 안에서 걸린 시간이다. 네트워크 시간은 포함하지 않으므로, 브라우저나 Swagger에 보이는 전체 시간(Duration)보다 짧게 나온다.
- 기준 시간을 넘어도 요청을 중단하지는 않는다. 측정과 경고만 하며, 원인은 로그를 보고 해당 API 담당자가 고친다.

---

## 12. 비기능 요구사항 적용

| 요구사항 | 적용 방법 | 담당 |
| -------- | --------- | ---- |
| NFR-USER-001 인증/인가 | 공통 기반(`security.py`, `dependencies.py`) + 로그인(B) + 재발급·로그아웃(A). 인증이 필요한 API는 `CurrentUser`, 관리자 API는 `AdminUser` 의존성으로 적용 | A, B |
| NFR-USER-002 비밀번호 입력 보안 | 화면 작업. 입력란 마스킹(`type="password"`)은 이미 적용, 비밀번호 보기 아이콘만 추가 필요 | 미정 (팀장 배정) |
| NFR-USER-003 API 성능 | 응답 시간 측정 미들웨어로 모든 응답에 `X-Process-Time` 헤더 추가, 3초 초과 시 서버 로그 경고. 통합 테스트에서 10개 API 기록 (11번 참고) | A (측정), 모두 (각 API 성능) |

---

## 13. 구현 파일

| 파일 | 내용 | 담당 |
| ---- | ---- | ---- |
| `app/core/security.py`, `app/core/dependencies.py`, `app/schemas/user.py` | 공통 기반 (병합 완료) | A |
| `app/apis/token.py` | 재발급, 로그아웃 | A |
| `app/main.py` (미들웨어 `add_process_time_header`), `app/core/config.py` (`SLOW_API_THRESHOLD_SECONDS`) | API 성능 측정 (NFR-USER-003, `feat/ryunghoh-perf`) | A |
| `app/schemas/auth.py`, `app/apis/auth.py` | 회원가입, 로그인 | B |
| `app/schemas/me.py`, `app/apis/me.py` | 마이페이지 조회·수정, 비밀번호 변경, 탈퇴 | C |
| `app/schemas/admin.py`, `app/apis/admin.py` | 회원 목록 조회, 권한 변경 | D |

---

## 14. 쟁점과 협의 필요 사항 (2026-12-04 21:45 기준)

| # | 쟁점 | 관련 API | 상태 | 내용 |
| - | ---- | -------- | ---- | ---- |
| 1 | 비밀번호 변경: 기존 비밀번호 불일치 응답 코드 | PATCH /users/me/password (C) | 반영 | 400 → 403 `현재 비밀번호가 일치하지 않습니다.` (프론트가 이 화면의 400을 규칙 위반으로 안내하기 때문) |
| 2 | 비밀번호 변경: 성공 응답 키 | PATCH /users/me/password (C) | 반영 | `message` → `detail`로 통일 |
| 3 | 회원 탈퇴: 409 참조 무결성 | DELETE /users/me (C) | 반영, 팀 승인 필요 | SET NULL 유지로 409 제외. 데이터 처리 범위(의료 데이터 보존) 팀 최종 승인 필요 |
| 4 | 400 사용 범위 | PATCH /admin/users/role (D), PATCH /users/me (C) | 반영 | 규칙: 400은 API마다 상황에 맞는 `detail` 메시지로 쓰고, 비밀번호 변경 API의 400만 비밀번호 규칙 위반 전용. D의 자기 자신 권한 변경 400, C의 빈 수정 요청 400은 그대로 유지(코드 변경 없음). 두 화면 모두 `detail`을 그대로 보여 줌 |
| 5 | 탈퇴 회원 ID 재사용 | 공통 인증, 재발급 (A) | 반영 | SQLite는 가장 큰 id가 삭제되면 같은 id를 재사용한다(테스트로 확인). 탈퇴 회원의 남은 토큰(access 30분, refresh 7일)이 새 회원으로 인증될 수 있다. 대응: 토큰에 발급 시각(`iat`)을 넣고 회원의 `created_at`보다 먼저 발급된 토큰을 401로 거부. 마이그레이션 불필요, B·C·D 코드 변경 없음. 테스트: 탈퇴 회원의 옛 access·refresh 토큰 401, 새 회원 토큰 200, `iat` 없는 옛 토큰 401 (`feat/ryunghoh-token`) |

그 밖에 팀 협의가 필요한 사항 (C 제기 포함):

- 비밀번호 변경 후 기존 토큰 처리 정책 (결정 5 추천안: 유지, 명세 비고에 한계 기록)
- 수정된 성공 응답과 오류 상태 코드 최종 확인


# 6일차 환자 관리 · 진료기록 API 설계

> 흉부 X-Ray AI 진단 서비스 · 환자 관리 · 진료기록 API 명세 (REQ-PTNT-001 ~ 005, REQ-MDR-001 ~ 003, NFR-PTNT-001, NFR-MDR-001)
> 작성: cmj172033(팀장) · Chae-Eun Seo · vancouver1126 · roberthoh-hub
> 기준: `dev` 74a2081 (PR #30 공동 뼈대, PR #31 진료기록 등록 · 환자 삭제 병합 후), 4일차 DB 모델(`app/models/`), 프론트엔드 `static/apis.js` · `static/pages.js`
> 상태: 공통 규칙(0장)은 병합된 코드 기준. 상세 명세(1 ~ 8)는 담당자 작성본을 하나로 합침. 남은 협의 사항은 맨 아래 "협의 필요 사항" 참고

---

## 목차

| 순서 | 요구사항 | 구분 | API | 담당 |
| ---- | -------- | ---- | --- | ---- |
| 1 | REQ-PTNT-001 환자 등록 | 기능 | `POST /api/v1/patients` | cmj172033 |
| 2 | REQ-PTNT-002 환자 목록 조회 (검색 · 필터) | 기능 | `GET /api/v1/patients` | Chae-Eun Seo |
| 3 | REQ-PTNT-003 환자 상세 조회 | 기능 | `GET /api/v1/patients/{patient_id}` | vancouver1126 |
| 4 | REQ-PTNT-004 환자 정보 수정 | 기능 | `PATCH /api/v1/patients/{patient_id}` | vancouver1126 |
| 5 | REQ-PTNT-005 환자 삭제 (진료기록 · X-Ray 함께 삭제) | 기능 | `DELETE /api/v1/patients/{patient_id}` | roberthoh-hub |
| 6 | REQ-MDR-001 진료기록 등록 (X-Ray 업로드) | 기능 | `POST /api/v1/medical-records` | roberthoh-hub |
| 7 | REQ-MDR-002 환자별 진료기록 목록 조회 | 기능 | `GET /api/v1/patients/{patient_id}/medical-records` | cmj172033 |
| 8 | REQ-MDR-003 진료기록 상세 조회 | 기능 | `GET /api/v1/medical-records/{record_id}` | Chae-Eun Seo |
| 9 | NFR-PTNT-001 · NFR-MDR-001 API 성능 (3초 이내) | 비기능 | 위 8개 API 모두 (측정: `X-Process-Time` 헤더) | roberthoh-hub |

- 요구사항 정의서에 진료기록 수정 · 삭제는 없으므로 만들지 않는다.

---

## 0. 공통 설계 규칙

### 0-1. 기본 정보

| 항목 | 내용 |
| ---- | ---- |
| Base URL | `/api/v1` (환자: `/patients`, 진료기록: `/medical-records`) |
| 인증 방식 | 5일차와 같음. `Authorization: Bearer <access_token>` 헤더. 8개 API 모두 로그인 필요 |
| 요청 형식 | JSON (`application/json`). 단, 진료기록 등록만 `multipart/form-data` (X-Ray 파일 포함) |
| 응답 형식 | JSON. 목록 API는 **배열을 그대로** 반환한다 (페이지네이션 객체로 감싸지 않음, 0-6 참고) |
| 날짜 · 시각 | `created_at`, `updated_at`은 DB가 자동 관리. 응답은 ISO 8601 문자열 (`2026-12-07T15:30:00`) |
| X-Ray 저장 | 서버 로컬 `media/xray/` 폴더 (0-7 참고) |
| 라우터 파일 | `app/apis/patients.py`(환자 5개 + 진료기록 목록), `app/apis/medical_records.py`(진료기록 등록 · 상세 + 임시 `/analyses`) |
| 공통 의존성 | `app/core/dependencies.py`의 `DbSession`, `CurrentUser`, 6일차에 추가한 `StaffUser`, `MedicalUser` (0-2) |
| 공통 함수 | `app/services/lookups.py`의 `get_patient_or_404`, `get_record_or_404` / `app/services/xray_storage.py`의 `save_xray_image`, `delete_xray_files` |
| API 응답 시간 | 8개 API 모두 3초 이내 (NFR-PTNT-001, NFR-MDR-001, 9번 참고) |

### 0-2. 권한 (`StaffUser`, `MedicalUser`)

요구사항은 "등록"만 **사내 의료인**에게 허용하고, 나머지는 **로그인된 개발진 · 의료 실무진 · 연구진**에게 허용한다.
회원가입 직후 role이 `pending`(권한 부여 대기)이므로, 권한을 받지 않은 회원은 환자 데이터에 접근하지 못한다.

| 의존성 | 통과 조건 | 쓰는 API |
| ------ | --------- | -------- |
| `StaffUser` | 로그인 + role이 `staff` 또는 `admin` (= `pending` 아님) | 환자 목록 · 상세 · 수정 · 삭제, 진료기록 목록 · 상세 |
| `MedicalUser` | `StaffUser` 조건 + department가 `medical team` | 환자 등록, 진료기록 등록 |

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 403 | role이 `pending` | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 등록 API에 의료진이 아닌 회원이 접근 (admin 포함) | `의료진만 등록할 수 있습니다.` |

- 의료진이 아닌 `admin`은 등록할 수 없다 (요구사항 문구 그대로).

### 0-3. 공통 응답 스키마 `PatientResponse` (`app/schemas/patient.py`)

환자 등록 · 목록 · 상세 · 수정 4개 API가 같은 스키마를 쓴다.

```python
class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    name: str
    age: int
    gender: Gender | None  # DB는 nullable. 새로 등록하는 환자는 요청 검증에서 필수
    phone_number: str = Field(validation_alias="phone")  # DB 컬럼은 phone
    created_at: datetime
    updated_at: datetime | None
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| id | integer | 환자 고유 ID |
| name | string | 이름 |
| age | integer | 나이 |
| gender | string \| null | `male` \| `female` |
| phone_number | string | 하이픈 없는 숫자 11자리 |
| created_at | string | 생성일시 |
| updated_at | string \| null | 수정일시 (수정한 적 없으면 null) |

- **필드 이름:** 프론트엔드는 `phone_number`로 보내고 받지만 `Patient` 모델 컬럼은 `phone`이다. DB는 바꾸지 않고 스키마에서 이름을 맞춘다.
  - 응답: `validation_alias="phone"`으로 모델의 `phone`을 읽어 `phone_number`로 내보낸다. API에서는 `Patient` 객체를 그대로 return 한다.
  - 요청: 스키마 필드는 `phone_number`로 받고, 모델에 넣을 때 `Patient(phone=body.phone_number, ...)`로 옮긴다.

### 0-4. Enum 값 (`app/models/enums.py`)

| Enum | API 값 (value) | DB 저장 값 (name) |
| ---- | -------------- | ----------------- |
| Gender | `male`, `female` | `M`, `F` |

- 5일차와 같이 요청 · 응답에는 값(value), DB에는 이름(name)이 저장된다.

### 0-5. 입력 검증 규칙

등록과 수정이 같은 규칙을 쓰도록 `app/schemas/patient.py`에 검증 타입(`PatientName`, `PatientAge`, `PhoneNumber`)을 한 번만 만들어 재사용한다.

| 항목 | 규칙 | 어긋날 때 |
| ---- | ---- | --------- |
| name | 공백 제거 후 1 ~ 30자 (DB `String(30)`) | 422 |
| age | 정수 0 ~ 150 | 422 |
| gender | `male` \| `female`, 등록 시 **필수** | 422 |
| phone_number | ASCII 숫자만, 정확히 11자리 (DB `String(11)`) | 422 |
| chart_number | 공백 제거 후 1 ~ 50자 (DB `String(50)`, unique) | 422 / 중복은 409 |
| symptoms | 공백 제거 후 1자 이상 | 422 |
| xray_image | 확장자 `jpg` · `jpeg` · `png` + 같은 `content_type`, 10MB 이하 | 400 |

- 환자 연락처는 **중복을 허용한다** (DB unique 아님, 가족이 같은 번호를 쓸 수 있음).
- 검증 메시지는 한국어로 쓴다. 프론트엔드가 422 `detail` 배열의 `msg`에서 `Value error, `를 떼고 그대로 보여 준다.

### 0-6. 목록 · 검색 규칙

| 항목 | 규칙 |
| ---- | ---- |
| 응답 형태 | **배열** (`pages.js`가 `patients.length`, `patients.map`, `records.map`을 바로 사용) |
| 페이지네이션 | 하지 않음 (요구사항에 없음) |
| 정렬 | 최신 등록순 (`created_at` 내림차순, 같으면 `id` 내림차순) |
| 환자 검색 쿼리 | `name`(부분 일치), `gender`, `min_age`, `max_age` — 프론트엔드가 보내는 이름 그대로 |
| 나이 범위 | 양 끝 포함 (`min_age <= age <= max_age`). `min_age > max_age`이면 400 |
| 결과 없음 | 200 + 빈 배열 `[]` (404 아님) |
| 증상 생략 | 진료기록 **목록**만 `symptoms`가 100자를 넘으면 앞 100자 + `…` (`MedicalRecordListItem`이 자동 처리). 상세는 전체를 보낸다 |

### 0-7. X-Ray 파일 저장 규칙

| 항목 | 규칙 |
| ---- | ---- |
| 저장 폴더 | `<프로젝트 루트>/media/xray/` (`main.py`가 `media/`를 `/media`로 마운트하고, 서버 시작 시 폴더를 만듦) |
| 설정 위치 | `app/core/config.py`의 `XRAY_UPLOAD_DIR`, `XRAY_URL_PREFIX`, `XRAY_MAX_BYTES` |
| 파일 이름 | `<uuid4 hex>.<확장자>` (원본 파일명은 쓰지 않음 — 충돌 · 한글 · 경로 문제 방지) |
| DB 저장 값 | `xray_images.image_url`에 URL 경로 `/media/xray/<파일명>` 저장 |
| 촬영일시 | `xray_images.shooting_datetime`은 NOT NULL인데 프론트엔드가 보내지 않으므로 **업로드 시각**으로 채운다 |
| 업로더 | `xray_images.uploader_id` = 등록한 회원 id |
| Git | `media/`는 `.gitignore`에 있어 커밋되지 않는다 |

- **진료기록과 X-Ray는 1:N 테이블**이지만 화면은 1장만 쓴다. 등록 시 1장을 저장하고, 상세 응답은 첫 번째(id가 가장 작은) 이미지를 `xray_image_url` 하나로 보낸다 (`MedicalRecordDetailResponse.from_record`).
- 파일 저장 후 DB 저장이 실패하면 저장한 파일을 지운다 (고아 파일 방지).

### 0-8. 삭제 규칙

- 환자 삭제는 hard delete. `patients` 행을 지우면 DB의 `ON DELETE CASCADE`로 진료기록 · X-Ray · AI 분석 결과 행이 함께 지워진다. (`databases.py`가 SQLite FK를 켜 둠)
- **디스크의 X-Ray 파일은 CASCADE로 지워지지 않는다.** 환자 삭제 API가 지우기 전에 해당 환자의 `image_url` 목록을 조회해 두고, DB 커밋이 끝난 뒤 파일을 지운다.
- 성공 응답은 `204 No Content` (`apis.js`가 204면 본문을 읽지 않음).

### 0-9. 오류 응답 형식과 공통 상태 코드

- 5일차와 같다. 오류 응답은 `{"detail": "한국어 메시지"}`, 422는 FastAPI 기본 형식(`detail` 배열).
- 401 · 403은 공통 의존성(`CurrentUser`, `StaffUser`, `MedicalUser`)이 그대로 보낸다.

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 400 | `min_age > max_age`, 허용하지 않는 이미지 형식 · 크기 | API별 메시지 |
| 401 | Bearer 토큰 누락 | `Not authenticated` (FastAPI 기본) |
| 401 | 토큰 변조 · 만료 · 유효하지 않은 사용자 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | role이 `pending` | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 등록 API에 의료진이 아닌 회원 | `의료진만 등록할 수 있습니다.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | 환자가 없음 | `환자를 찾을 수 없습니다.` |
| 404 | 진료기록이 없음 | `진료기록을 찾을 수 없습니다.` |
| 409 | `chart_number` 중복 | `이미 등록된 차트 번호입니다.` |
| 422 | 필수 값 누락 · 형식 오류 | FastAPI 기본 형식 |

- 500은 프론트엔드가 "잠시후 다시 시도해주세요."로 바꿔 보여 준다. DB 오류처럼 예상하지 못한 경우에만 쓴다.

### 0-10. 테스트 준비

- DB(`ai_health.db`)는 각자 로컬에 있으므로, 테스트 계정은 각자 회원가입 후 권한을 준다 (프로젝트 폴더에서 실행).

```bash
sqlite3 ai_health.db "UPDATE users SET role='ADMIN' WHERE email='내이메일@test.com';"
sqlite3 ai_health.db "UPDATE users SET department='MEDICAL' WHERE email='내이메일@test.com';"  # 등록 API 테스트용
```

- 환자 등록 API가 병합되기 전에는 테스트 환자를 직접 넣는다.

```bash
sqlite3 ai_health.db "INSERT INTO patients (name, age, gender, phone, created_at) VALUES ('홍길동', 45, 'M', '01011112222', CURRENT_TIMESTAMP);"
```

- **웹 화면 테스트 주의:** 진료기록 상세 화면은 범위 밖 API `GET /api/v1/medical-records/{record_id}/analyses`도 호출한다. 공동 뼈대에 빈 배열 `[]`을 반환하는 임시 API를 두었다.

---

## 1. 환자 등록 API (REQ-PTNT-001) — cmj172033

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 환자 정보 등록 API |
| 설명 | 사내 의료인이 환자 관리 메뉴의 `환자 정보 등록` 모달에서 이름, 나이, 성별, 연락처(휴대폰 번호)를 입력해 환자를 등록한다. |
| 엔드포인트(Endpoint) | `/api/v1/patients` |
| 메서드(Method) | `POST` |
| 인증 필요 여부 | Y (`MedicalUser`: role `staff` · `admin` + 부서 `medical team`) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | 로그인 시 받은 액세스 토큰 |
| Content-Type | application/json | JSON 요청 본문 |

#### 본문 필드 (`PatientCreateRequest`)

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| name | string | Y | 환자 이름, 앞뒤 공백 제거 후 1 ~ 30자 |
| age | integer | Y | 나이, 0 ~ 150 |
| gender | string | Y | `male` \| `female` |
| phone_number | string | Y | 휴대폰 번호, 하이픈 없이 숫자 11자리 (예: `01012345678`) |

```json
{
  "name": "홍길동",
  "age": 45,
  "gender": "male",
  "phone_number": "01012345678"
}
```

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 | 설명 |
| --------------- | ---- | ---- | ---- |
| 없음 | - | N | 쿼리 파라미터를 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 201 Created · 공통 `PatientResponse`

```json
{
  "id": 1,
  "name": "홍길동",
  "age": 45,
  "gender": "male",
  "phone_number": "01012345678",
  "created_at": "2026-12-07T17:30:00",
  "updated_at": null
}
```

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | 토큰 없음 | `Not authenticated` |
| 401 | 토큰이 잘못됐거나 만료됨 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | 권한 대기(pending) 회원 | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 의료진(`medical team`)이 아님 | `의료진만 등록할 수 있습니다.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 422 | 필수값 누락, 이름 길이 · 나이 범위 · 연락처 형식 위반, 허용되지 않은 성별 | FastAPI 기본 형식 (예: `연락처는 하이픈 없이 숫자 11자리로 입력해 주세요.`) |

### 4. 비고

- API 필드 `phone_number`는 DB 컬럼 `phone`에 저장한다. 응답에서는 `PatientResponse`가 다시 `phone_number`로 내보낸다.
- DB의 `gender`는 nullable이지만 새로 등록하는 환자는 요청 검증에서 필수로 받는다.
- 웹 화면(`pages.js` `handlePatientCreate`)은 연락처의 하이픈을 제거해서 보낸다. Swagger에서 테스트할 때는 숫자만 입력한다.
- 등록 후 `created_at`, `id`는 DB가 채운 값을 `refresh`로 다시 읽어 응답한다.
- NFR-PTNT-001에 따라 3초 이내에 응답한다.

---

## 2. 환자 목록 조회 API (REQ-PTNT-002) — Chae-Eun Seo

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 환자 목록 조회 API |
| 설명 | 로그인된 사내 개발진, 의료 실무진, 연구진이 등록된 환자 목록을 조회하며, 이름 검색 및 성별 · 나이 범위 필터링을 수행한다. |
| 엔드포인트(Endpoint) | `/api/v1/patients` |
| 메서드(Method) | `GET` |
| 인증 필요 여부 | Y (`StaffUser` — 승인 완료된 사내 직원, `pending` 제외) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | 로그인 후 발급받은 JWT 액세스 토큰 |

#### 본문 필드

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| 없음 | - | N | `GET` 요청이므로 요청 본문을 사용하지 않음 |

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 | 설명 |
| --------------- | ---- | ---- | ---- |
| name | string | N | 환자 이름 검색어 (부분 일치 검색) |
| gender | string | N | 성별 필터 (`male` \| `female`) |
| min_age | integer | N | 최소 나이 필터 (`0` 이상 정수, 포함) |
| max_age | integer | N | 최대 나이 필터 (`0` 이상 정수, 포함, `min_age` 이상) |

- 예: `GET /api/v1/patients?name=홍&gender=male&min_age=30&max_age=60`

### 3. 응답(Response)

#### 성공

- 200 OK · `PatientResponse` 배열 (결과 없을 시 빈 배열 `[]`)

```json
[
  {
    "id": 1,
    "name": "홍길동",
    "age": 45,
    "gender": "male",
    "phone_number": "01012345678",
    "created_at": "2026-12-07T10:00:00",
    "updated_at": null
  }
]
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| `[]` | array | 조건에 일치하는 환자 정보 객체 목록 (결과 없을 시 빈 배열 `[]`) |
| `[].id` | integer | 환자 고유 ID |
| `[].name` | string | 환자 이름 |
| `[].age` | integer | 환자 나이 |
| `[].gender` | string | 환자 성별 |
| `[].phone_number` | string | 환자 연락처 (휴대폰 번호, 하이픈 없는 숫자) |
| `[].created_at` | string (date-time) | 환자 정보 생성일시 |
| `[].updated_at` | string (date-time) \| null | 환자 정보 최종 수정일시 |

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 400 | 잘못된 나이 범위 (`min_age > max_age`) | `최소 나이는 최대 나이보다 클 수 없습니다.` |
| 401 | Bearer 토큰 누락 | `Not authenticated` |
| 401 | 토큰 만료 · 유효하지 않은 토큰 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | 승인 대기(`pending`) 계정 | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 422 | 쿼리 파라미터 타입 또는 형식 오류 | FastAPI 기본 형식 (아래 예시) |

```json
{
  "detail": [
    {
      "loc": ["query", "min_age"],
      "msg": "Input should be a valid integer",
      "type": "int_parsing"
    }
  ]
}
```

### 4. 비고

- 쿼리 파라미터를 전달하지 않으면 등록된 전체 환자 목록을 반환하며, 복수의 필터(`name`, `gender`, `min_age`, `max_age`) 전달 시 `AND` 조건으로 결합하여 조회한다.
- 권한 검증은 공통 의존성인 `StaffUser`를 사용하며, 미승인(`pending`) 계정은 조회할 수 없다.
- 연락처 필드명(`phone_number`) 및 목록 반환 구조(배열 형태)는 `app/schemas/patient.py`의 `PatientResponse` 스키마 정의를 따른다.
- 비기능 요구사항(NFR-PTNT-001)에 따라 모든 요청은 최대 **3초 이내**에 처리하고 응답한다 (`X-Process-Time` 헤더로 확인).

---

## 3. 환자 상세 조회 API (REQ-PTNT-003) — vancouver1126

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 환자 상세 조회 API |
| 설명 | 승인된 사용자가 환자 목록의 상세보기 버튼으로 특정 환자의 정보를 확인한다. |
| 엔드포인트(Endpoint) | `/api/v1/patients/{patient_id}` |
| 메서드(Method) | `GET` |
| 인증 필요 여부 | Y (`StaffUser`: 활성 계정, `staff` 또는 `admin`) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | staff 이상 계정의 액세스 토큰 |

#### 경로 파라미터

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| patient_id | integer | Y | 환자 고유 ID |

#### 본문 필드 · 쿼리 파라미터

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| 없음 | - | N | 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 200 OK · 공통 `PatientResponse`

```json
{
  "id": 1,
  "name": "홍길동",
  "age": 45,
  "gender": "male",
  "phone_number": "01012345678",
  "created_at": "2026-12-07T15:30:00",
  "updated_at": null
}
```

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | Bearer 토큰 누락 | `Not authenticated` (FastAPI 기본 인증 오류) |
| 401 | 토큰 변조 · 만료 · 유효하지 않은 사용자 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | role이 `pending` | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | 환자가 없음 | `환자를 찾을 수 없습니다.` |
| 422 | `patient_id`가 정수가 아님 | FastAPI 기본 검증 오류 형식 |

### 4. 비고

- 공통 함수 `get_patient_or_404(db, patient_id)`를 호출하여 환자를 조회하고, 존재하지 않으면 404를 반환한다.
- `PatientResponse`는 ORM 객체에서 `phone`을 읽어 API 필드 `phone_number`로 반환한다. 기존 DB의 성별 NULL 값 및 수정일시 NULL 값은 응답에 허용한다.
- 상세 화면은 이 API와 환자별 진료기록 목록 API(7번)를 함께 호출한다 (`pages.js`의 `renderPatientDetail`).
- NFR-PTNT-001: 응답 시간 3초 이내. `X-Process-Time` 헤더로 확인한다. 실제 측정은 Swagger 통합 테스트에서 수행한다.

---

## 4. 환자 정보 수정 API (REQ-PTNT-004) — vancouver1126

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 환자 정보 수정 API |
| 설명 | 승인된 사용자가 환자 상세 페이지의 정보 수정 모달에서 환자의 이름과 연락처를 부분 수정한다. |
| 엔드포인트(Endpoint) | `/api/v1/patients/{patient_id}` |
| 메서드(Method) | `PATCH` |
| 인증 필요 여부 | Y (`StaffUser`: 활성 계정, `staff` 또는 `admin`) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | staff 이상 계정의 액세스 토큰 |
| Content-Type | application/json | JSON 요청 본문 |

#### 경로 파라미터

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| patient_id | integer | Y | 환자 고유 ID |

#### 본문 필드 (`PatientUpdateRequest`)

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| name | string | N | 앞뒤 공백 제거 후 1 ~ 30자, null 불가 |
| phone_number | string | N | 하이픈 없는 ASCII 숫자 11자리, null 불가 |

- 두 필드 중 하나 이상을 전달한다. 생략된 필드는 기존 값을 유지한다.

```json
{
  "name": "홍길동",
  "phone_number": "01011112222"
}
```

연락처만 수정하는 예시:

```json
{
  "phone_number": "01011112222"
}
```

### 3. 응답(Response)

#### 성공

- 200 OK · 수정 후 공통 `PatientResponse` (예시: 연락처가 실제 변경된 경우)

```json
{
  "id": 1,
  "name": "홍길동",
  "age": 45,
  "gender": "male",
  "phone_number": "01011112222",
  "created_at": "2026-12-07T15:30:00",
  "updated_at": "2026-12-07T15:45:00"
}
```

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 400 | 존재하는 환자에게 빈 JSON 객체 `{}` 요청 (협의 필요 1) | `수정할 정보를 입력해 주세요.` |
| 401 | Bearer 토큰 누락 | `Not authenticated` (FastAPI 기본 인증 오류) |
| 401 | 토큰 변조 · 만료 · 유효하지 않은 사용자 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | role이 `pending` | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | 환자가 없음 | `환자를 찾을 수 없습니다.` |
| 422 | `patient_id`가 정수가 아님, 요청 본문 누락 또는 형식 오류, 이름 길이 · 전화번호 형식 오류, 명시적 `null` 값 | FastAPI 기본 검증 오류 형식 |
| 422 | 허용되지 않은 필드(`age`, `gender` 등) 입력 (협의 필요 2) | FastAPI 기본 검증 오류 형식 (`extra_forbidden`) |

### 4. 비고

- `PatientUpdateRequest`는 공통 `PatientName`, `PhoneNumber` 검증 타입을 재사용한다. `field_validator`는 명시적으로 전달한 null을 거부한다.
- `ConfigDict(extra="forbid")`를 적용하여 허용하지 않는 필드를 거부한다. 빈 JSON 객체의 400 처리와 함께 팀 최종 정책 확인이 필요하다 (협의 필요 1 · 2).
- `get_patient_or_404()`로 환자를 조회한 후 `model_dump(exclude_unset=True)`를 이용하여 실제로 전달한 필드만 수정한다.
- API의 `phone_number`는 DB의 `phone` 컬럼에 매핑한다. 기존 모델에 연락처 고유 제약이 없으므로 중복을 허용한다.
- `await db.commit()`으로 변경을 저장하고 `await db.refresh(patient)`로 저장된 최신 정보를 조회한 뒤 반환한다.
- 실제 UPDATE 발생 시 ORM의 `onupdate=func.now()`에 따라 `updated_at`이 갱신된다. 동일한 값만 요청하여 SQL UPDATE가 발생하지 않으면 기존 수정일시가 유지될 수 있다.
- 수정 후 프론트엔드는 모달을 닫고 상세 화면을 다시 그린다.
- NFR-PTNT-001: 응답 시간 3초 이내. `X-Process-Time` 헤더로 검증한다.
- 검증 현황: 로컬 Python 문법 검사 및 FastAPI import 검사 통과. 실제 JWT 인증, DB 저장, 오류 응답 및 응답 시간은 Swagger 통합 테스트에서 확인할 예정이다.

---

## 5. 환자 삭제 API (REQ-PTNT-005) — roberthoh-hub

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 환자 삭제 API |
| 설명 | 로그인한 개발진 · 의료 실무진 · 연구진이 환자 상세 페이지의 삭제 버튼과 확인 팝업을 거쳐 환자를 삭제한다. 환자의 진료기록, X-Ray 이미지(DB 행과 파일), AI 분석 결과도 함께 영구 삭제한다. |
| 엔드포인트(Endpoint) | `/api/v1/patients/{patient_id}` |
| 메서드(Method) | `DELETE` |
| 인증 필요 여부 | Y (`StaffUser`: role `staff` 또는 `admin`) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | staff 이상 계정의 액세스 토큰 |

#### 경로 파라미터

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| patient_id | integer | Y | 삭제할 환자 고유 ID |

#### 본문 필드 · 쿼리 파라미터

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| 없음 | - | N | 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 204 No Content (응답 본문 없음)

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | Bearer 토큰 누락 | `Not authenticated` |
| 401 | 토큰 변조 · 만료 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | role이 `pending` | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | 환자가 없음 | `환자를 찾을 수 없습니다.` |
| 422 | `patient_id`가 정수가 아님 | FastAPI 기본 형식 |
| 500 | DB 삭제 중 오류 (롤백됨) | `환자 삭제 중 오류가 발생했습니다.` |

### 4. 비고

- 처리 순서
  1. `get_patient_or_404`로 환자를 찾는다. 없으면 404.
  2. 이 환자의 진료기록에 딸린 `xray_images.image_url` 목록을 먼저 조회해 둔다.
  3. 환자를 삭제하고 커밋한다. DB의 `ON DELETE CASCADE`가 진료기록 · X-Ray · AI 분석 결과 행을 함께 지운다.
  4. 커밋이 끝난 뒤 2에서 모은 파일을 `media/xray/`에서 지운다(`delete_xray_files`). 파일이 이미 없으면 무시한다.
- 파일 삭제를 커밋 뒤에 하는 이유: DB 삭제가 실패했는데 파일만 지워지는 일을 막기 위해서다.
- 파일 경로는 URL의 마지막 이름만 사용하므로 `media/xray/` 밖의 파일은 지워지지 않는다.
- 요구사항에 따라 개발진 · 연구진도 삭제할 수 있다(`StaffUser`). 등록과 달리 의료진만으로 제한하지 않는다.
- 프론트엔드(`pages.js` `handlePatientDelete`)는 204를 받으면 본문을 읽지 않고 "환자 정보와 관련 데이터가 모두 삭제되었습니다." 알림을 띄운 뒤 목록으로 이동한다.
- NFR-PTNT-001에 따라 3초 이내에 응답한다.

#### 테스트 결과 (Swagger, admin@test.com)

| 상황 | 결과 |
| ---- | ---- |
| 진료기록 · X-Ray가 있는 환자 삭제 | 204, `0.0139`초 |
| 삭제 후 `medical_records` · `xray_images` 행 | 0개 |
| 삭제 후 `media/xray/` 이미지 파일 | 삭제됨 (이미지 URL 404) |
| pending 계정으로 삭제 | 403 |
| 이미 삭제한 환자 다시 삭제 | 404 |

---

## 6. 진료기록 등록 API (REQ-MDR-001) — roberthoh-hub

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 진료기록 등록 API |
| 설명 | 사내 의료인이 진료기록 입력 페이지에서 환자를 선택하고 차트 번호, 증상, 흉부 X-Ray 이미지를 입력해 진료기록을 등록한다. X-Ray 이미지는 서버 로컬 저장소(`media/xray/`)에 저장한다. |
| 엔드포인트(Endpoint) | `/api/v1/medical-records` |
| 메서드(Method) | `POST` |
| 인증 필요 여부 | Y (`MedicalUser`: role `staff` 또는 `admin` + 부서 `medical team`) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | 의료진 계정의 액세스 토큰 |
| Content-Type | multipart/form-data | 파일 업로드 (브라우저가 boundary와 함께 자동 지정) |

#### 본문 필드 (form-data)

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| patient_id | integer | Y | 환자 고유 ID |
| chart_number | string | Y | 진료 차트 번호 (1 ~ 50자, 앞뒤 공백 제거, 중복 불가) |
| symptoms | string | Y | 진료된 증상 (앞뒤 공백 제거 후 1자 이상) |
| xray_image | file | Y | 흉부 X-Ray 이미지 (jpg · jpeg · png, 10MB 이하) |

- 프론트엔드 `handleRecordCreate`(`pages.js`)가 위 4개 이름으로 `FormData`를 만든다.

#### 쿼리 파라미터

| 쿼리 파라미터명 | 타입 | 필수 | 설명 |
| --------------- | ---- | ---- | ---- |
| 없음 | - | N | 쿼리 파라미터를 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 201 Created · `MedicalRecordDetailResponse` (진료기록 상세 조회와 같은 형태)

```json
{
  "id": 1,
  "patient_id": 1,
  "chart_number": "C-001",
  "symptoms": "3일 전부터 기침, 37.8도 발열",
  "xray_image_url": "/media/xray/d0b6df8099104d9993861ba8ed034f39.png",
  "created_at": "2026-12-07T08:32:51"
}
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| id | integer | 진료기록 ID |
| patient_id | integer | 환자 고유 ID |
| chart_number | string | 진료 차트 번호 |
| symptoms | string | 증상 (전체) |
| xray_image_url | string | X-Ray 이미지 URL (`http://127.0.0.1:8080` + 이 값으로 열림) |
| created_at | string | 생성일시 |

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 400 | 허용하지 않는 이미지 형식 · 빈 파일 | `X-Ray 이미지는 jpg, jpeg, png 파일만 업로드할 수 있습니다.` |
| 400 | 이미지 용량 초과 (10MB) | `X-Ray 이미지는 10MB 이하만 업로드할 수 있습니다.` |
| 401 | Bearer 토큰 누락 | `Not authenticated` |
| 401 | 토큰 변조 · 만료 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | role이 `pending` | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 의료진이 아닌 회원 (admin 포함) | `의료진만 등록할 수 있습니다.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | `patient_id`의 환자가 없음 | `환자를 찾을 수 없습니다.` |
| 409 | `chart_number` 중복 | `이미 등록된 차트 번호입니다.` |
| 422 | 차트 번호 · 증상이 공백뿐 | `차트 번호와 증상을 입력해 주세요.` |
| 422 | 필수 값 · 파일 누락, 차트 번호 50자 초과 | FastAPI 기본 형식 |
| 500 | DB 저장 중 오류 (롤백 + 저장한 파일 삭제) | `진료기록 등록 중 오류가 발생했습니다.` |

### 4. 비고

- 처리 순서
  1. 권한 확인(`MedicalUser`) → 차트 번호 · 증상 공백 확인(422)
  2. 환자 존재 확인(404) → 차트 번호 중복 확인(409)
  3. 파일 형식 · 용량 확인 후 저장(`save_xray_image`) → 아니면 400 (파일 남지 않음)
     - 저장 위치: `media/xray/<uuid4 hex>.<확장자>` (원본 파일명은 쓰지 않음 — 한글 · 공백 · 중복 문제 방지)
     - 확장자와 `content_type`(`image/jpeg`, `image/png`)을 함께 확인한다.
  4. `medical_records` 1행 + `xray_images` 1행을 **한 트랜잭션**으로 저장한다.
     - `xray_images.image_url` = `/media/xray/<파일명>`
     - `xray_images.shooting_datetime` = 업로드 시각(UTC, `created_at`과 같은 기준). 프론트엔드가 촬영일시를 보내지 않는다.
     - `xray_images.uploader_id` = 로그인한 회원 id
  5. 저장이 실패하면 롤백하고 3에서 저장한 파일을 지운다. 동시 요청으로 차트 번호가 겹쳐 `IntegrityError`가 나면 409로 바꾼다.
  6. `get_record_or_404`로 X-Ray까지 함께 다시 조회해 201로 응답한다.
- 요구사항상 등록은 **사내 의료인**만 가능하다. 개발진 · 연구진은 admin이어도 403이다.
- 이미지 미리보기는 프론트엔드가 `FileReader`로 처리하므로 서버가 할 일은 없다.
- NFR-MDR-001에 따라 3초 이내에 응답한다.

#### 테스트 결과 (Swagger, admin@test.com)

| 상황 | 결과 |
| ---- | ---- |
| 부서 developer + admin으로 등록 | 403 `의료진만 등록할 수 있습니다.`, `0.0053`초 |
| 부서 medical team + admin으로 등록 | 201, `/media/xray/<uuid>.png` 저장, `0.0159`초 |
| 등록된 이미지 URL 열기 | 200, 이미지 표시 |
| 같은 `chart_number` 재등록 | 409, `0.0079`초, 파일 추가 안 됨 |
| 없는 환자 · gif 파일 · 증상 공백 · 파일 누락 | 404 · 400 · 422 · 422 (로컬 테스트) |

---

## 7. 환자별 진료기록 목록 조회 API (REQ-MDR-002) — cmj172033

> ⚠️ 담당자 원본 파일이 2번 "요청(Request) – Headers" 표에서 끊겨 있어, 그 뒤는 공통 규칙(0장)과 공통 스키마(`MedicalRecordListItem`) 기준으로 채웠다. **cmj172033 확인 필요.**

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 환자별 진료기록 목록 조회 API |
| 설명 | 로그인한 사내 개발진 · 의료 실무진 · 연구진이 환자 상세 페이지의 진료 기록 목록 섹션에서 해당 환자의 진료기록을 최신 등록순으로 조회한다. |
| 엔드포인트(Endpoint) | `/api/v1/patients/{patient_id}/medical-records` |
| 메서드(Method) | `GET` |
| 인증 필요 여부 | Y (`StaffUser`: role `staff` · `admin`) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | staff 이상 계정의 액세스 토큰 |

#### 경로 파라미터

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| patient_id | integer | Y | 환자 고유 ID |

#### 본문 필드 · 쿼리 파라미터

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| 없음 | - | N | 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 200 OK · `MedicalRecordListItem` 배열 (최신 등록순)

```json
[
  {
    "id": 2,
    "chart_number": "C-002",
    "symptoms": "앞 100자까지 표시되고 뒤는 생략됩니다…",
    "created_at": "2026-12-07T16:10:00"
  },
  {
    "id": 1,
    "chart_number": "C-001",
    "symptoms": "3일 전부터 기침, 37.8도 발열",
    "created_at": "2026-12-07T15:30:00"
  }
]
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| `[].id` | integer | 진료기록 ID |
| `[].chart_number` | string | 진료 차트 번호 |
| `[].symptoms` | string | 증상 (100자 초과 시 앞 100자 + `…`) |
| `[].created_at` | string | 생성일시 |

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | 토큰 없음 | `Not authenticated` |
| 401 | 토큰이 잘못됐거나 만료됨 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | 권한 대기(pending) 회원 | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | 환자가 없음 | `환자를 찾을 수 없습니다.` |
| 422 | `patient_id`가 정수가 아님 | FastAPI 기본 형식 |

### 4. 비고

- 경로가 `/patients/...`로 시작하므로 라우터는 `app/apis/patients.py`에 있다.
- `get_patient_or_404`로 환자를 먼저 확인한다. 환자는 있는데 진료기록이 없으면 **200 + 빈 배열 `[]`**, 환자 자체가 없을 때만 404.
- 증상 생략은 서버에서 한다 (`pages.js`가 `r.symptoms`를 그대로 출력). `MedicalRecordListItem`의 `field_serializer`가 공백 포함 글자 수(`len`) 100자 기준으로 자동 처리한다.
- NFR-MDR-001에 따라 3초 이내에 응답한다 (`patient_id` 인덱스 사용).

---

## 8. 진료기록 상세 조회 API (REQ-MDR-003) — Chae-Eun Seo

### 1. API 개요

| 항목 | 내용 |
| ---- | ---- |
| API 이름 | 진료기록 상세 조회 API |
| 설명 | 로그인된 사내 개발진, 의료 실무진, 연구진이 특정 진료기록의 상세 정보와 촬영된 흉부 X-Ray 이미지를 조회한다. |
| 엔드포인트(Endpoint) | `/api/v1/medical-records/{record_id}` |
| 메서드(Method) | `GET` |
| 인증 필요 여부 | Y (`StaffUser` — 승인 완료된 사내 직원, `pending` 제외) |

### 2. 요청(Request)

#### Headers

| Key | Value | 설명 |
| --- | ----- | ---- |
| Authorization | `Bearer {access_token}` | 로그인 후 발급받은 JWT 액세스 토큰 |

#### 경로 파라미터

| 파라미터명 | 타입 | 필수 (Y / N) | 설명 |
| ---------- | ---- | ------------ | ---- |
| record_id | integer | Y | 상세 조회할 진료기록 고유 ID |

#### 본문 필드 · 쿼리 파라미터

| 파라미터명 | 타입 | 필수 | 설명 |
| ---------- | ---- | ---- | ---- |
| 없음 | - | N | 사용하지 않음 |

### 3. 응답(Response)

#### 성공

- 200 OK · `MedicalRecordDetailResponse`

```json
{
  "id": 10,
  "patient_id": 1,
  "chart_number": "CHART-20261207-001",
  "symptoms": "기침 및 발열 증상이 3일간 지속되어 내원함. 흉부 청진 시 특이 소견 관찰되어 흉부 X-Ray 촬영을 진행함.",
  "xray_image_url": "/media/xray/3f2a9c1e5b7d4e0f9a8b6c5d4e3f2a1b.png",
  "created_at": "2026-12-07T14:30:00"
}
```

| 필드명 | 타입 | 설명 |
| ------ | ---- | ---- |
| id | integer | 진료기록 고유 ID |
| patient_id | integer | 환자 고유 ID (프론트엔드의 "환자로 돌아가기" 버튼이 사용) |
| chart_number | string | 진료 차트 번호 |
| symptoms | string | 진료된 증상 전문 (100자 생략 없이 전체 내용 반환) |
| xray_image_url | string \| null | 서버에 저장된 흉부 X-Ray 이미지 접근 URL 경로 (이미지가 없으면 null) |
| created_at | string (date-time) | 진료기록 생성일시 |

#### 실패

| 상태 코드 | 상황 | detail |
| --------- | ---- | ------ |
| 401 | Bearer 토큰 누락 | `Not authenticated` |
| 401 | 토큰 만료 · 유효하지 않은 토큰 | `인증 정보가 유효하지 않습니다. 다시 로그인해 주세요.` |
| 403 | 승인 대기(`pending`) 계정 | `권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요.` |
| 403 | 비활성화된 계정 | `비활성화된 사용자입니다.` |
| 404 | 존재하지 않는 진료기록 ID | `진료기록을 찾을 수 없습니다.` |
| 422 | 경로 파라미터 타입 오류 | FastAPI 기본 형식 (아래 예시) |

```json
{
  "detail": [
    {
      "loc": ["path", "record_id"],
      "msg": "Input should be a valid integer",
      "type": "int_parsing"
    }
  ]
}
```

### 4. 비고

- 진료기록 목록 조회(REQ-MDR-002)에서는 증상이 100자 초과 시 `…`로 생략되지만, 상세 조회(REQ-MDR-003)에서는 **증상(`symptoms`) 전체 원문**을 반환한다.
- `MedicalRecord`와 `XrayImage`(1:N) 관계를 `get_record_or_404()`가 `selectinload`로 함께 로드하고, `MedicalRecordDetailResponse.from_record()`가 첫 번째 이미지 URL을 `xray_image_url`로 반환한다.
- 존재하지 않는 `record_id` 조회 시 공통 헬퍼 함수 `get_record_or_404()`를 통해 404를 반환한다.
- 이 응답 스키마는 진료기록 등록 API(6번)의 응답과 같다.
- 비기능 요구사항(NFR-MDR-001)에 따라 모든 요청은 최대 **3초 이내**에 처리하고 응답한다 (`X-Process-Time` 헤더로 확인).

---

## 9. API 성능 (NFR-PTNT-001 · NFR-MDR-001) — roberthoh-hub

> 비기능 요구사항이라 새 API가 아니라, 환자 관리 · 진료기록 API 8개 모두에 적용되는 측정 방법을 정의한다. 5일차 NFR-USER-003 미들웨어를 그대로 확장했다. (PR #30)

### 1. 개요

| 항목 | 내용 |
| ---- | ---- |
| 요구사항 | 모든 API는 최대 3초 이내에 로직을 처리하고 응답한다. (NFR-PTNT-001, NFR-MDR-001) |
| 적용 대상 | `/api/v1/patients/*`, `/api/v1/medical-records/*` (8개 API 전체) + 5일차 User API |
| 구현 방식 | `app/main.py`의 응답 시간 측정 미들웨어(`add_process_time_header`)에서 측정 대상 `SLOW_API_PREFIXES`에 6일차 경로 2개 추가 |
| 기준 시간 | 3초 (`config.py`의 `SLOW_API_THRESHOLD_SECONDS`, 기본 3.0초) |
| 담당 | roberthoh-hub (측정). 다른 담당자 코드는 변경 없음 (모든 요청에 자동 적용) |

### 2. 동작

1. 요청이 들어오면 처리 시작 시각을 기록한다.
2. API 처리가 끝나면 걸린 시간(초)을 계산한다.
3. 응답 헤더 `X-Process-Time`에 걸린 시간을 넣는다. (모든 요청)
4. 측정 대상 경로가 기준 시간(3초)을 넘으면 서버 로그에 경고를 남긴다.
5. 응답 본문과 상태 코드는 바꾸지 않는다.

### 3. 응답 Headers (모든 API에 추가)

| Key | 예시 값 | 설명 |
| --- | ------- | ---- |
| X-Process-Time | `0.0159` | 서버가 요청을 처리하는 데 걸린 시간(초, 소수점 4자리) |

#### 서버 로그 예시 (3초 초과 시)

```text
WARNING  API 응답 시간 초과(NFR): POST /api/v1/medical-records 3.2140초 (기준 3.0초)
```

### 4. 확인 방법

| 방법 | 내용 |
| ---- | ---- |
| Swagger | 각 API 실행 후 Responses의 응답 헤더에서 `x-process-time` 확인 |
| 통합 테스트 | 8개 API의 `X-Process-Time`을 아래 표에 기록하고 모두 3초 미만인지 확인 |
| 서버 로그 | 테스트 중 "응답 시간 초과" 경고가 없는지 확인 |

#### 통합 테스트 기록표

| API | 담당 | X-Process-Time (초) | 3초 이내 |
| --- | ---- | ------------------- | -------- |
| POST /patients | cmj172033 | | |
| GET /patients | Chae-Eun Seo | | |
| GET /patients/{patient_id} | vancouver1126 | | |
| PATCH /patients/{patient_id} | vancouver1126 | | |
| DELETE /patients/{patient_id} | roberthoh-hub | 0.0139 (개인 테스트) | ✅ |
| POST /medical-records | roberthoh-hub | 0.0159 (개인 테스트) | ✅ |
| GET /patients/{patient_id}/medical-records | cmj172033 | | |
| GET /medical-records/{record_id} | Chae-Eun Seo | | |

### 5. 비고

- 진료기록 등록은 파일 저장이 있어 가장 오래 걸리는 API다. 통합 테스트에서 큰 이미지(수 MB)로도 확인한다.
- 환자 목록 조회는 필터를 SQL `WHERE`로 처리해야 환자 수가 늘어도 3초를 넘지 않는다.
- `X-Process-Time`은 서버 안에서 걸린 시간이다. 네트워크 시간은 포함하지 않으므로 Swagger에 보이는 전체 시간보다 짧게 나온다.
- 기준 시간을 넘어도 요청을 중단하지 않는다. 측정과 경고만 하며, 원인은 로그를 보고 해당 API 담당자가 고친다.

---

## 10. 구현 파일

| 파일 | 내용 | 담당 | 상태 |
| ---- | ---- | ---- | ---- |
| `app/core/dependencies.py`, `app/core/config.py`, `app/schemas/patient.py`(공통 부분), `app/schemas/medical_record.py`, `app/services/lookups.py`, `app/services/xray_storage.py`, `app/main.py`, `.gitignore` | 공동 뼈대 · API 성능 측정 | roberthoh-hub | 병합 (PR #30) |
| `app/apis/medical_records.py` → `create_medical_record()` / `app/apis/patients.py` → `delete_patient()` | 진료기록 등록, 환자 삭제 | roberthoh-hub | 병합 (PR #31) |
| `app/apis/patients.py` → `create_patient()`, `list_patient_medical_records()` / `app/schemas/patient.py` → `PatientCreateRequest` | 환자 등록, 진료기록 목록 | cmj172033 | 구현 중 |
| `app/apis/patients.py` → `list_patients()` / `app/apis/medical_records.py` → `get_medical_record()` | 환자 목록, 진료기록 상세 | Chae-Eun Seo | 구현 중 |
| `app/apis/patients.py` → `get_patient()`, `update_patient()` / `app/schemas/patient.py` → `PatientUpdateRequest` | 환자 상세, 환자 수정 | vancouver1126 | 구현 중 |

---

## 협의 필요 사항

| # | 항목 | 현재 작성안 | 관련 |
| - | ---- | ----------- | ---- |
| 1 | 환자 수정에 빈 JSON `{}` 요청 | 400 `수정할 정보를 입력해 주세요.` | 4번 (vancouver1126) |
| 2 | 환자 수정에 허용되지 않은 필드(`age`, `gender` 등) | 422 (`extra="forbid"`) — 무시하는 방법도 가능 | 4번 (vancouver1126) |
| 3 | 진료기록 목록 명세 끊긴 부분 | 공통 규칙 기준으로 채움 | 7번 (cmj172033 확인) |

# 5일차 USER API 설계 명세서

- 담당자: vancouver1126
- 담당 기능: 마이페이지 조회, 회원 정보 수정, 비밀번호 변경, 회원 탈퇴
- 작업 브랜치: `feat/mypage`
- Base URL: `/api/v1/users`
- 관련 요구사항: REQ-USER-006 ~ REQ-USER-009

## 1. 공통 설계 규칙

- 인증 방식: JWT Access Token
- Access Token 유효기간: 30분
- Refresh Token 유효기간: 7일
- 공통 응답 스키마: `UserResponse`
- Enum: `app/models/enums.py` 참조
- 비밀번호 및 hashed_password 응답 제외
- 오류 메시지는 한국어 detail 형식으로 반환
- API 응답 시간: 3초 이내

### 공통 UserResponse

```python
class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    phone_number: str
    gender: Gender
    department: Department
    role: Role
    is_active: bool
```

※ 문자열 필드의 Nullable 여부는 실제 공통 Schema를 따른다.

### 공통 Enum

| 항목 | 허용 값 |
|---|---|
| Gender | male, female |
| Department | developer, medical team, researcher |
| Role | pending, staff, admin |

---

## 2. 마이페이지 조회

### API 개요

| 항목 | 내용 |
|---|---|
| 요구사항 ID | REQ-USER-006 |
| Method | GET |
| Endpoint | /api/v1/users/me |
| 설명 | 로그인한 사용자의 회원 정보를 조회한다. |
| 인증 필요 여부 | Y |
| CRUD | Read |

### Request

**Header**

```
Authorization: Bearer <access_token>
```

**Body:** 없음

**Path Parameter:** 없음

**Query Parameter:** 없음

### Response

**200 OK**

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

### Error Response

| Status Code | 설명 |
|---|---|
| 401 | 인증 정보가 없거나 유효하지 않은 경우 |
| 403 | 계정의 접근이 허용되지 않는 경우 |

### Workflow

1. Access Token을 검증한다.
2. 토큰에서 사용자 ID를 확인한다.
3. users 테이블에서 해당 사용자를 조회한다.
4. UserResponse를 통해 회원 정보를 반환한다.

### 비고

- 공통 get_current_user 인증 함수를 사용한다.
- 다른 사용자의 정보를 조회할 수 없다.
- URD에서 요구하는 화면 표시 항목은 이름, 이메일, 부서, 성별, 전화번호, 권한 6개이다.
- 공통 UserResponse 8개 필드 반환 여부는 팀 공통 Schema를 따른다.

---

## 3. 회원 정보 수정

### API 개요

| 항목 | 내용 |
|---|---|
| 요구사항 ID | REQ-USER-007 |
| Method | PATCH |
| Endpoint | /api/v1/users/me |
| 설명 | 로그인한 사용자의 부서 및 전화번호를 수정한다. |
| 인증 필요 여부 | Y |
| CRUD | Update |

### Request

**Header**

```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Body**

| 필드명 | 타입 | 필수 여부 | 설명 |
|---|---|---|---|
| department | Department | N | 변경할 부서 |
| phone_number | string | N | 변경할 전화번호 |

**요청 예시**

```json
{
  "department": "medical team",
  "phone_number": "01098765432"
}
```

### Response

**200 OK**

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

### Error Response

| Status Code | 설명 |
|---|---|
| 400 | 수정할 항목이 없는 경우 |
| 401 | 인증 실패 |
| 403 | 계정의 접근이 허용되지 않는 경우 |
| 409 | 다른 회원의 전화번호와 중복되는 경우 |
| 422 | 입력 데이터 형식이 올바르지 않은 경우 |

### Workflow

1. Access Token을 검증한다.
2. 현재 로그인한 사용자를 확인한다.
3. 변경할 부서 및 전화번호의 유효성을 검증한다.
4. 전화번호 중복 여부를 확인한다.
5. 요청에 포함된 필드만 수정한다.
6. DB에 변경사항을 저장한다.
7. 수정된 회원 정보를 반환한다.

### 비고

- 부서 및 전화번호만 수정 가능하다.
- 전화번호는 하이픈 없이 숫자로 입력한다.
- 요청하지 않은 필드는 기존 값을 유지한다.
- 이름, 이메일, 성별, 권한 등의 수정은 허용하지 않는다.
- 전화번호는 DB에서 Unique 제약조건을 가진다.

---

## 4. 비밀번호 변경

### API 개요

| 항목 | 내용 |
|---|---|
| 요구사항 ID | REQ-USER-008 |
| Method | PATCH |
| Endpoint | /api/v1/users/me/password |
| 설명 | 기존 비밀번호를 검증한 후 새 비밀번호로 변경한다. |
| 인증 필요 여부 | Y |
| CRUD | Update |

### Request

**Header**

```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Body**

| 필드명 | 타입 | 필수 여부 | 설명 |
|---|---|---|---|
| current_password | string | Y | 기존 비밀번호 |
| new_password | string | Y | 새로운 비밀번호 |

**요청 예시**

```json
{
  "current_password": "OldPassword123!",
  "new_password": "NewPassword456!"
}
```

### Response

**200 OK**

```json
{
  "message": "비밀번호가 변경되었습니다."
}
```

### Error Response

| Status Code | 설명 |
|---|---|
| 400 | 기존 비밀번호 불일치 또는 새 비밀번호 정책 위반 |
| 401 | 인증 실패 |
| 403 | 계정의 접근이 허용되지 않는 경우 |
| 422 | 필수 입력값 누락 또는 데이터 타입 오류 |

**비밀번호 정책 위반 예시**

```json
{
  "detail": "비밀번호는 대소문자, 특수문자, 숫자를 각 1개씩 포함한 8자리 이상이어야 합니다."
}
```

### Workflow

1. Access Token을 검증한다.
2. 현재 로그인한 사용자를 확인한다.
3. 기존 비밀번호와 DB의 hashed_password를 검증한다.
4. 새로운 비밀번호의 유효성을 검증한다.
5. 새로운 비밀번호를 해싱한다.
6. DB의 hashed_password를 업데이트한다.
7. 변경 완료 응답을 반환한다.

### 비고

- 비밀번호는 8자 이상이어야 한다.
- 대문자, 소문자, 숫자, 특수문자를 각각 1개 이상 포함해야 한다.
- 공통 security.py의 해싱 및 검증 함수를 사용한다.
- 원본 비밀번호는 DB에 저장하지 않는다.
- 비밀번호 변경 후 기존 토큰의 무효화 여부는 팀 협의가 필요하다.

---

## 5. 회원 탈퇴

### API 개요

| 항목 | 내용 |
|---|---|
| 요구사항 ID | REQ-USER-009 |
| Method | DELETE |
| Endpoint | /api/v1/users/me |
| 설명 | 로그인한 사용자의 계정 및 삭제 대상 회원 정보를 삭제한다. |
| 인증 필요 여부 | Y |
| CRUD | Delete |

### Request

**Header**

```
Authorization: Bearer <access_token>
```

**Body:** 없음

**Path Parameter:** 없음

**Query Parameter:** 없음

### Response

**204 No Content**

응답 Body 없음.

### Error Response

| Status Code | 설명 |
|---|---|
| 401 | 인증 실패 또는 존재하지 않는 회원 |
| 403 | 계정의 접근이 허용되지 않는 경우 |
| 409 | 관련 데이터의 참조 무결성 문제 |
| 500 | 회원탈퇴 처리 중 서버 오류 |

### Workflow

1. Access Token을 검증한다.
2. 현재 로그인한 사용자를 확인한다.
3. 회원과 연결된 데이터 및 FK 관계를 확인한다.
4. 팀에서 확정한 데이터 삭제 정책을 적용한다.
5. users 테이블에서 회원 정보를 삭제한다.
6. DB Transaction을 Commit한다.
7. Refresh Token 쿠키 및 인증 상태를 정리한다.
8. 204 No Content를 반환한다.

### 비고

- URD에 따라 회원 정보는 즉시 삭제한다.
- 회원 계정은 Hard Delete를 기본 설계 방향으로 한다.
- 기존 xray_images의 uploader_id는 SET NULL 정책을 사용한다.
- X-ray 영상 및 진료 기록 삭제 범위는 팀 협의 후 확정한다.
- 탈퇴한 사용자의 기존 토큰으로 API 접근 및 재발급이 불가능해야 한다.
- 회원탈퇴 테스트는 전체 API 테스트 중 마지막으로 진행한다.

---

## 6. 구현 대상 파일

| 파일 | 역할 |
|---|---|
| app/schemas/me.py | UserUpdateRequest, PasswordChangeRequest 정의 |
| app/apis/me.py | 담당 API 4개 구현 |


# 7일차 폐렴 예측 API 설계

> **📌 병합 순서와 충돌 규칙**
>
> | 구분 | 내용 |
> | --- | --- |
> | 공유 파일 | `app/apis/medical_records.py` · `app/services/ai_analysis_service.py` · `app/repositories/ai_analysis_repository.py` · `app/schemas/ai_analysis_result.py` · `static/pages.js` · `docs/7일차_폐렴예측_API_설계.md` |
> | 병합 순서 | ① 응답 스키마 (VAN) → ② 목록 조회 (CES) → ③ 예측 실행 (CMJ) → ④ 성능·평가 결과 기록 (RH → VAN 취합) |
> | 양쪽 남기기 | 같은 파일에서 **서로 다른 `TODO [담당자]` 블록**을 고친 경우, 이 문서의 측정 결과 행처럼 **각자 추가한 내용** |
> | 한쪽만 남기기 | `공통 (완성)` 표시가 있는 함수·상수, import 정리, 라우터 데코레이터는 **`dev` 쪽**을 남긴다. 자기 TODO 블록 안은 **담당자 쪽**을 남긴다. |
> | 기준 브랜치 | 기능 브랜치는 `dev`에서 만들고 PR base는 `dev`. 충돌은 최신 `dev`를 받아 자기 브랜치에서 해결한다. |

> 흉부 X-ray 기반 폐렴 환자 관리 백오피스 · REQ-PRED-001, REQ-PRED-002, NFR-PRED-001, NFR-PRED-002  
> 작성 · 팀 공동 명세 (공통 문서 VAN, 모델·공통 코드 RH, 예측 실행 CMJ, 이력 조회 CES)  
> 기준 · 7일차 사용자 요구사항 정의서와 팀 저장소 `dev`의 PR #36(모델) · PR #37(공통 코드 틀) 반영 상태  
> 상태 · 구현 · 검증 완료 (2026-12-09). API 성능(NFR-PRED-002)은 충족, 모델 평가(NFR-PRED-001)는 샘플 모델 한계로 미달 — 4절 · 5절, `docs/7일차_폐렴예측_API_테스트결과.md` 참고.

## 목차

| 절 | 요구사항 | 구분 | API 또는 확인 방법 | 담당안 |
| --- | --- | --- | --- | --- |
| 0 | 공통 설계 규칙 | 공통 | 인증·권한, 응답 스키마, 모델 연결 | VAN · RH |
| 3.1 | REQ-PRED-001 · AI 폐렴 예측 | 기능 | `POST /api/v1/medical-records/{record_id}/predict` | CMJ |
| 3.2 | REQ-PRED-002 · 예측 결과 목록 조회 | 기능 | `GET /api/v1/medical-records/{record_id}/analyses` | CES |
| 4 | NFR-PRED-001 · AI 모델 평가 기준 | 비기능 | 검증 데이터에서 Recall·Accuracy 산출 | RH 측정 · VAN 취합 |
| 5 | NFR-PRED-002 · API 성능 | 비기능 | API 응답 시간 3초 이내 | RH 측정 · VAN 취합 |
| 6 | 통합 테스트와 병합 | 검수 | Swagger · 진료기록 상세 화면 | 팀 전체 |
| 7 | 요구사항 추적표 | 검수 | 요구사항 항목별 반영 위치 | VAN |

## 0. 공통 설계 규칙

### 0-1. 기본 정보

| 항목 | 내용 |
| --- | --- |
| 기본 경로 | `/api/v1/medical-records` |
| 인증 | 두 API 모두 `Authorization` 헤더로 Bearer 액세스 토큰을 받는다. |
| 권한 | 요구사항의 **사내 의료인·개발팀·연구자**는 회원 부서 `medical team`·`developer`·`researcher`에 해당한다. 세 부서 모두 이용할 수 있어야 하므로 부서를 제한하는 `MedicalUser`가 아니라 `StaffUser`를 사용한다. 활성 상태이면서 역할이 `staff` 또는 `admin`인 계정이 통과하고, 승인 대기(`pending`) 계정은 403이다. |
| 요청 범위 | 현재 진료기록의 `record_id`를 경로에서 받는다. 두 API 모두 요청 본문과 쿼리 파라미터가 없다. |
| 입력 이미지 | 진료기록 등록 시 저장한 흉부 X-ray를 서버에서 읽는다. 진료기록 상세 화면도 기존 `xray_image_url`을 사용해 사진을 표시한다. |
| 이미지 선택 | X-ray가 여러 장이면 `id`가 가장 작은 이미지를 사용한다. 상세 화면의 `xray_image_url`도 같은 이미지를 가리키도록 맞춘다 (6-3 확인 사항 1). |
| 성공 응답 | JSON. 예측 실행은 객체 하나, 이력 조회는 객체 배열을 반환한다. |
| 라우터 | `app/apis/medical_records.py` |
| 적용 모델 | 팀 샘플 가중치 `worker/models/pneumonia_model.pth`. 모델 식별자는 `worker/model.py`의 `MODEL_NAME`을 사용한다. |

사용자가 경험하는 흐름은 **진료기록 상세 → AI 예측 결과보기 클릭 → 예측 결과 저장 또는 기존 결과 반환 → 같은 페이지의 AI 예측 결과 섹션에 이력 다시 표시** 순서다. 같은 진료기록이라도 모델 버전이 바뀌면 새 모델의 결과를 따로 저장할 수 있도록 모델 식별자에 버전을 포함한다.

### 0-2. 공통 응답 스키마 (`AiAnalysisResponse`)

| 필드명 | JSON 타입 | 설명 | 요구사항 항목 |
| --- | --- | --- | --- |
| `id` | integer | DB에 저장된 예측 결과의 고유 ID | 고유 ID |
| `record_id` | integer | 예측에 사용한 진료기록 ID | — |
| `is_pneumonia` | boolean | 모델이 폐렴으로 분류하면 `true`, 정상으로 분류하면 `false` | 폐렴 여부 |
| `confidence` | number | 모델이 선택한 분류의 점수. 0~100 범위의 숫자로, 소수 둘째 자리까지 반올림한다. | Confidence |
| `heatmap_url` | string 또는 `null` | 병변 표시 이미지(히트맵)의 URL. 제공할 이미지가 없으면 `null` | Hitmap Image URL (선택) |
| `ai_model` | string | 예측에 사용한 모델의 식별자. 현재 모델은 `SimpleCNN-Pneumonia-v1` | 사용한 모델 |
| `created_at` | string | 예측 결과가 최초로 저장된 시각(예측 수행 일시). 기존 API와 같은 ISO 8601 형식 | 예측 수행 일시 |

- 모델의 `predict_image()`는 선택한 클래스의 점수를 0~1 범위로 반환한다. 서비스의 `run_prediction()`에서 한 번만 100을 곱하고 소수 둘째 자리까지 반올림한다. 예를 들어 0.7709는 응답에서 숫자 77.09가 되며 화면에서 %를 붙인다.
- `confidence`는 모델이 **선택한 클래스의 점수**다. `is_pneumonia`가 `false`이면 `confidence`는 정상으로 분류한 쪽의 점수다.
- DB의 `confidence`는 `Numeric(5, 2)`로 저장한다. 응답에서는 숫자로 내보내 화면과 형식을 맞춘다.
- 요구사항에서 히트맵은 선택 사항이므로 이번 작업안에서는 히트맵 생성 기능을 생략한다. DB 열이 필수(NOT NULL)이므로 빈 문자열을 저장하고, 응답 스키마에서 `null`로 변환한다.

### 0-3. 공통 오류 응답

| 상태 코드 | 상황 | detail 또는 응답 형식 |
| --- | --- | --- |
| 401 | 토큰 누락 | 기존 인증 처리의 `Not authenticated` |
| 401 | 유효하지 않거나 만료된 토큰 | 인증 정보가 유효하지 않습니다. 다시 로그인해 주세요. |
| 403 | 비활성 계정 | 비활성화된 사용자입니다. |
| 403 | 승인 대기 등 업무 권한이 없는 계정 | 권한이 부여되지 않은 사용자입니다. 관리자에게 권한을 요청해 주세요. |
| 404 | 현재 진료기록이 없음 | 진료기록을 찾을 수 없습니다. |
| 422 | `record_id`가 정수 형식이 아님 | FastAPI 기본 검증 오류 |

일반 오류는 `{"detail": "오류 메시지"}` 형식이다. 예측용 X-ray 관련 오류는 3.1에서 다룬다.

### 0-4. 모델과 서버 연결

| 구성 | 역할 | 상태 |
| --- | --- | --- |
| `worker/model.py` | `load_model()`로 샘플 모델과 가중치를 메모리에 올린다. `predict_image(이미지 경로)`는 폐렴 여부와 선택한 클래스의 점수를 반환한다. | 완료 (PR #36) |
| `app/main.py` | 서버 시작 시 `load_model()`을 호출한다. | 완료 (PR #37) |
| `app/services/xray_storage.py` | 진료기록에 저장된 이미지 URL로 서버의 이미지 파일 경로를 찾는다. | 완료 (PR #37) |
| `app/services/ai_analysis_service.py` | 진료기록과 기존 예측을 확인한다. 새 예측이 필요하면 모델을 호출하고 점수를 변환한다. | `run_prediction()` 완료 · `predict()` CMJ · `list_by_record()` CES |
| `app/repositories/ai_analysis_repository.py` | 진료기록·모델별 기존 결과 조회, 새 결과 저장, 이력 목록 조회를 맡는다. | `create()` 완료 · `get_by_record_and_model()` CMJ · `list_by_record()` CES |
| `app/schemas/ai_analysis_result.py` | 두 API의 응답 필드와 JSON 타입을 통일한다. | 필드 완료 · `heatmap_url` null 변환 VAN |
| `app/apis/medical_records.py` | 요청을 받아 권한을 확인하고, 서비스 결과를 JSON 응답으로 반환한다. | 라우터 틀 완료 · 반환 연결 CMJ · CES |

PR #36에서 모델 코드와 가중치, 패키지 설정이, PR #37에서 서버 시작 연결과 두 API의 공통 코드 틀이 `dev`에 반영됐다. 남은 구현은 위 표에서 담당자가 표시된 `TODO` 블록이다.

## 3.1 폐렴 예측 실행 API (REQ-PRED-001)

### 1. API 개요

| 항목 | 내용 |
| --- | --- |
| 메서드와 경로 | `POST /api/v1/medical-records/{record_id}/predict` |
| 호출 시점 | 진료기록 상세 화면에서 **AI 예측 결과보기** 버튼을 누를 때 |
| 접근 권한 | `StaffUser` (의료인·개발팀·연구자 중 승인된 계정) |
| 성공 상태 | 200 OK. 새로 저장한 결과와 기존 결과 재사용에 같은 응답 형식을 사용한다. |
| 재사용 규칙 | 같은 진료기록 + 같은 모델(`MODEL_NAME`)의 저장 결과가 있으면 **모델을 실행하지 않고** 저장된 행을 반환한다. |

### 2. 요청 (Request)

| 구분 | 이름 | 타입 | 설명 |
| --- | --- | --- | --- |
| 헤더 | `Authorization` | string | `Bearer <access_token>` |
| 경로 | `record_id` | integer | 예측할 진료기록 ID |

사진은 해당 진료기록에서 읽으므로 요청은 경로의 ID만 전달한다.

### 3. 처리 순서

1. 진료기록을 확인한다. 해당 ID가 없으면 404를 반환한다.
2. `record_id`와 현재 모델의 `MODEL_NAME`이 일치하는 저장 결과를 조회한다. 기존 결과가 있으면 AI 추론 없이 그 행을 그대로 반환한다. 기존 결과 확인은 X-ray 파일 검사보다 먼저 한다.
3. 새 예측이 필요하면 진료기록의 X-ray 중 `id`가 가장 작은 이미지를 고른다. 등록된 이미지가 없으면 400, DB에 등록된 이미지 파일을 디스크에서 찾을 수 없으면 404를 반환한다.
4. 사진을 모델에 넣어 예측하고, 점수를 응답 단위로 바꿔 결과를 저장한다.
5. 저장한 행을 공통 응답 스키마로 반환한다. 화면은 예측 이력 조회 API를 다시 호출해 같은 페이지의 AI 예측 결과 섹션을 갱신한다.

### 4. 응답 (Response)

#### 성공 예시 · 200 OK

처음 요청에서 아래 행을 저장한 경우, 같은 진료기록과 같은 모델로 다시 요청하면 `id`와 `created_at`이 같은 행을 돌려준다.

~~~json
{
  "id": 17,
  "record_id": 42,
  "is_pneumonia": true,
  "confidence": 77.09,
  "heatmap_url": null,
  "ai_model": "SimpleCNN-Pneumonia-v1",
  "created_at": "2026-12-08T15:30:00"
}
~~~

#### 실패 응답

detail 문구는 `app/services/ai_analysis_service.py`의 상수와 같다.

| 상태 코드 | 상황 | detail | 코드 상수 |
| --- | --- | --- | --- |
| 400 | 새 예측이 필요한 진료기록에 등록된 X-ray가 없음 | 진료기록에 X-Ray 이미지가 없어 예측할 수 없습니다. | `NO_XRAY_MESSAGE` |
| 404 | 진료기록이 없음 | 진료기록을 찾을 수 없습니다. | `RECORD_NOT_FOUND` |
| 404 | 새 예측에 사용할 이미지 파일이 디스크에 없음 | X-Ray 이미지 파일을 찾을 수 없습니다. | `XRAY_FILE_NOT_FOUND_MESSAGE` |
| 401 · 403 · 422 | 인증·권한·경로 오류 | 0-3 공통 오류 형식 | — |

## 3.2 폐렴 예측 결과 목록 조회 API (REQ-PRED-002)

### 1. API 개요

| 항목 | 내용 |
| --- | --- |
| 메서드와 경로 | `GET /api/v1/medical-records/{record_id}/analyses` |
| 호출 시점 | 진료기록 상세 화면을 열거나 예측 실행에 성공한 뒤 |
| 접근 권한 | `StaffUser` (의료인·개발팀·연구자 중 승인된 계정) |
| 조회 기준 | 화면에서 선택한 진료기록의 저장된 예측 이력 |
| 정렬 | `created_at` 내림차순. 시각이 같으면 `id` 내림차순 |
| 성공 상태 | 200 OK. 저장된 결과가 없으면 빈 배열 `[]`을 반환한다. |

### 2. 요청 (Request)

| 구분 | 이름 | 타입 | 설명 |
| --- | --- | --- | --- |
| 헤더 | `Authorization` | string | `Bearer <access_token>` |
| 경로 | `record_id` | integer | 예측 이력을 조회할 진료기록 ID |

### 3. 응답 (Response)

#### 성공 예시 · 200 OK

~~~json
[
  {
    "id": 17,
    "record_id": 42,
    "is_pneumonia": true,
    "confidence": 77.09,
    "heatmap_url": null,
    "ai_model": "SimpleCNN-Pneumonia-v1",
    "created_at": "2026-12-08T15:30:00"
  }
]
~~~

#### 실패 응답

| 상태 코드 | 상황 | detail |
| --- | --- | --- |
| 404 | 진료기록이 없음 | 진료기록을 찾을 수 없습니다. |
| 401 · 403 · 422 | 인증·권한·경로 오류 | 0-3 공통 오류 형식 |

### 4. 화면 연동

- 흉부 X-ray 사진은 기존 진료기록 상세 응답의 `xray_image_url`을 사용한다. AI 예측 결과 섹션은 이력 API가 반환한 배열을 표시한다.
- 요구사항의 목록 항목은 **고유 ID, 폐렴 여부, Confidence, 히트맵 URL, 예측 수행 일시, 사용 모델** 6개이며, 6개 모두 화면에 보여야 한다.
- 현재 `static/pages.js`의 `renderRecordDetail()` 이력 표는 수행 일시·폐렴 여부·Confidence·사용 모델 4개만 표시한다. **결과 ID와 히트맵 URL 열을 추가**한다 (담당안: CES, 목록 조회와 같은 PR). `heatmap_url`이 `null`이면 해당 칸에 ‘없음’을, 값이 있으면 링크를 표시한다.

| 화면 열 | 응답 필드 | 현재 화면 | 조치 |
| --- | --- | --- | --- |
| 결과 ID | `id` | 없음 | 추가 |
| 수행 일시 | `created_at` | 있음 | 유지 |
| 폐렴 여부 | `is_pneumonia` | 있음 (Positive/Negative) | 유지 |
| Confidence | `confidence` | 있음 (뒤에 %) | 유지 |
| 히트맵 | `heatmap_url` | 없음 | 추가 (`null`이면 ‘없음’) |
| 사용 모델 | `ai_model` | 있음 | 유지 |

## 4. AI 모델 평가 기준 (NFR-PRED-001)

라벨이 있는 평가 데이터에서 모델 예측을 실제 라벨과 비교한다. 폐렴을 양성 클래스로 두고 아래 네 건수를 집계한다.

| 약어 | 영문 풀네임 | 실제 라벨 | 모델 예측 | 의미 |
| --- | --- | --- | --- | --- |
| TP | True Positive | 폐렴 | 폐렴 | 폐렴 환자를 폐렴으로 진단 |
| FP | False Positive | 정상 | 폐렴 | 정상인을 폐렴으로 오진 |
| FN | False Negative | 폐렴 | 정상 | 폐렴 환자를 정상으로 오진 (⚠️ 가장 위험) |
| TN | True Negative | 정상 | 정상 | 정상인을 정상으로 진단 |

| 지표 | 계산식 | 요구사항 기준 | 측정 결과 | 판정 |
| --- | --- | --- | --- | --- |
| Recall (민감도) | TP / (TP + FN) | **최소 0.90** (목표 범위 0.90~0.95) | 0.8000 (312 / 390) | **미달** |
| Accuracy (정확도) | (TP + TN) / 전체 표본 수 | 보조 지표, 0.80 이상 (목표 범위 0.80~0.90) | 0.7949 (496 / 624) | **미달** |

Recall을 먼저 확인한다. 실제 폐렴 사례를 정상으로 분류하는 FN이 늘면 Recall이 낮아진다. Recall이 0.90 미만이면 **미달**로 표시하고, 이번 과제에서는 샘플 모델을 쓰므로 원인과 개선 방향(예: 분류 기준값 조정, 재학습)을 함께 적는다.

평가 결과를 적을 때는 **모델 이름, 평가 데이터 이름·장수, TP·FP·FN·TN, 사용한 전처리와 클래스 순서**를 함께 기록한다. 샘플 이미지로 예측값이 돌아오는지 확인하는 작업은 동작 테스트로 기록한다. 위 평가 수치는 라벨이 있는 평가 세트로 확인한 값을 넣는다.

### 4-1. 평가 결과 (2026-12-08, RH 측정)

| 항목 | 내용 |
| --- | --- |
| 모델 | `SimpleCNN-Pneumonia-v1` (`worker/models/pneumonia_model.pth`) |
| 평가 데이터 | Kaggle *Chest X-Ray Images (Pneumonia)* `chest_xray/test` · 정상 234장 + 폐렴 390장 = 624장 |
| TP · FP · FN · TN | 312 · 50 · 78 · 184 |
| 전처리 · 클래스 순서 | Grayscale → Resize(128, 128) → ToTensor · `PNEUMONIA_INDEX = 1` (확인 완료) |
| 측정 도구 | `worker/evaluate.py` (서버 `predict_image()`와 같은 모델 · 전처리) |

- **판정**: Recall 0.8000, Accuracy 0.7949로 두 기준 모두 **미달**이다. 폐렴 390장 중 78장(20%)을 정상으로 놓쳤다(FN).
- **원인**: 과제 샘플 모델은 2 에포크만 학습한 연습용 SimpleCNN이다. 128×128 흑백으로 줄이면서 병변 정보가 손실됐을 수 있다.
- **기준값 조정만으로는 부족**: 폐렴 확률 기준을 0.3으로 낮추면 Recall은 0.9179로 충족하지만 Accuracy가 0.7933으로 떨어진다. 0.3~0.7 중 두 기준을 함께 만족하는 값은 없다.
- **개선 방향**: 에포크를 늘린 재학습, 클래스 불균형 보정, 데이터 증강, 사전학습 모델 전이학습. 이번 과제에서는 샘플 모델을 그대로 쓰고 미달 사실과 개선 방향을 기록한다.
- 자세한 혼동 행렬 · 기준값별 표 · 해석은 `docs/7일차_폐렴예측_API_테스트결과.md` 2~3장에 있다.

## 5. API 성능 (NFR-PRED-002)

요구사항은 **모든 API가 3초 이내에 응답**하는 것이다. 기존 API는 5·6일차 성능 측정 결과를 따르고, 이번 기능에서는 신규 두 API를 측정한다. 기존 미들웨어가 붙이는 `X-Process-Time` 헤더(초)로 서버 처리 시간을 기록하고, 클라이언트가 실제로 응답을 받기까지 걸린 시간은 브라우저 개발자 도구 Network 탭의 Time 값이나 `curl -w "%{time_total}"`로 함께 확인한다. (현재 Swagger 설정은 요청 소요 시간을 화면에 표시하지 않는다.)

| 측정 시나리오 | 측정 방법 | 기준 | 최대 시간 | 판정 |
| --- | --- | --- | --- | --- |
| POST · 새 예측 | 현재 모델의 저장 결과가 없는 기록으로 5회 | 최대 3.0000초 이하 | 0.0133초 (전체 0.0147초) | **충족** |
| POST · 기존 결과 재사용 | 예측 결과가 있는 기록으로 5회 | 최대 3.0000초 이하 | 0.0026초 (전체 0.0040초) | **충족** |
| GET · 예측 이력 조회 | 저장된 결과가 있는 기록으로 5회 | 최대 3.0000초 이하 | 0.0036초 (전체 0.0050초) | **충족** |

새 예측과 저장 결과 재사용을 따로 측정한다. 새 예측은 매번 기존 결과가 없는 기록을 사용해 모델 실행을 포함한 시간을 잰다. 서버 시작 때 모델을 메모리에 올린 다음 첫 예측을 실행한다.

측정 결과 (2026-12-08, RH): 로컬 맥 · `uv run fastapi dev --port 8080` · SQLite. 워밍업 1회를 제외하고 시나리오마다 5회 측정했으며, 모든 요청이 `200`이었다. 새 예측은 진료기록 ID 2~6에서 한 번씩, 재사용과 목록은 ID 1에서 5회씩 측정했다. 재사용(평균 0.0024초)이 새 예측(평균 0.0109초)보다 약 4.5배 빨라, 같은 진료기록 · 같은 모델이면 모델을 다시 실행하지 않는다는 것도 확인됐다. 회차별 값과 터미널 캡처는 `docs/7일차_폐렴예측_API_테스트결과.md` 4-3에 있다.

## 6. 통합 테스트와 병합

### 6-1. 통합 테스트

테스트 서버의 Swagger (`/docs`)에서 승인된 계정으로 로그인한 뒤, 테스트용 X-ray를 포함한 진료기록을 준비한다.

| 순서 | 확인 상황 | 기대 결과 | 요구사항 |
| --- | --- | --- | --- |
| 1 | 예측 결과가 없는 진료기록에서 GET 이력 조회 | 200과 빈 배열 `[]` | REQ-PRED-002 |
| 2 | 같은 진료기록에서 POST 예측 실행 | 200. 새 결과 ID와 `created_at`을 기록한다. | REQ-PRED-001 |
| 3 | 같은 진료기록, 같은 모델로 POST 재호출 | 200. 2번과 같은 `id`·`created_at`을 반환하고 이력에 행이 추가되지 않는다. | REQ-PRED-001 |
| 4 | GET 이력 조회와 상세 화면 확인 | 200. 방금 저장한 행이 보인다. 화면에서 원본 X-ray와 이력의 **6개 항목(ID·폐렴 여부·Confidence·히트맵·수행 일시·사용 모델)**을 확인한다. | REQ-PRED-001 · 002 |
| 5 | 존재하지 않는 진료기록 ID로 두 API 호출 | 각각 404 | 공통 |
| 6 | 저장한 예측 결과와 사진이 모두 없는 기록으로 POST | 400 | REQ-PRED-001 |
| 7 | 이미지 등록 정보는 있고 파일이 없는 새 기록으로 POST | 404 | REQ-PRED-001 |
| 8 | 승인 대기 계정 및 승인된 의료인·개발팀·연구자 계정으로 호출 | 대기 계정 403. 승인된 세 부서 계정은 모두 요청 조건에 맞는 정상 응답을 받는다. | REQ-PRED-001 · 002 |
| 9 | 새 예측·재사용·목록 조회 시간 기록 | 각 시나리오에서 응답 시간이 3초 이내 | NFR-PRED-002 |
| 10 | 라벨이 있는 평가 세트로 Recall·Accuracy 산출 | Recall ≥ 0.90, Accuracy ≥ 0.80 여부를 4절에 기록 | NFR-PRED-001 |

### 6-2. 역할과 반영 순서

1. RH가 모델을 서버 시작 과정에 연결하고 공통 코드 틀을 `dev`에 반영한다. → **완료 (PR #36, #37)**
2. VAN이 응답 스키마의 `heatmap_url` 변환을, CES와 CMJ가 각각 목록 조회(화면 열 추가 포함)와 예측 실행을 구현한다. 병합 순서는 **스키마 → 목록 조회 → 예측 실행**이다.
3. 각 담당자가 구현과 명세를 대조한다. RH의 성능 측정값과 모델 평가 결과를 모아 명세에 기록하고 화면도 함께 확인한다. → **완료 (PR #43 측정, 이 문서 4·5절 반영)**
4. 이 문서를 팀 저장소의 **`docs/7일차_폐렴예측_API_설계.md`**에 두고, 팀의 브랜치 전략에 따라 `dev`를 거쳐 **`main`**에 반영한다.

### 6-3. 구현 전 확인 사항

1. **이미지 선택 일치** · `MedicalRecord.xray_images` 관계에 정렬 기준이 없어, 상세 응답의 `images[0]`이 항상 `id`가 가장 작은 이미지라고 보장되지 않는다. 예측은 `min(record.xray_images, key=lambda i: i.id)`로 고르고, 상세 응답도 같은 방식으로 맞추거나 관계에 `order_by`를 지정한다.
2. **중복 클릭** · 버튼을 빠르게 두 번 누르면 같은 진료기록·모델의 결과가 두 행 저장될 수 있다. 조회 함수는 `.limit(1)`로 한 행만 쓰므로 응답에는 문제가 없지만, 화면에서 요청 중 버튼을 비활성화하면 중복 저장을 줄일 수 있다.
3. **`created_at` 시간대** · SQLite의 기본값 `now()`는 UTC로 저장되고 응답에는 시간대 표기가 없다. 기존 API와 같은 동작이므로 이번 범위에서는 유지하되, 화면 시각이 9시간 다르게 보이면 팀에서 일괄 처리 방식을 정한다. → **8일차 해결**: 응답은 그대로 두고 화면의 `utils.formatDateTime`(Asia/Seoul)이 UTC를 한국 시각으로 바꿔 표시한다.

## 7. 요구사항 추적표

| 요구사항 ID | 요구사항 항목 | 반영 위치 |
| --- | --- | --- |
| REQ-PRED-001 | 의료인·개발팀·연구자 권한 | 0-1 권한, 6-1 순서 8 |
| REQ-PRED-001 | 진료기록 상세 페이지의 AI 예측 결과보기 버튼 | 3.1-1 호출 시점 |
| REQ-PRED-001 | 진료기록 저장 시 업로드한 X-ray 사용 | 0-1 입력 이미지, 3.1-3 처리 순서 3 |
| REQ-PRED-001 | 같은 진료기록·같은 모델이면 추론 없이 저장 결과 응답 | 3.1-1 재사용 규칙, 3.1-3 처리 순서 2, 6-1 순서 3 |
| REQ-PRED-001 | AI 예측 결과 섹션에서 바로 확인 | 3.1-3 처리 순서 5, 6-1 순서 4 |
| REQ-PRED-001 | 결과 데이터: 폐렴 여부 · Confidence · 히트맵 URL(선택) | 0-2 응답 스키마 |
| REQ-PRED-002 | 해당 환자의 흉부 X-ray 사진 표시 | 3.2-4 화면 연동 |
| REQ-PRED-002 | 목록 필드 6개 | 0-2 응답 스키마, 3.2-4 화면 열 표 |
| NFR-PRED-001 | Recall ≥ 0.90 (최소), Accuracy ≥ 0.80 (보조) | 4절, 6-1 순서 10 |
| NFR-PRED-002 | 모든 API 3초 이내 | 5절, 6-1 순서 9 |

## 참고 자료

- [7일차 AI 폐렴 예측 사용자 요구사항 정의서](https://app.notion.com/p/7-AI-430caf5650aa80b3a492e85755aea477?pvs=21)
- [6일차 환자관리 API 설계 PR #35](https://github.com/cmj172033/Oz_codingSchool/pull/35) · [7일차 모델 반영 PR #36](https://github.com/cmj172033/Oz_codingSchool/pull/36) · [7일차 공통 코드 틀 PR #37](https://github.com/cmj172033/Oz_codingSchool/pull/37)
- [프론트엔드 API 경로](https://github.com/cmj172033/Oz_codingSchool/blob/dev/static/apis.js) · [진료기록 상세 화면](https://github.com/cmj172033/Oz_codingSchool/blob/dev/static/pages.js)
- [권한 의존성](https://github.com/cmj172033/Oz_codingSchool/blob/dev/app/core/dependencies.py) · [AI 예측 결과 DB 모델](https://github.com/cmj172033/Oz_codingSchool/blob/dev/app/models/ai_analysis_result.py) · [모델 로더와 예측 함수](https://github.com/cmj172033/Oz_codingSchool/blob/dev/worker/model.py)
- [예측 서비스 (오류 문구 상수)](https://github.com/cmj172033/Oz_codingSchool/blob/dev/app/services/ai_analysis_service.py)

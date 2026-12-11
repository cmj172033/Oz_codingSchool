# AI 흉부 X-ray 폐렴 예측 웹 서비스

> 오즈코딩스쿨 웹 프로젝트 · 2026.11.30 ~ 2026.12.14 · FastAPI + PyTorch

## 목차

1. [전체 흐름 (Pipeline)](#전체-흐름-pipeline)
2. [프로젝트 소개](#프로젝트-소개)
3. [빠른 시작: 내 컴퓨터에서 실행하기](#빠른-시작-내-컴퓨터에서-실행하기)
4. [폴더 구조와 아키텍처](#폴더-구조와-아키텍처)
5. [프로젝트 진행 단계 (1\~4): 기획과 협업 준비](#프로젝트-진행-단계-14-기획과-협업-준비)
   - 1단계 Team Rule 정의 · 2단계 사용자 요구사항 정의 · 3단계 API 명세서 작성 · 4단계 브랜치 전략 구성
6. [프로젝트 진행 단계 (5\~7): 개발](#프로젝트-진행-단계-57-개발)
   - 5단계 프로젝트 세팅 · 6단계 API·AI 워커 개발과 병합 · 7단계 아키텍처 설계와 적용
7. [프로젝트 진행 단계 (8\~10): 배포와 검증](#프로젝트-진행-단계-810-배포와-검증)
   - 8단계 도커 인프라 · 9단계 AWS 배포 · 10단계 QA
8. [Merge Conflict 해결 노하우](#merge-conflict-해결-노하우)
9. [문서 모음](#문서-모음)

## 전체 흐름 (Pipeline)

프로젝트는 기획·협업 준비(1\~4) → 개발(5\~7) → 배포·검증(8\~10)의 10단계로 진행했습니다. QA에서 버그가 나오면 6단계로 돌아가 `fix/` 브랜치로 고친 뒤 다시 검증합니다.

```mermaid
flowchart TB
    subgraph A["① 기획·협업 준비"]
        direction LR
        S1["1. Team Rule"] --> S2["2. 요구사항 정의"] --> S3["3. API 명세서"] --> S4["4. 브랜치 전략"]
    end
    subgraph B["② 개발"]
        direction LR
        S5["5. 프로젝트 세팅"] --> S6["6. API·AI 워커<br/>개발·병합"] --> S7["7. 아키텍처 적용"]
    end
    subgraph C["③ 배포·검증"]
        direction LR
        S8["8. Docker"] --> S9["9. AWS 배포"] --> S10["10. QA"]
    end
    A --> B --> C
    C -. 버그 발견 시 fix 브랜치로 수정 .-> B
```

| 구간 | 단계 | 핵심 산출물 |
| --- | --- | --- |
| ① 기획·협업 준비 | 1\~4 | 팀 규칙, 요구사항 번호, API 명세서, 브랜치 규칙 |
| ② 개발 | 5\~7 | 실행 환경, API·AI 워커 코드, 계층 구조 |
| ③ 배포·검증 | 8\~10 | Dockerfile·compose, 배포 서버, 테스트 결과서 |

## 프로젝트 소개

의사가 환자의 흉부 X-ray를 올리면 AI 모델이 폐렴 여부를 예측해 주는 웹 서비스입니다. 오즈코딩스쿨 웹 프로젝트(2026.11.30 \~ 12.14)로 4명이 함께 만들었습니다.

이 README는 결과물 설명서이면서, **우리 팀이 AI 웹 서비스를 만든 10단계 과정을 처음 보는 사람도 그대로 따라 할 수 있도록** 정리한 안내서입니다.

### 주요 기능

| 영역 | 기능 |
| --- | --- |
| 회원 | 회원가입, 로그인, 토큰 재발급, 로그아웃, 마이페이지, 비밀번호 변경, 탈퇴 |
| 관리자 | 회원 목록 조회, 회원 권한 변경 |
| 환자 관리 | 환자 등록, 목록, 상세, 정보 수정, 삭제 |
| 진료기록 | X-ray 이미지 업로드와 진료기록 등록, 목록, 상세 |
| AI 예측 | X-ray로 폐렴/정상 예측 실행, 예측 결과 목록 |

### 기술 스택

| 구분 | 사용 기술 |
| --- | --- |
| 백엔드 | Python, FastAPI, SQLAlchemy(비동기), Pydantic |
| DB | SQLite(개발), Alembic(마이그레이션), MySQL(도커 구성) |
| 인증 | JWT(PyJWT), Argon2 비밀번호 암호화(pwdlib) |
| AI | PyTorch, torchvision (폐렴 분류 모델) |
| 프론트엔드 | HTML, CSS, JavaScript (static/ 폴더) |
| 환경 | uv(패키지 관리), Docker, Docker Compose |
| 협업 | Git, GitHub (PR 기반 코드 리뷰) |

## 빠른 시작: 내 컴퓨터에서 실행하기

아래 순서대로 따라 하면 로컬에서 서버가 켜지고, 브라우저로 화면과 API 문서(Swagger)를 확인할 수 있습니다.

### 준비물

- Git
- [uv](https://docs.astral.sh/uv/) (Python 패키지·버전 관리 도구)
- Python 3.13 이상 (팀은 3.14로 통일. uv가 자동으로 맞춰 줍니다.)

### 1. 저장소 받기

```bash
git clone https://github.com/cmj172033/Oz_codingSchool.git
cd Oz_codingSchool
```

### 2. 패키지 설치

```bash
uv sync
```

`pyproject.toml`과 `uv.lock`에 적힌 버전 그대로 설치되므로, 팀원 모두 같은 환경이 됩니다. PyTorch가 포함되어 처음에는 시간이 조금 걸립니다.

### 3. 환경변수 파일 만들기

```bash
cp .env.example .env
```

`.env`의 `SECRET_KEY`에 `openssl rand -hex 32`로 만든 값을 넣습니다. 비워 두면 로컬 개발용 기본값이 쓰입니다. `.env`는 비밀값이 담기므로 Git에 올리지 않습니다.

### 4. 데이터베이스 만들기

```bash
uv run alembic upgrade head
```

프로젝트 루트에 SQLite 파일 `ai_health.db`가 생기고, 최신 테이블 구조가 적용됩니다.

### 5. 서버 실행

```bash
uv run fastapi dev app/main.py --port 8080
```

| 주소 | 내용 |
| --- | --- |
| http://127.0.0.1:8080 | 웹 화면 |
| http://127.0.0.1:8080/docs | API 문서(Swagger), API를 직접 실행해 볼 수 있음 |
| http://127.0.0.1:8080/healthcheck | 서버 상태 확인 |

포트 8080은 수업용 서버(8000)와 겹치지 않게 고른 값입니다. 다른 번호를 써도 됩니다.

### 6. 첫 관리자 계정 만들기

회원가입 직후 권한은 `pending`(승인 대기)입니다. 승인해 줄 관리자가 아직 없으므로, 첫 관리자는 DB에서 직접 바꿉니다.

```bash
sqlite3 ai_health.db "UPDATE users SET role='ADMIN' WHERE email='내이메일@example.com';"
```

그 뒤에는 관리자 화면에서 다른 회원의 권한을 `staff`나 `admin`으로 바꿀 수 있습니다.

### 테이블 구조를 바꿨을 때 (Alembic)

모델(`app/models/`)을 고치면 마이그레이션 파일을 만들고 DB에 반영합니다.

```bash
uv run alembic revision --autogenerate -m "변경 내용 설명"   # 1. 마이그레이션 파일 생성
uv run alembic upgrade head                               # 2. DB에 반영
uv run alembic downgrade -1                               # 되돌리기(한 단계)
```

마이그레이션은 데이터를 살린 채로 DB 구조를 새 버전으로 옮기는 작업입니다. 다른 팀원이 만든 마이그레이션을 pull 받은 뒤에도 `uv run alembic upgrade head`를 실행합니다.

## 폴더 구조와 아키텍처

코드는 역할별 층으로 나뉘어 있습니다. 요청은 `apis` → `services` → `repositories` → `models`(DB) 순서로 내려가고, 결과는 거꾸로 올라옵니다.

```
Oz_codingSchool/
├── app/
│   ├── main.py           # 서버 시작점: 라우터 등록, 성능 측정 미들웨어, 모델 로딩
│   ├── apis/             # 요청을 받는 입구 (라우터)
│   ├── services/         # 업무 로직 (X-ray 저장, AI 분석 등)
│   ├── repositories/     # DB 읽기·쓰기
│   ├── models/           # DB 테이블 정의 (users, patients, medical_records 등)
│   ├── schemas/          # 요청·응답 데이터 모양 (Pydantic)
│   └── core/             # 공통 기반: config(설정), security(JWT), db 연결, 권한 검사
├── worker/
│   ├── model.py          # 폐렴 예측 모델 불러오기·예측
│   ├── evaluate.py       # 모델 성능 평가 (Recall, Accuracy)
│   └── models/pneumonia_model.pth   # 학습된 모델 파일
├── static/               # 웹 화면 (HTML, CSS, JavaScript)
├── alembic/versions/     # DB 마이그레이션 파일 (구조 변경 이력)
├── docs/                 # 일차별 규칙·설계·테스트 문서
├── media/                # 업로드된 X-ray 이미지 (Git에 올리지 않음)
├── docker-compose.yml    # 컨테이너 실행 설정
├── pyproject.toml        # 패키지 목록
└── .env.example          # 환경변수 예시
```

### 요청이 처리되는 흐름 (폐렴 예측 예시)

1. 브라우저에서 의사가 X-ray를 업로드합니다.
2. `apis`가 요청을 받고 로그인과 권한을 확인합니다.
3. `services`가 이미지를 `media/xray/`에 저장하고, `worker`에 예측을 맡깁니다.
4. `worker`가 서버 시작 때 미리 올려둔 모델로 폐렴/정상을 예측합니다.
5. `repositories`가 예측 결과를 DB에 저장하고, 응답이 화면으로 돌아갑니다.

새 API를 추가할 때는 `models` → `schemas` → `repositories`/`services` → `apis` 순서로 만들고, `main.py`에 라우터를 등록합니다.

## 프로젝트 진행 단계 (1\~4): 기획과 협업 준비

우리 팀은 아래 10단계로 프로젝트를 진행했습니다. 단계마다 **무엇을 했는지**, **어떻게 따라 하는지**, **언제 끝난 것으로 보는지(완료 기준)**를 적었습니다. 1\~4단계는 코드를 쓰기 전에 함께 일하는 방법과 만들 것을 문서로 합의하는 단계입니다.

### 1단계. Team Rule 정의

**우리 팀은** 코어 타임(화·금 20\~22시, Zep), 1일 1커밋, 쿠션어 사용, 회의 중 마이크 켜기, 모르면 물어보기, 밤새지 않기를 규칙으로 정했습니다.

**따라 하는 법**

1. 모일 시간과 장소(온라인 도구)를 정합니다.
2. 대화 예절과 막혔을 때 물어보는 방법을 정합니다.
3. 커밋 메시지 형식(`feat:`, `fix:`, `docs:`)과 PR 템플릿을 정합니다.
4. `docs/`에 문서로 남기고 팀원 모두 확인합니다.

**완료 기준**: 팀원 누구나 "막히면 누구에게, 어디에 물어볼지" 답할 수 있다.

📄 `docs/1일차_team_rules.md`, `docs/2일차_team_rules.md`

### 2단계. 사용자 요구사항 정의

**우리 팀은** 과제로 주어진 요구사항 정의서를 읽고, 기능 요구사항(예: REQ-USER-001 회원가입)과 비기능 요구사항(예: NFR-USER-003 응답 시간) 번호를 코드와 문서에 그대로 사용했습니다. 다음 프로젝트에서는 직접 작성해야 하는 단계입니다.

**따라 하는 법**

1. 사용자를 구분합니다. (예: 의료진, 개발팀, 연구진, 관리자)
2. 기능 요구사항을 "누가 무엇을 할 수 있다" 문장으로 씁니다. (예: 의료진은 환자를 등록할 수 있다)
3. 비기능 요구사항(성능, 보안)은 숫자로 씁니다. (예: 응답 3초 이내, 액세스 토큰 30분)
4. 모든 요구사항에 번호를 붙입니다. API와 테스트가 이 번호를 따라갑니다.

**완료 기준**: 모든 요구사항을 "됐다/안 됐다"로 확인할 수 있다.

### 3단계. API 명세서 작성

**우리 팀은** 일차별로 만들 API를 설계 문서로 먼저 쓴 뒤, 그 문서를 기준으로 역할을 나눔었습니다. (회원 → 환자·진료기록 → AI 예측 순서)

**따라 하는 법**: API마다 아래 항목을 채웁니다.

| 항목 | 예시 |
| --- | --- |
| 메서드와 주소 | `POST /api/v1/patients` |
| 권한 | 로그인 필요, staff 이상 |
| 요청 | 헤더(토큰), Body 필드와 타입, 필수 여부 |
| 성공 응답 | `201`과 응답 Body |
| 실패 응답 | `400`, `401`, `403`, `404`와 에러 메시지 |
| 관련 요구사항 | REQ-PTNT-001 |

**완료 기준**: 프론트 담당이 백엔드 코드를 보지 않고도 화면을 연결할 수 있다. 구현 후에는 Swagger(`/docs`)와 명세서가 같아야 한다.

📄 `docs/5일차_USER_API_설계.md`, `docs/6일차_환자관리_API_설계.md`, `docs/7일차_폐렴예측_API_설계.md`

### 4단계. Git·GitHub 브랜치 전략 구성

**우리 팀은** Git Flow를 간소화해서 썼습니다. 항상 유지하는 브랜치는 `main`과 `dev` 두 개이고, release와 hotfix는 쓰지 않았습니다. 4일차까지는 작업 브랜치를 main에 바로 합쳤고, 5일차부터 dev를 두었습니다.

```
main  ──●──────────────●──   ← 검증된 코드만 (하루 단위로 dev를 병합)
         ↑              ↑
dev   ──●──●──●──●──●──●──   ← 개발 통합 브랜치
         ↑  ↑  ↑  ↑
feat/…, fix/…, docs/…      ← 작업마다 만들고 dev로 PR, 병합 후 삭제
```

| 브랜치 | 역할 | 이름 예시 |
| --- | --- | --- |
| `main` | 검증이 끝난 코드. 직접 push 금지 |  |
| `dev` | 기능을 모으는 개발 기준 브랜치 |  |
| `feat/*` | 새 기능 | `feat/day7-pred-run` |
| `fix/*` | 버그 수정 | `fix/day8-dev` |
| `docs/*` | 문서 | `docs/day8-app-screens` |

**따라 하는 법**

```bash
git checkout dev
git pull origin dev                       # 1. dev 최신화
git checkout -b feat/기능이름           # 2. 작업 브랜치 만들기
git add 파일명
git commit -m "feat: 환자 등록 API 추가"  # 3. 커밋
git pull --rebase origin dev              # 4. push 전에 dev 변경 반영
git push origin feat/기능이름            # 5. 원격에 올리기
```

6. GitHub에서 Pull Request를 엽니다. **base는 `dev`**, compare는 내 작업 브랜치입니다.
7. PR 템플릿(요약, 상세 내용, 스크린샷, 체크리스트)을 채우고 리뷰를 받습니다.
8. 승인 후 병합하고 작업 브랜치는 삭제합니다.
9. 하루 작업이 끝나면 `dev` → `main` PR을 열어 한 번에 병합합니다.

**완료 기준**: 팀원 모두 새 작업을 시작할 때 위 명령어 순서를 똑같이 말할 수 있다.

📄 `docs/2일차_git_branch_전략.md`

## 프로젝트 진행 단계 (5\~7): 개발

1\~4단계에서 정한 약속대로 실제 코드를 만들고 합치는 단계입니다.

### 5단계. 프로젝트 세팅

**우리 팀은** uv로 Python 버전과 패키지를 통일하고, 개발 DB는 설치가 필요 없는 SQLite로 정했습니다. DB 연결, 설정, 공통 Enum, 인증 같은 공통 코드는 한 사람이 먼저 만들어 병합한 뒤 기능 작업을 나눴습니다.

**따라 하는 법**

1. 폴더 구조를 정합니다. (위 \[폴더 구조와 아키텍처\] 참고)
2. `uv init` 후 `uv add 패키지`로 의존성을 추가하고 `pyproject.toml`과 `uv.lock`을 커밋합니다.
3. 설정값은 `app/core/config.py`에 모으고, 실제 값은 `.env`에 둡니다. `.env.example`만 커밋합니다.
4. 모델(테이블)을 정의하고 Alembic 마이그레이션으로 테이블을 만듭니다.
5. 공통 코드를 먼저 `dev`에 병합한 뒤 기능 담당을 나눕니다. 그래야 같은 파일을 동시에 고치는 충돌이 줄어듭니다.

핵심 개념 세 가지는 아래와 같습니다.

| 개념 | 한 줄 설명 | 우리 프로젝트 예시 |
| --- | --- | --- |
| config | 환경마다 달라지는 설정값을 한곳에 모은 파일 | 토큰 유효시간(30분·7일), SECRET\_KEY, X-ray 최대 크기(10MB) |
| Alembic 마이그레이션 | 데이터를 살린 채 DB 구조를 새 버전으로 옮기는 "이사". 변경마다 파일 하나씩 이력이 남는다 | `c8d9e0f1a2b3_add_users_token_version.py`: users 테이블에 token\_version 열 추가 |
| token\_version | 토큰에 발급 회차를 적고, 로그아웃·비밀번호 변경 때 DB 값을 +1 해 예전 토큰을 모두 무효로 만드는 방식 | `user.token_version += 1` |

**완료 기준**: 새로 clone 한 사람이 \[빠른 시작\]만 보고 서버를 띄울 수 있다.

📄 `docs/4일차_db_migration.md`

### 6단계. API·AI 워커 코드 작성과 브랜치 병합

**우리 팀은** 일차마다 API 명세서를 번호별로 나눠 맡고, 각자 `feat/` 브랜치에서 작업해 `dev`로 PR했습니다. 회원(5일차) → 환자·진료기록(6일차) → AI 폐렴 예측(7일차) → 화면 연결과 수정(8일차) 순서로 PR #22\~#48을 병합했습니다. AI 모델은 과제에서 제공한 샘플 폐렴 분류 모델을 사용했습니다.

**따라 하는 법**

1. 담당 나누기: API 번호별로 나누고, 같은 파일을 고치는 작업은 한 사람에게 몰아 줍니다.
2. 4단계 명령어대로 `dev`에서 작업 브랜치를 만듭니다.
3. 구현 후 Swagger에서 성공·실패 응답이 명세서와 같은지 확인합니다.
4. PR 본문에 구현한 API 번호와 테스트 결과(캡처)를 적고 리뷰를 받습니다.
5. AI 워커는 학습된 모델 파일(`.pth`)을 서버가 켜질 때 한 번만 불러와 두고, 요청마다 예측만 실행합니다. 요청마다 불러오면 느려집니다.
6. 성능 요구사항(응답 시간)은 미들웨어로 모든 API 응답 시간을 `X-Process-Time` 헤더에 기록해 확인합니다.

**완료 기준**: 모든 API가 `dev`에서 함께 동작하고, 충돌 없이 `main`에 병합되어 있다.

📄 `docs/5일차_USER_API_테스트결과.md`, `docs/7일차_1단계_폐렴예측모델_정리.md`, `docs/7일차_폐렴예측_API_테스트결과.md`

### 7단계. 아키텍처 설계와 적용

**우리 팀은** 라우터(`apis`)에 모든 코드를 넣지 않고 `services`, `repositories`, `schemas`, `models`로 역할을 나눴습니다. AI 예측은 `worker` 폴더로 분리했습니다. 7일차에는 예측 흐름을 시퀀스 다이어그램(mermaid)으로 그렸습니다.

**따라 하는 법**

1. 시스템 구성도를 그립니다: 브라우저 → FastAPI 서버 → DB, 그리고 AI 워커.
2. 코드 계층을 정합니다: 입구(apis) / 업무 로직(services) / DB 접근(repositories) / 테이블(models) / 데이터 모양(schemas).
3. 주요 기능 하나(예: 폐렴 예측)의 요청 흐름을 시퀀스 다이어그램으로 그립니다.
4. 폴더 구조를 이 계층에 맞춥니다.

실무에서는 이 단계를 5단계 세팅 전에 먼저 하고, 개발하면서 다듬는 경우가 많습니다. 폴더 구조가 아키텍처를 그대로 따르기 때문입니다.

**완료 기준**: 새 API를 추가할 때 어느 폴더에 어떤 파일을 만들지 팀원 모두 같은 답을 한다.

## 프로젝트 진행 단계 (8\~10): 배포와 검증

내 컴퓨터에서만 돌던 서비스를 어디서든 똑같이 돌아가게 포장하고, 인터넷에 올리고, 요구사항대로 동작하는지 확인하는 단계입니다.

### 8단계. 도커 인프라 파일 작성

**우리 팀은** `docker-compose.yml`에 FastAPI 서버와 MySQL을 구성했습니다. 도커 수업(12/9\~)에 맞춰 진행 중입니다.

**따라 하는 법**

1. `Dockerfile`에 앱 이미지 만드는 방법을 씁니다: 베이스 이미지 → 패키지 설치 → 코드 복사 → 실행 명령.
2. `docker-compose.yml`에 함께 띄울 컨테이너(서버, DB)를 씁니다.
3. 비밀번호는 `${DB_PASSWORD}`처럼 `.env`에서 읽어오고 파일에 직접 쓰지 않습니다.
4. DB 데이터와 업로드한 X-ray는 volume에 저장해 컨테이너를 지워도 남게 합니다.
5. healthcheck로 서버(`/healthcheck`)와 DB가 살아 있는지 확인합니다.

```bash
docker compose up -d --build   # 이미지 빌드 후 백그라운드 실행
docker compose ps              # 컨테이너 상태 확인
docker compose logs -f fastapi # 서버 로그 보기
docker compose down            # 종료
```

**남은 작업 (dev 기준)**

- [ ] `app/Dockerfile` 내용 작성 (현재 비어 있음)
- [ ] DB 맞추기: 코드는 SQLite(`app/core/db/databases.py`), compose는 MySQL. 하나로 정하고 연결 설정을 바꿉니다.
- [ ] AI 워커를 별도 컨테이너로 돌릴지 결정

**완료 기준**: 새 컴퓨터에서 `docker compose up` 한 줄로 서버와 DB가 뜨고, Swagger에서 API가 동작한다.

### 9단계. AWS 배포

**우리 팀은** 아직 진행하지 않았습니다. 아래는 일반적인 흐름이며, 배포 후 실제 절차와 서비스 주소로 바꿉니다.

**따라 하는 법 (일반 흐름)**

1. AWS EC2로 리눅스 서버를 만듭니다.
2. 보안 그룹에서 필요한 포트(SSH 22, 웹 80·443)를 엽니다.
3. 서버에 Docker와 Docker Compose를 설치합니다.
4. GitHub에서 `main` 브랜치를 받습니다. 배포는 항상 검증된 `main` 기준입니다.
5. 서버에서 `.env`를 직접 만듭니다. GitHub에는 올리지 않습니다.
6. `docker compose up -d`로 실행하고, 서버 주소로 화면과 Swagger를 확인합니다.

**완료 기준**: 팀원이 아닌 사람도 주소 하나로 접속해 로그인부터 폐렴 예측까지 할 수 있다.

- 배포 주소: (배포 후 작성)

### 10단계. QA 진행

**우리 팀은** 일차마다 개발이 끝나면 테스트 결과 문서를 남겼습니다. 5일차 User API는 Swagger와 화면으로 검증했고, 7일차 폐렴 예측은 모델 성능(Recall·Accuracy), 응답 시간, 통합 테스트 10건(10/10 통과)을 확인했습니다. 8일차에는 앱 실행화면 01\~20을 점검하고, 발견한 문제를 수정 대비표로 정리해 고쳤습니다.

**따라 하는 법**

1. 요구사항 번호마다 테스트 케이스를 씁니다: 입력 → 기대 결과. 실패 경우(틀린 비밀번호, 권한 없음, 없는 환자)도 넣습니다.
2. 화면과 Swagger로 실행하고 통과·실패를 캡처와 함께 기록합니다.
3. 실패한 항목은 GitHub Issue로 등록하고, `fix/` 브랜치 → PR → 재테스트합니다.
4. 고친 뒤에는 예전에 통과한 테스트도 다시 돌려 다른 곳이 깨지지 않았는지 확인합니다.
5. 비기능 요구사항(응답 시간, 모델 성능, 로그아웃 후 토큰 무효화)도 확인합니다.
6. QA는 로컬, 도커, 배포 서버에서 각각 한 번씩 합니다. 환경마다 다른 문제가 나오기 때문입니다.

**완료 기준**: 모든 요구사항에 테스트 결과가 있고, 남은 버그는 Issue로 정리되어 있다.

📄 `docs/5일차_USER_API_테스트결과.md`, `docs/7일차_폐렴예측_API_테스트결과.md`, `docs/8일차_앱_실행화면.md`

## Merge Conflict 해결 노하우

프로젝트 동안 병합은 모두 61번(PR 50건) 있었고, 그중 충돌은 6번이었습니다. 충돌은 1일차와 6일차에 3번씩 났고, 5·7·8일차에는 한 번도 나지 않았습니다. 아래는 실제 Git 기록에서 찾은 충돌과, 충돌을 줄인 우리 조의 방법입니다.

### 실제 충돌 기록

| 날짜 | 병합 방향 | 해결한 사람 | 충돌 파일 | 원인 | 해결 방법 |
| --- | --- | --- | --- | --- | --- |
| 12-07 | dev → feat/day6-patient-detail-update | cmj172033 | `app/apis/patients.py`, `app/schemas/patient.py` | 두 사람이 같은 파일 끝에 각자 스키마 클래스를 추가하고, 같은 import 줄을 고침 | 두 클래스와 두 import 모두 유지 |
| 12-07 | dev → feat/day6-patient-list-record-detail | cmj172033 | `app/apis/patients.py` | 먼저 병합된 PR #34가 같은 함수의 TODO 뼈대를 실제 구현으로 바꿈 | 구현 코드를 채택하고 TODO 삭제 |
| 12-07 | dev → feat/day6-patient-list-record-detail | sce4487 | `app/apis/medical_records.py` | 먼저 병합된 진료기록 등록 코드가 같은 import 줄에 함수를 추가함 | 양쪽 import를 한 줄로 합침 |
| 12-01 | main → feat/remove | cmj172033 | `app/main.py` | 여러 명이 main.py의 같은 위치에 라우터 import를 추가함 | 양쪽 import 모두 유지 |
| 12-01 | main → feat/update | roberthoh-hub | `app/main.py` | 위와 같음 | 양쪽 import 모두 유지 |
| 11-30 | 원격 main → 로컬 main (`git pull`) | vancouver1126 | 저장소 전체 | 로컬에서 `git init`으로 따로 만든 저장소에 원격을 pull해서 "unrelated histories" 발생 | 두 기록을 합쳐 병합. 이후에는 `git clone`으로 시작 |

### 충돌이 난 곳의 공통점

6번 모두 **여러 사람이 같이 쓰는 파일의 같은 줄**에서 났습니다. 대부분 import 줄이나 파일 끝에 새 코드를 추가한 자리였고, 로직이 서로 부딪힌 충돌은 없었습니다. 그래서 "같은 줄을 동시에 고치지 않게 하는 것"이 핵심이었습니다.

### 우리 조의 노하우

1. **파일을 사람별로 나눈다 (5일차, 충돌 0번).** User API를 `token.py`(A), `auth.py`(B), `me.py`(C), `admin.py`(D)로 나눠서 각자 자기 파일만 고쳤습니다.
2. **공통 뼈대를 먼저 병합한다 (6일차 PR #30).** 라우터 등록, 함수 이름, `TODO(담당자)` 표시를 한 사람이 먼저 만들어 dev에 올렸습니다. 나머지는 자기 함수 본문만 채웠습니다. 라우터를 미리 `main.py`에 등록해 두어서, 1일차에 났던 `main.py` 충돌은 다시 나지 않았습니다.
3. **PR 병합 순서를 정하고, 뒷순서는 dev를 먼저 받아 내 브랜치에서 푼다.** 6일차에는 #30 → #31 → #35 → #34 → #33 → #32 순서로 병합했습니다. 뒷순서 사람은 dev를 자기 브랜치에 merge해서 충돌을 해결한 뒤 PR을 병합했습니다. 충돌을 dev가 아닌 작업 브랜치에서 풀기 때문에 dev는 항상 실행되는 상태로 남습니다.
4. **해결 기준을 정해 둔다.** import 줄이나 새 클래스처럼 양쪽이 다 필요한 것은 "둘 다 유지", TODO 뼈대와 실제 구현이 부딪히면 "구현 채택"으로 정했습니다. 해결한 뒤에는 서버를 실행하고 Swagger에서 해당 API를 다시 확인했습니다.
5. **여러 사람의 수정은 한 PR로 모은다 (8일차, 충돌 0번).** 수정 대비표 1\~5절을 `fix/day8-dev` 브랜치 하나에 모아 PR #47 한 번으로 병합했습니다.
6. **저장소는 `git clone`으로 시작한다.** 1일차 "unrelated histories"는 로컬에서 `git init`으로 따로 시작해서 생긴 문제입니다.
7. **dev → main 뒤에 main → dev PR을 만들지 않는다.** PR 병합 커밋 때문에 "1 commit behind"가 반복됩니다(#49 → #50 → #51). dev를 맞출 때는 `git merge --ff-only origin/main`을 씁니다.

### 충돌이 났을 때 따라 하는 법

```bash
git checkout feat/내브랜치
git fetch origin
git merge origin/dev           # 충돌이 나면 파일 목록이 출력됨
git status                     # both modified 로 표시된 파일 확인
# 파일을 열어 <<<<<<< ======= >>>>>>> 구간을 정리하고 표시 줄은 모두 삭제
uv run fastapi dev app/main.py --port 8080   # 서버 실행, Swagger로 확인
git add 해결한_파일
git commit                     # 병합 커밋 완료
git push origin feat/내브랜치    # PR에 반영됨
```

GitHub PR 화면의 **Resolve conflicts** 버튼으로 웹에서 해결할 수도 있습니다. 간단한 import 충돌은 웹에서 풀어도 되지만, 코드가 실행되는지는 로컬에서 꼭 확인합니다.

### 남은 정리

- [ ] `app/apis/patients.py` 31\~32번째 줄: 충돌 때 양쪽을 다 유지하면서 `from app.schemas.patient import ...`가 두 줄로 남았습니다. `from app.schemas.patient import PatientCreateRequest, PatientResponse, PatientUpdateRequest` 한 줄로 합칩니다.

## 문서 모음

`docs/` 폴더에 일차별 산출물이 있습니다. 단계별로 더 자세한 내용은 아래 문서를 참고하세요.

| 일차 | 문서 | 내용 | 관련 단계 |
| --- | --- | --- | --- |
| 1일차 | [`docs/1일차_team_rules.md`](<docs/1일차_team_rules.md>) | 팀 규칙 | 1 |
| 2일차 | [`docs/2일차_team_rules.md`](<docs/2일차_team_rules.md>) | 팀 규칙, PR 절차와 템플릿 | 1, 4 |
| 2일차 | [`docs/2일차_git_branch_전략.md`](<docs/2일차_git_branch_전략.md>) | Git Flow와 GitHub Flow 비교, 브랜치 전략 | 4 |
| 3일차 | [`docs/3일차 프로젝트 뜯어보기.md`](<docs/3일차 프로젝트 뜯어보기.md>) | 프로젝트 구조 분석 | 5, 7 |
| 4일차 | [`docs/4일차_db_migration.md`](<docs/4일차_db_migration.md>) | DB 모델과 Alembic 마이그레이션 | 5 |
| 5일차 | [`docs/5일차_USER_API_설계.md`](<docs/5일차_USER_API_설계.md>) | 회원 API 명세 | 3 |
| 5일차 | [`docs/5일차_USER_API_테스트결과.md`](<docs/5일차_USER_API_테스트결과.md>) | 회원 API 테스트 결과 | 10 |
| 6일차 | [`docs/6일차_환자관리_API_설계.md`](<docs/6일차_환자관리_API_설계.md>) | 환자·진료기록 API 명세 | 3 |
| 7일차 | [`docs/7일차_1단계_폐렴예측모델_정리.md`](<docs/7일차_1단계_폐렴예측모델_정리.md>) | 폐렴 예측 모델 정리와 평가 | 6 |
| 7일차 | [`docs/7일차_폐렴예측_API_설계.md`](<docs/7일차_폐렴예측_API_설계.md>) | AI 예측 API 명세 | 3 |
| 7일차 | [`docs/7일차_폐렴예측_API_테스트결과.md`](<docs/7일차_폐렴예측_API_테스트결과.md>) | 성능·통합 테스트 결과 | 10 |
| 8일차 | [`docs/8일차_앱_실행화면.md`](<docs/8일차_앱_실행화면.md>) | 화면별 동작 점검 01\~20 | 10 |

---

이 README는 오즈코딩스쿨 웹 프로젝트 Final Step 과제로, 팀원들이 함께 되돌아보며 작성했습니다.

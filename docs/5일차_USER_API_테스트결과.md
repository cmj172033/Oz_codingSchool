# 5일차 USER API 테스트 결과

- 테스트 일시: 2026-12-05 00:40 전후
- 환경: `dev` 브랜치 (PR #22~#28 merge 완료), `uv run fastapi dev --port 8080`, 웹 화면 `http://127.0.0.1:8080` + Swagger `/docs`
- 테스트 계정: `admin@test.com`(admin), `staff@test.com`(staff), `pending@test.com`(pending)
- 결론: User API(회원가입·로그인·재발급·로그아웃·마이페이지·회원 관리)가 프론트엔드와 연결되어 정상 동작함을 확인했다.

## 1. 회원가입 — 비밀번호 규칙 위반 (B · REQ-USER-001)

규칙에 맞지 않는 비밀번호로 가입하면 400 응답과 함께 비밀번호 규칙 안내가 뜬다.

![회원가입 비밀번호 규칙 안내](image/day5_test/01_signup_password_rule.png)

## 2. 회원가입 중복 409 · 토큰 조작 (B · A)

이미 가입된 이메일은 409 Conflict로 거부되고, Console에서 토큰을 `broken`으로 바꿔 재발급(refresh) 흐름을 시험했다.

![Console 409 및 localStorage 토큰 변경](image/day5_test/02_console_409_localstorage.webp)

## 3. Swagger 로그인 실패 (B · REQ-USER-002)

Swagger Authorize에서 비밀번호가 틀리면 로그인이 401 Unauthorized로 거부된다.

![Swagger Authorize 401](image/day5_test/03_swagger_login_401.webp)

## 4. 승인 대기 회원 접근 제한 (pending)

`pending` 회원은 로그인해도 "관리자의 승인을 기다리는 중입니다."만 보이고 회원 관리 메뉴가 없다.

![pending 회원 홈 화면](image/day5_test/04_pending_home.webp)

## 5. 회원 목록 조회 (D · REQ-USER-004)

관리자로 로그인하면 회원 관리 화면에 가입한 회원 3명이 표시되고, 권한 드롭다운으로 변경할 수 있다.

![회원 목록 조회](image/day5_test/05_admin_users_list.webp)

## 6. 회원 권한 변경 (D · REQ-USER-005)

staff 회원의 권한이 "일반회원"으로 바뀌었고, 관리자 자신의 권한 칸은 비활성화되어 자기 권한을 바꿀 수 없다.

![회원 권한 변경 결과](image/day5_test/06_admin_role_changed.webp)

## 7. 참고 — 환자 관리 404 (5일차 범위 밖)

환자 관리(`/api/v1/patients`)는 아직 구현 전이라 Not Found가 뜨며, 5일차 User API와는 관계없다.

![환자 관리 Not Found](image/day5_test/07_patients_not_found.png)

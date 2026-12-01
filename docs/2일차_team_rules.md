


### 1. Intro :  --- 채은님

- Github Flow 와 Git Flow의 장단점

### 2. Github Flow : 소규모 -- 민주



### 3. Git Flow : 대규모 프로젝트 --- 륭

![](https://velog.velcdn.com/images/myoungji-kim/post/0f857cab-2474-4b33-872f-573742c0e9b1/image.png)

```HTML
<img src="https://blog.jetbrains.com/wp-content/uploads/2023/05/git-flow.png" alt="github">
```

* Git Flow 용도: 제품 출시 버전, 개발 버전, 기능, 출시 준비, 버그 수정 등 다양한 branch 관리
* 브랜치 컨벤션

| 이름         | 역할                                                |
| ------------ | --------------------------------------------------- |
| main(master) | 실제 운영에 반영되어 있는 소스 코드들이 있는 브랜치 |
| release      | beta버전 배포 및 품질관리(QA)를 위한 브랜치        |
| develop      | alpha배포 및 알파 품질관리를 위한 브랜치            |
| feature      | 기능 개발을 진행하는 브랜치                         |
| hotfix       | main 배포 후 급하게 수정해야 할 경우 생성           |

1) 작업 브랜치 생성

```Shell
git checkout develop
git pull origin develop
git checkout -b feature/login develop
```

2. 기능 개발

```Shell
# 작성한 코드 파일을 스테이징 상태로 추가
git add 커밋할_파일

# 커밋 진행
git commit -m "커밋 메시지"
# 또는
git commit
```

3. 브랜치 최신화

```Shell
# 원격 develop 브랜치를 기준으로 현재 작업 브랜치를 리베이스합니다.
git pull --rebase origin develop
# 최신화가 된 상태를 확인합니다.
git log --oneline --graph
```

4. 원격 저장소에 push

```Shell
# 원격 저장소에 현재 브랜치의 작업 내용을 푸시
git push origin feature/login
```

5. PR(Pull Request) 생성
   1. Github Repository > Pull Request > New pull request
   2. base 브랜치를 develop, compare 브랜치를 작업 브랜치로 설정 => Create pull request 버튼 누르기
   3. Pull Request 양식 작성 후 Create pull request 버튼 클릭 (하단 양식 참조)

```
## ✅ PR 요약
- 작업 요약: 어떤 작업을 했는지 간단하게 적어주세요.

## 📄 상세 내용
- [ ] 주요 변경 사항 1
- [ ] 주요 변경 사항 2
- [ ] 주요 변경 사항 3

## 📸 스크린샷 (선택)

## 📝 기타 참고 사항

## 🧪 PR Checklist
- [ ] 커밋 메시지 컨벤션에 맞게 작성했습니다.
- [ ] 변경 사항에 대한 테스트를 했습니다.(버그 수정/기능에 대한 테스트).
```

6. PR Review: 조원들과 코드 리뷰
7. PR Merge: 완료 후 Merge pull request 누르기.

### 4. Outro : 팀 적용 방향 (사례) -- 고은

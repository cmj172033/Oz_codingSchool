


### 1. Intro :  --- 채은님

- Github Flow 와 Git Flow의 장단점

### 2. Github Flow : 소규모 -- 민주


Github Flow이란?
: 간단하고 빠른 개발을 위한 방법으로, 주요 목표는 신속한 배포와 효율적인 협업을 지원하는 것이다.

1) Github Flow
① Branch 생성

새로운 기능이나 버그 수정 작업을 수행하기 위해 브랜치를 생성한다.
이 브랜치는 작업의 컨텍스트를 제공하고, 기능의 독립성을 보장한다.

② Commit 작성

브랜치에서 변경 사항을 커밋으로 저장한다.
커밋은 작업의 단위이며, 코드 변경 내용을 기록한다.

③ Pull Request

변경 사항을 본래 브랜치로 병합하기 위해 풀 리퀘스트를 생성한다.
이를 통해 코드 검토, 토론, 테스트 등을 수행할 수 있다.
---> 푸시가 완료되면,  GitHub 저장소의 [Pull Requests] 페이지로 이동하여,
     [New pull request]를 선택해, 새로운 Pull Request(PR) 생성을 진행.

④ 리뷰 및 피드백

풀 리퀘스트를 생성한 후 다른 개발자들이 코드를 검토하고 피드백을 제공한다.
이를 통해 코드 품질을 높이고 버그를 발견하고 수정할 수 있다.

⑤ 병합

풀 리퀘스트가 승인되면 변경 사항을 본래 브랜치로 병합한다.
이를 통해 작업한 내용이 제품의 다른 부분과 통합된다.

    - [Create a merge commit] : 출처 브랜치의 모든 커밋이 대상(Target) 브랜치에 병합되는 기본 옵션이다. 
    / 병합 이력이 명확하게 남아, 추후 확인할 때 유용하다.

![alt text](<Create a merge commit.jpg>)

    - [Squash and merge] : 출처 브랜치의 모든 커밋을 하나로 압축 (Squash)해서 한 번에 추가하는 옵션이다. 3개의 커밋이 있어도, 대상 브랜치 (main)에는 하나의 병합 커밋(M)만 추가된다. 
    / 중요하지 않은 작은 커밋을 깔끔하게 정리할 수 있지만, 추후 이력을 정확히 확인하기 어려워 주의해서 사용해야 한다.

![alt text](<Squash and merge.jpg>)

    - [Rebase and merge] :[Rebase and merge] : 출처 브랜치의 모든 커밋을 그대로 대상 브랜치에 추가하는 옵션이다. 출처에 3개의 커밋이 있으면 대상 브랜치에 직렬로 3개의 커밋 (a, b, c)이 추가된다.
    / 병합 커밋을 생성하지 않아 커밋을 쌓아갈 수 있지만, 여러 브랜치를 병합할 때 복잡한 충돌이 발생할 수 있어 주의해서 사용해야 한다.

![alt text](<Rebase and merge.jpg>)

⑥ 배포

병합된 변경 사항은 배포를 위한 브랜치로 이동하고, 자동 또는 수동으로 배포 프로세스를 시작한다.
배포 단계에서 테스트, 빌드, 배포 작업 등이 수행된다.

![alt text](https://velog.velcdn.com/images/gmlstjq123/post/04588f97-e776-4829-a519-58f7c93b6c4a/image.png)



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

4. Outroduction

앞에서 살펴본 두 전략은 완성한 기능을 언제, 어떤 단위로 합치는지에서 차이가 난다. Git Flow는 여러 기능을 'develop'에 모으고 'release'에서 출시할 버전을 검증한다. GitHub Flow는 작업 브랜치에서 변경을 준비하고, 검토를 마치면 PR을 통해 'main'에 합친다.

|전략          | 장점                       | 단점                                |
| Git Flow    | 출시할 버전을 따로 시험하면서    | 출시 준비 중에 고친 내용을 'develop'에도  |
|             | 다음 버전 개발을 이어갈 수 있다. | 반영해야 하기 때문에 브랜치 관리가 늘어난다. |
| GitHub Flow | 병합 경로가 단순해 작은 변경을   | 여러 기능을 묶어 검증할 출시 기간이 필요하면 |
|             | 자주 반영하기 쉽다.           | 별도의 절차를 정해야 한다.               |

## 실제 현업 적용 사례
실제 회사에서는 어떻게 썼을까?

우아한형제들 배달의민족 안드로이드팀 · Git Flow
배달의 민족 안드로이드팀은 2017년 6월에 GitHub Flow에서 Git Flow로 전환했다. 당시 앱은 3주마다 출시했지만, 3주 안에 끝나지 않는 작업도 늘고 있었다. 팀에서는 이번 버전에 들어갈 기능을 'develop'에 모은 뒤 'release'를 만들어 품질을 점검했다. 그동안 이후에 출시할 기능의 개발도 이어갔다. 출시 준비 중에 고친 내용은 출시 브랜치와 'develop'에 함께 반영했다.

GitHub.com 개발팀 · GitHub Flow 변형
GitHub 엔지니어링 팀이 공개한 방식에서는 PR의 작업 브랜치를 운영 환경에 먼저 배포했다. 문제가 없는지 확인한 뒤 기본 브랜치에 병합했고, 이상이 생기면 기본 브랜치의 안정 버전을 다시 배포했다. 이 방식으로 기능이나 수정 사항을 변경 건별로 배포했다.

두 사례를 비교해 보면 출시 전에 무엇을 검증해야 하는지가 전략 선택에 영향을 준다. 여러 기능이 함께 들어갈 버전을 따로 시험하는 동안 다음 개발도 진행해야 한다면 Git Flow가 유용하다. 변경 한 건을 독립적으로 검증하고 배포할 수 있으며 문제가 생겼을 때 되돌릴 수 있다면 GitHub Flow로 짧은 배포 주기를 운영하기 좋다.


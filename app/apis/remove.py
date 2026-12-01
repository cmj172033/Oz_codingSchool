
from fastapi import APIRouter, HTTPException
# fastapi 라이브러리에서 도구 두 개를 가져오기
# APIRouter : API들을 묶음(라우터) 단위로 따로 만들 수 있게 해주는 도구
# HTTPException: 에러 응답(404 등)을 만들 때 쓰는 예외 객체 (raise와 함께 씀)

from app.apis.practice_apis import user_list
# app/apis/practice_apis.py 파일에 있는 user_list(회원 데이터 리스트)를 가져오기. (삭제할 데이터가 있어야 하니까)

router = APIRouter()
# 이 파일 전용 라우터 만들어 아래 API 함수들이 이 router에 등록되고, 나중에 practice_apis.py에서 이걸 불러와 합친다.


# @ (데코레이터) : 아래 함수를 이 조건으로 API에 등록해라 라는 뜻.
# router.delete: HTTP 메서드가 DELETE인 요청을 받음.
# "/users/{user_id}": 주소 형태입니다. 
# {user_id} 자리에는 실제 번호가 들어옴 
# /users/2로 요청하면 user_id가 2가 됩니다. 이게 path parameter.

# 함수 정의 : user_id 와 이름이 똑같아야 연결됨


@router.delete("/users/{user_id}")
def delete_user(user_id: int):      # { : int }: 정수여야 한다.
    for user in user_list:          # user_list에서 회원을 한 명씩 꺼내 user에 담으며 반복
        if user["id"] == user_id:   # 지금 꺼낸 회원의 id가, 요청으로 받은 user_id와 같은지 확인
            user_list.remove(user)  # 같다면 그 회원을 리스트에서 삭제
            return {"message": "삭제되었습니다."}   # 찾았으면 여기서 끝 / 삭제 성공 응답을 돌려주고 함수를 끝냄.
    raise HTTPException(status_code=404, detail="User not found")   # 반복문이 끝까지 돌았는데도 못 찾았을 때만 실행. 그때 404 에러를 발생


    # raise 는 에러(예외)를 일부러 발생시키는 파이썬 키워드
    # 에러나면 그 함수는 거기서 멈추고 아래 코드는 미실행
    # 반복문이 끝까지 갔다 = 못 찾음 → 에러

    # HTTPException : FastAPI가 제공하는 HTTP 에러 응답용 예외 객체
    # raise : 그 예외를 실제로 발생시킵니다.


# ------------
# 전체 흐름 요약

# DELETE /practice_api/users/2 요청이 오면 user_id=2로 함수가 실행 됨. 
# 리스트를 돌다가 id가 2인 회원을 찾아 삭제하고 성공 메시지를 반환하고, 
# 없는 번호(예: 99)였다면 반복문이 끝난 뒤 404 에러 발생.

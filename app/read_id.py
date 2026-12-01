from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from .apis.practice_apis import user_list

router = APIRouter(prefix="/practice_api", tags=["users"])


class UserResponse(BaseModel):
    id: int
    name: str
    age: int
    email: str


@router.get("/users/{user_id}", response_model=UserResponse)
def read_user_by_id(user_id: int):
    for user in user_list:
        if user["id"] == user_id:
            return user
    raise HTTPException(status_code=404, detail="User not found")
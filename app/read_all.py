from fastapi import APIRouter
from pydantic import BaseModel
from .apis.practice_apis import user_list

router = APIRouter(prefix="/practice_api", tags=["users"])


class UserResponse(BaseModel):
    id: int
    name: str
    age: int
    email: str


@router.get("/users", response_model=list[UserResponse])
def read_all_users():
    return user_list
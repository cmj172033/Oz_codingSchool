from app.models.enums import Department, Gender
from pydantic import BaseModel

class SignupRequest(BaseModel):
    email: str
    password: str
    name: str
    phone_number: str
    department: Department
    gender: Gender


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
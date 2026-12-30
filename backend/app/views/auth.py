from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=10, max_length=128)   # max length stops hash-DoS with giant passwords


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    name: str
    role: str
    is_active: bool
    monthly_quota: int
    created_at: datetime


class AuthOut(BaseModel):
    access_token: str
    expires_in: int
    user: UserOut
    refresh_token: str | None = None      # only for the mobile app (header X-Client: mobile); browsers get a cookie


class RefreshIn(BaseModel):
    refresh_token: str | None = Field(default=None, max_length=200)

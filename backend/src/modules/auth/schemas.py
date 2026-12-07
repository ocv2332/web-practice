from typing import Annotated, Literal

from pydantic import BaseModel, Field, SecretStr


class LoginRequest(BaseModel):
    email: Annotated[str, Field(min_length=1, max_length=254)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=72)]


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int

class CurrentUser(BaseModel):
    id: int
    name: str

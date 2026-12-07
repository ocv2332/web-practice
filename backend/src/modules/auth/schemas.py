from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints, field_validator


class LoginRequest(BaseModel):
    email: Annotated[str, Field(min_length=1, max_length=254)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=72)]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)]
    email: Annotated[
        str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254,
                               pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
    ]
    password: Annotated[SecretStr, Field(min_length=8, max_length=72)]

    @field_validator("password")
    @classmethod
    def check_bcrypt_password(cls, password: SecretStr) -> SecretStr:
        value = password.get_secret_value()
        if "\0" in value or len(value.encode("utf-8")) > 72:
            raise ValueError("Используйте пароль длиной до 72 байт.")
        return password


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int

class CurrentUser(BaseModel):
    id: int
    name: str

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(examples=["Jane Doe"])
    email: EmailStr = Field(examples=["jane@example.com"])
    password: str = Field(min_length=6, examples=["secret123"])


class LoginRequest(BaseModel):
    email: EmailStr = Field(examples=["jane@example.com"])
    password: str = Field(examples=["secret123"])

class GoogleAuthRequest(BaseModel):
    credential: str
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"access_token": "eyJhbGciOiJIUzI1NiIs...", "token_type": "bearer"}
            ]
        }
    }

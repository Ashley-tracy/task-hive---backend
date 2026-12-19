from pydantic import BaseModel, Field


class UserOut(BaseModel):
    id: int
    name: str = Field(examples=["Jane Doe"])
    email: str = Field(examples=["jane@example.com"])
    avatar_url: str | None = None

    model_config = {"from_attributes": True}

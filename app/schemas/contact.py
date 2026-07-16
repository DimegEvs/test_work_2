from pydantic import BaseModel, EmailStr, Field, field_validator

from app.utils.validators import validate_phone


class ContactRequest(BaseModel):
    name: str
    phone: str
    email: EmailStr
    comment: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2 or len(v) > 100:
            raise ValueError("Name must be between 2 and 100 characters")
        return v

    @field_validator("phone")
    @classmethod
    def validate_phone_field(cls, v: str) -> str:
        return validate_phone(v)

    @field_validator("comment")
    @classmethod
    def validate_comment(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10 or len(v) > 2000:
            raise ValueError("Comment must be between 10 and 2000 characters")
        return v


class ContactResponse(BaseModel):
    status: str
    message: str
    sentiment: str | None = None
    ai_reply: str | None = None
    warnings: list[str] = Field(default_factory=list)
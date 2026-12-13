from typing import Literal

from pydantic import BaseModel, Field, field_validator

CATEGORIES = ["General", "Certificates", "Examinations", "Admissions", "Payments", "Kiosk", "Other"]


def not_blank(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be blank")
    return value


class Register(BaseModel):
    name: str = Field(max_length=100)
    email: str = Field(max_length=200, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")
    password: str = Field(min_length=8, max_length=128)
    _strip = field_validator("name")(not_blank)


class Login(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=128)


class Question(BaseModel):
    session_id: str
    question: str = Field(max_length=1000)
    _strip = field_validator("question")(not_blank)


class Feedback(BaseModel):
    session_id: str
    helpful: bool
    comment: str | None = Field(default=None, max_length=1000)


class EscalationIn(BaseModel):
    session_id: str
    question: str = Field(max_length=2000)
    name: str | None = Field(default=None, max_length=100)
    contact: str | None = Field(default=None, max_length=200)
    _strip = field_validator("question")(not_blank)


class EscalationUpdate(BaseModel):
    status: Literal["open", "in_progress", "closed"]
    response: str | None = Field(default=None, max_length=4000)


class GrievanceIn(BaseModel):
    category: str = Field(max_length=50)
    description: str = Field(max_length=4000)
    location: str = Field(max_length=200)
    name: str | None = Field(default=None, max_length=100)
    contact: str | None = Field(default=None, max_length=200)
    _strip = field_validator("description", "location")(not_blank)

    @field_validator("category")
    @classmethod
    def known(cls, value):
        if value not in CATEGORIES:
            raise ValueError("unknown category")
        return value


class GrievanceUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved", "rejected"]
    comment: str = Field(default="", max_length=2000)


class RoleUpdate(BaseModel):
    role: Literal["user", "expert", "officer", "admin"]

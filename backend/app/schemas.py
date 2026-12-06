import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    organization_code: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=1024)


class RegisterRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=200)
    organization_code: str = Field(min_length=2, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    full_name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=12, max_length=1024)

    @field_validator("organization_name", "organization_code", "full_name")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("organization_code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    full_name: str
    email: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    csrf_token: str
    user: UserView


class CandidateCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    total_experience_months: int | None = Field(default=None, ge=0, le=960)
    highest_qualification: str | None = Field(default=None, max_length=150)
    current_company: str | None = Field(default=None, max_length=200)
    source: str | None = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        return value.strip().lower() if value else value


class CandidateUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    total_experience_months: int | None = Field(default=None, ge=0, le=960)
    highest_qualification: str | None = Field(default=None, max_length=150)
    current_company: str | None = Field(default=None, max_length=200)
    source: str | None = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        return value.strip().lower() if value else value


class CandidateView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    full_name: str
    email: str | None
    phone: str | None
    total_experience_months: int | None
    highest_qualification: str | None
    current_company: str | None
    source: str | None
    created_at: datetime
    updated_at: datetime


class VacancyCreate(BaseModel):
    department_id: uuid.UUID
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    experience_min_months: int = Field(default=0, ge=0, le=960)
    experience_max_months: int | None = Field(default=None, ge=0, le=960)
    status: str = Field(default="draft", pattern="^(draft|pending_approval)$")


class ApplicationCreate(BaseModel):
    candidate_id: uuid.UUID
    vacancy_id: uuid.UUID

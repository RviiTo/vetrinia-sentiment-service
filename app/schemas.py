"""Request and response schemas for the API."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import MAX_REVIEW_LENGTH


class ReviewRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"review": "This product is amazing! I love it."}]},
    )

    review: str = Field(
        ...,
        description="Review text, in English.",
        max_length=MAX_REVIEW_LENGTH,
    )

    @field_validator("review")
    @classmethod
    def review_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("review must not be empty")
        return value


class PredictionResponse(BaseModel):
    sentiment: str = Field(..., examples=["positive"])
    confidence: float = Field(..., ge=0.0, le=1.0, examples=[0.57])


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool


class ErrorResponse(BaseModel):
    error: str
    details: list[str] = []

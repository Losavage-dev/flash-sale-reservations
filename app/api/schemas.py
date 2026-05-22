import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.enums import ReservationStatus


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    stock: int = Field(ge=0)


class ProductResponse(BaseModel):
    id: uuid.UUID
    name: str
    stock: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ReservationCreate(BaseModel):
    product_id: uuid.UUID
    user_id: str = Field(min_length=1, max_length=255)


class ReservationResponse(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    user_id: str
    status: ReservationStatus
    expires_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class ReservationListResponse(BaseModel):
    items: list[ReservationResponse]
    total: int
    page: int
    page_size: int


class MetricsResponse(BaseModel):
    created: int
    confirmed: int
    cancelled: int
    expired: int


class SyncExpiredResponse(BaseModel):
    expired_count: int

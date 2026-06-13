
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class JobOut(BaseModel):

    id: int
    filename: str
    status: str
    row_count_raw: int
    row_count_clean: int
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    class Config:
        orm_mode = True


class JobSummaryOut(BaseModel):

    total_spend_inr: float
    total_spend_usd: float
    top_merchants: Optional[list] = None
    category_breakdown: Optional[dict] = None
    anomaly_count: int
    narrative: Optional[str] = None
    risk_level: Optional[str] = None

    class Config:
        orm_mode = True


class JobStatusOut(BaseModel):

    id: int
    status: str
    row_count_raw: int
    row_count_clean: int
    error_message: Optional[str] = None
    summary: Optional[JobSummaryOut] = None

    class Config:
        orm_mode = True


class UploadResponse(BaseModel):
    job_id: int
    status: str
    message: str

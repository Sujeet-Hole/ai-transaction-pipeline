from typing import Optional, List
from pydantic import BaseModel

from schemas.job import JobSummaryOut


class TransactionOut(BaseModel):
    id: int
    txn_id: Optional[str]
    date: Optional[str]
    merchant: Optional[str]
    amount: Optional[float]
    currency: Optional[str]
    status: Optional[str]
    category: Optional[str]
    account_id: Optional[str]
    notes: Optional[str]
    is_anomaly: bool
    anomaly_reason: Optional[str]
    llm_category: Optional[str]
    llm_failed: bool

    class Config:
        orm_mode = True


class JobResultsOut(BaseModel):
  

    job_id: int
    status: str
    transactions: List[TransactionOut]
    anomalies: List[TransactionOut]
    summary: Optional[JobSummaryOut] = None

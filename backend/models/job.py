from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship

from database.db import Base

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)

    status = Column(String, default="pending", nullable=False)

    row_count_raw = Column(Integer, default=0)
    row_count_clean = Column(Integer, default=0)

    error_message = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

  
    transactions = relationship(
        "Transaction", back_populates="job", cascade="all, delete-orphan"
    )
    summary = relationship(
        "JobSummary",
        back_populates="job",
        uselist=False,
        cascade="all, delete-orphan",
    )

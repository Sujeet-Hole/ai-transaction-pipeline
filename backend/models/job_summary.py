from sqlalchemy import Column, Integer, Float, String, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship

from database.db import Base


class JobSummary(Base):
    __tablename__ = "job_summaries"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, unique=True)

    total_spend_inr = Column(Float, default=0.0)
    total_spend_usd = Column(Float, default=0.0)

    top_merchants = Column(JSON, nullable=True) 
    category_breakdown = Column(JSON, nullable=True) 

    anomaly_count = Column(Integer, default=0)

    narrative = Column(Text, nullable=True)
    risk_level = Column(String, nullable=True)  

    llm_failed = Column(Integer, default=0) 
    job = relationship("Job", back_populates="summary")

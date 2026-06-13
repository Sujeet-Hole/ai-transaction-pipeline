
from fastapi import FastAPI

from database.db import Base, engine
from api import jobs
import models  

app = FastAPI(
    title="AI-Powered Transaction Processing Pipeline",
    description="Upload a CSV of transactions, get it cleaned, checked for anomalies, "
    "categorised and summarised by an LLM.",
    version="1.0.0",
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/")
def root():
    return {"message": "Transaction Processing Pipeline API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


app.include_router(jobs.router)

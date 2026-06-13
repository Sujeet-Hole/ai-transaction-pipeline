
import os
import uuid

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session

from database.db import get_db
from models.job import Job
from models.transaction import Transaction
from schemas.job import JobOut, JobStatusOut, UploadResponse
from schemas.transaction import JobResultsOut, TransactionOut
from workers.tasks import process_job
from config import settings

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/upload", response_model=UploadResponse)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
 

    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted")

   
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    saved_filename = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, saved_filename)

    with open(file_path, "wb") as f:
        f.write(file.file.read())

    job = Job(filename=file.filename, status="pending")
    db.add(job)
    db.commit()
    db.refresh(job)


    process_job.delay(job.id, file_path)

    return UploadResponse(
        job_id=job.id,
        status=job.status,
        message="File uploaded, job queued for processing",
    )


@router.get("", response_model=list[JobOut])
def list_jobs(status: str | None = Query(default=None), db: Session = Depends(get_db)):
  

    query = db.query(Job)
    if status:
        query = query.filter(Job.status == status)

    jobs = query.order_by(Job.created_at.desc()).all()
    return jobs


@router.get("/{job_id}/status", response_model=JobStatusOut)
def get_job_status(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobStatusOut(
        id=job.id,
        status=job.status,
        row_count_raw=job.row_count_raw,
        row_count_clean=job.row_count_clean,
        error_message=job.error_message,
        summary=job.summary if job.status == "completed" else None,
    )


@router.get("/{job_id}/results", response_model=JobResultsOut)
def get_job_results(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job is not completed yet (current status: {job.status})",
        )

    transactions = db.query(Transaction).filter(Transaction.job_id == job_id).all()
    anomalies = [t for t in transactions if t.is_anomaly]

    return JobResultsOut(
        job_id=job.id,
        status=job.status,
        transactions=transactions,
        anomalies=anomalies,
        summary=job.summary,
    )

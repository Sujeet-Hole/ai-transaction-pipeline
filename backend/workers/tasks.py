
import logging
from collections import Counter, defaultdict
from datetime import datetime, timezone

from workers.celery_app import celery_app
from database.db import SessionLocal
from models.job import Job
from models.transaction import Transaction
from models.job_summary import JobSummary
from services.csv_cleaner import clean_rows
from services.anomaly_detector import detect_anomalies
from services import llm_service
from utils.file_helpers import read_csv_rows

logger = logging.getLogger(__name__)


@celery_app.task(name="process_job")
def process_job(job_id: int, file_path: str):
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job is None:
            logger.error("Job %s not found", job_id)
            return

        job.status = "processing"
        db.commit()

  
        raw_rows = read_csv_rows(file_path)
        job.row_count_raw = len(raw_rows)

        cleaned_rows = clean_rows(raw_rows)
        job.row_count_clean = len(cleaned_rows)

     

        cleaned_rows = detect_anomalies(cleaned_rows)

    

        rows_needing_category = [
            row for row in cleaned_rows if row["category"] == "Uncategorised"
        ]
        category_mapping, classify_failed, classify_raw = llm_service.classify_transactions(
            rows_needing_category
        )

        for i, row in enumerate(rows_needing_category):
            if i in category_mapping:
                row["llm_category"] = category_mapping[i]
                row["llm_raw_response"] = classify_raw
                row["llm_failed"] = False
            else:
                row["llm_category"] = None
                row["llm_raw_response"] = classify_raw
                row["llm_failed"] = classify_failed

   
        for row in cleaned_rows:
            row.setdefault("llm_category", None)
            row.setdefault("llm_raw_response", None)
            row.setdefault("llm_failed", False)

    
        for row in cleaned_rows:
            txn = Transaction(
                job_id=job.id,
                txn_id=row["txn_id"],
                date=row["date"],
                merchant=row["merchant"],
                amount=row["amount"],
                currency=row["currency"],
                status=row["status"],
                category=row["category"],
                account_id=row["account_id"],
                notes=row["notes"],
                is_anomaly=row["is_anomaly"],
                anomaly_reason=row["anomaly_reason"],
                llm_category=row["llm_category"],
                llm_raw_response=row["llm_raw_response"],
                llm_failed=row["llm_failed"],
            )
            db.add(txn)

        stats = _build_stats(cleaned_rows)
        narrative_result, narrative_failed, narrative_raw = llm_service.generate_narrative(stats)

        summary = JobSummary(
            job_id=job.id,
            total_spend_inr=stats["total_spend_by_currency"].get("INR", 0.0),
            total_spend_usd=stats["total_spend_by_currency"].get("USD", 0.0),
            top_merchants=stats["top_merchants"],
            category_breakdown=stats["category_breakdown"],
            anomaly_count=stats["anomaly_count"],
            narrative=narrative_result.get("narrative"),
            risk_level=narrative_result.get("risk_level"),
            llm_failed=1 if narrative_failed else 0,
        )
        db.add(summary)


        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

    except Exception as exc:  # noqa: BLE001
        logger.exception("Job %s failed", job_id)
        db.rollback()
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(exc)
            db.commit()
    finally:
        db.close()


def _build_stats(rows: list[dict]) -> dict:


    total_spend_by_currency = defaultdict(float)
    merchant_totals = Counter()
    category_totals = defaultdict(float)
    anomaly_count = 0

    for row in rows:
        amount = row["amount"] or 0
        currency = row["currency"] or "UNKNOWN"

        total_spend_by_currency[currency] += amount
        merchant_totals[row["merchant"]] += amount
        category_totals[row["category"]] += amount

        if row["is_anomaly"]:
            anomaly_count += 1

    top_merchants = [
        {"merchant": merchant, "total_amount": round(total, 2)}
        for merchant, total in merchant_totals.most_common(3)
    ]

    return {
        "total_transactions": len(rows),
        "total_spend_by_currency": {
            k: round(v, 2) for k, v in total_spend_by_currency.items()
        },
        "top_merchants": top_merchants,
        "category_breakdown": {k: round(v, 2) for k, v in category_totals.items()},
        "anomaly_count": anomaly_count,
    }


import statistics

from config import settings


def detect_anomalies(rows: list[dict]) -> list[dict]:


    amounts_by_account: dict[str, list[float]] = {}
    for row in rows:
        if row["amount"] is not None:
            amounts_by_account.setdefault(row["account_id"], []).append(row["amount"])

    medians = {
        account: statistics.median(amounts)
        for account, amounts in amounts_by_account.items()
    }

    for row in rows:
        reasons = []
        account_median = medians.get(row["account_id"])
        if (
            row["amount"] is not None
            and account_median
            and row["amount"] > 3 * account_median
        ):
            reasons.append("Amount exceeds 3x account median")

        merchant_lower = (row["merchant"] or "").lower()
        if row["currency"] == "USD" and merchant_lower in settings.DOMESTIC_ONLY_MERCHANTS:
            reasons.append("USD currency used with a domestic-only merchant")

        row["is_anomaly"] = len(reasons) > 0
        row["anomaly_reason"] = "; ".join(reasons) if reasons else None

    return rows

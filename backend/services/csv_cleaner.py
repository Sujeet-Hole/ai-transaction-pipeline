
from datetime import datetime

DATE_FORMATS = ["%d-%m-%Y", "%Y/%m/%d"]


def normalize_date(raw_date: str) -> str:

    raw_date = (raw_date or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw_date, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue


    try:
        return datetime.strptime(raw_date, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        return raw_date


def normalize_amount(raw_amount: str):
 
    if raw_amount is None:
        return None

    cleaned = str(raw_amount).strip().replace("$", "").replace(",", "")
    if cleaned == "":
        return None

    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None


def clean_rows(raw_rows: list[dict]) -> list[dict]:
    cleaned_rows = []
    seen = set()

    for row in raw_rows:
        cleaned = {
            "txn_id": (row.get("txn_id") or "").strip() or None,
            "date": normalize_date(row.get("date", "")),
            "merchant": (row.get("merchant") or "").strip(),
            "amount": normalize_amount(row.get("amount")),
            "currency": (row.get("currency") or "").strip().upper(),
            "status": (row.get("status") or "").strip().upper(),
            "category": (row.get("category") or "").strip() or "Uncategorised",
            "account_id": (row.get("account_id") or "").strip(),
            "notes": (row.get("notes") or "").strip(),
        }


        dedup_key = tuple(cleaned.values())
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        cleaned_rows.append(cleaned)

    return cleaned_rows

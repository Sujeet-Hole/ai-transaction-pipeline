
from services.csv_cleaner import normalize_date, normalize_amount, clean_rows


def test_normalize_date_dd_mm_yyyy():
    assert normalize_date("04-09-2024") == "2024-09-04"


def test_normalize_date_yyyy_mm_dd_with_slashes():
    assert normalize_date("2024/02/05") == "2024-02-05"


def test_normalize_amount_strips_dollar_sign():
    assert normalize_amount("$11325.79") == 11325.79


def test_normalize_amount_plain_number():
    assert normalize_amount("6874.1") == 6874.1


def test_normalize_amount_empty_returns_none():
    assert normalize_amount("") is None


def test_clean_rows_fills_missing_category():
    rows = [
        {
            "txn_id": "TXN1000",
            "date": "23-11-2024",
            "merchant": "Amazon",
            "amount": "423.91",
            "currency": "inr",
            "status": "failed",
            "category": "",
            "account_id": "ACC004",
            "notes": "",
        }
    ]
    cleaned = clean_rows(rows)
    assert cleaned[0]["category"] == "Uncategorised"
    assert cleaned[0]["currency"] == "INR"
    assert cleaned[0]["status"] == "FAILED"


def test_clean_rows_removes_exact_duplicates():
    row = {
        "txn_id": "TXN1009",
        "date": "11-03-2024",
        "merchant": "MakeMyTrip",
        "amount": "7428.06",
        "currency": "USD",
        "status": "success",
        "category": "Travel",
        "account_id": "ACC004",
        "notes": "SUSPICIOUS",
    }
    cleaned = clean_rows([row, row.copy()])
    assert len(cleaned) == 1

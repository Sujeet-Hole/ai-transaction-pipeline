
from services.anomaly_detector import detect_anomalies


def _row(account_id, amount, currency="INR", merchant="Amazon"):
    return {
        "txn_id": "TXN",
        "date": "2024-01-01",
        "merchant": merchant,
        "amount": amount,
        "currency": currency,
        "status": "SUCCESS",
        "category": "Shopping",
        "account_id": account_id,
        "notes": "",
    }


def test_flags_amount_above_3x_median():
    rows = [
        _row("ACC001", 100),
        _row("ACC001", 100),
        _row("ACC001", 100),
        _row("ACC001", 500),  # median is 100, 500 > 3*100
    ]
    result = detect_anomalies(rows)
    assert result[3]["is_anomaly"] is True
    assert "median" in result[3]["anomaly_reason"].lower()


def test_does_not_flag_normal_amounts():
    rows = [
        _row("ACC001", 100),
        _row("ACC001", 110),
        _row("ACC001", 120),
    ]
    result = detect_anomalies(rows)
    assert all(r["is_anomaly"] is False for r in result)


def test_flags_usd_with_domestic_only_merchant():
    rows = [
        _row("ACC001", 100, currency="USD", merchant="Swiggy"),
        _row("ACC001", 100, currency="INR", merchant="Swiggy"),
    ]
    result = detect_anomalies(rows)
    assert result[0]["is_anomaly"] is True
    assert "domestic" in result[0]["anomaly_reason"].lower()
    assert result[1]["is_anomaly"] is False

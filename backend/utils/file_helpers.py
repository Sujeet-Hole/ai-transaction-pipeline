import csv


def read_csv_rows(file_path: str) -> list[dict]:
    """Read a CSV file and return a list of dicts (one per row)."""
    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [row for row in reader]

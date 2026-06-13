import os

SAMPLE_CSV = os.path.join(os.path.dirname(__file__), "sample.csv")

def test_upload_and_full_pipeline(client):
    with open(SAMPLE_CSV, "rb") as f:
        response = client.post(
            "/jobs/upload",
            files={"file": ("sample.csv", f, "text/csv")},
        )

    assert response.status_code == 200
    data = response.json()
    job_id = data["job_id"]
    assert data["status"] in ("pending", "processing", "completed")

   
    status_response = client.get(f"/jobs/{job_id}/status")
    assert status_response.status_code == 200
    status_data = status_response.json()
    assert status_data["status"] == "completed"
  
    assert status_data["row_count_raw"] == 6
    assert status_data["row_count_clean"] == 5
    assert status_data["summary"] is not None
    assert status_data["summary"]["risk_level"] in ("low", "medium", "high")


    results_response = client.get(f"/jobs/{job_id}/results")
    assert results_response.status_code == 200
    results_data = results_response.json()
    assert len(results_data["transactions"]) == 5

    anomaly_txn_ids = [t["txn_id"] for t in results_data["anomalies"]]
    assert "TXN1006" in anomaly_txn_ids


    uncategorised = [t for t in results_data["transactions"] if t["category"] == "Uncategorised"]
    assert len(uncategorised) == 2 
    assert all(t["llm_failed"] is True for t in uncategorised)


def test_results_not_ready_for_unknown_job(client):
    response = client.get("/jobs/9999/status")
    assert response.status_code == 404


def test_list_jobs(client):
    response = client.get("/jobs")
    assert response.status_code == 200
    jobs = response.json()
    assert isinstance(jobs, list)
    assert len(jobs) >= 1


def test_list_jobs_filter_by_status(client):
    response = client.get("/jobs?status=completed")
    assert response.status_code == 200
    jobs = response.json()
    assert all(job["status"] == "completed" for job in jobs)


def test_upload_rejects_non_csv(client):
    response = client.post(
        "/jobs/upload",
        files={"file": ("not_a_csv.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400

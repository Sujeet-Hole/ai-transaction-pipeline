Transaction Processing Pipeline
My submission for the backend internship assignment.
What it does
Upload a messy CSV of transactions, the API cleans it up in the background, runs it through an LLM for categorization, and you poll for the results.
The flow:

POST /jobs/upload — saves the file, queues a background job, returns a job_id
Celery worker picks it up and cleans the data (date normalization, strips $ signs, removes dupes, fills missing categories)
Anomaly detection runs — flags anything where the amount is 3x+ the account median, or USD on an India-only merchant (Swiggy, Zomato etc.)
Uncategorized rows get sent to the LLM in one batched call
Overall stats go to the LLM for a short narrative + risk level
Everything saved to Postgres
Poll GET /jobs/{job_id}/status till completed, then hit GET /jobs/{job_id}/results

Stack
FastAPI + Celery + Redis + PostgreSQL + Groq (OpenAI-compatible) + Docker Compose
Running it
Just need Docker installed.
bashdocker compose up --build
Starts 4 containers — api (port 8000), worker, db, redis. Tables get created automatically on startup so no migration step needed.
Swagger UI at http://localhost:8000/docs.
API key setup
Copy .env.example to .env and add your Groq/xAI key:
XAI_API_KEY=your_key_here
XAI_BASE_URL=https://api.groq.com/openai/v1
XAI_MODEL=llama3-70b-8192
If you leave it empty the pipeline still runs end-to-end — LLM steps fall back to rule-based and llm_failed gets set to true on those rows so you can tell.
Endpoints
POST /jobs/upload — upload CSV, get back job_id
GET /jobs/{job_id}/status — check status, get summary once done
GET /jobs/{job_id}/results — full output (transactions, anomalies, summary)
GET /jobs — list all jobs, supports ?status= filter
Project layout
backend/
├── api/          # routes
├── models/       # SQLAlchemy models
├── schemas/      # Pydantic schemas
├── services/     # cleaning, anomaly detection, LLM calls
├── workers/      # Celery task
├── database/     # db setup
├── tests/
└── main.py
Kept it flat intentionally — one router, three service files. No point adding layers for a 90-row CSV.
Some decisions I made
One Celery task not multiple chained ones — the steps are sequential and the whole thing runs in a few seconds anyway. Using chain()/chord() would've made debugging annoying for no real benefit here.
Saving raw LLM response — I store llm_raw_response on each transaction row so if the output looks off you can see exactly what came back.
No Alembic — three tables that won't change, create_all() on startup is fine. Would use Alembic if the schema was evolving.
Added Zomato to domestic-only list — assignment mentioned Swiggy/Ola/IRCTC, but the sample data had a USD Zomato transaction which is also suspicious so I added it.
Tests
bashcd backend
pip install -r requirements.txt
pytest
Uses SQLite + Celery eager mode so you don't need Docker running. Three test files — csv cleaner, anomaly detector, and a full end-to-end flow test.
What I'd fix with more time

Pagination on results endpoints
S3 for file storage instead of local volume
Filter transactions by category via query param
Periodic cleanup task for old uploaded files
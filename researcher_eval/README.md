# Scopus Researcher Evaluation System

> **Production-ready academic researcher evaluation platform** powered by Scopus API, FastAPI, Celery, and Streamlit.

---

## 🏗️ Architecture Overview

```
┌──────────────────────────────────────────────────────────┐
│                    Streamlit Dashboard                    │
│     Upload │ Rankings │ Researcher Profile │ Analytics   │
└─────────────────────┬────────────────────────────────────┘
                      │ HTTP
┌─────────────────────▼────────────────────────────────────┐
│                   FastAPI Backend                         │
│    /jobs  │  /researchers  │  /reports  │  /health       │
└─────────────────────┬────────────────────────────────────┘
                      │ Celery tasks
┌─────────────────────▼────────────────────────────────────┐
│                  Redis (Broker + Backend)                  │
└────────┬─────────────────────────────────────────────────┘
         │
    ┌────▼──────────┐     ┌─────────────────────────────┐
    │  Worker Batch │     │       Worker Reports         │
    │  (8 threads)  │     │       (2 threads)            │
    │               │     │                             │
    │  Agent 1      │     │  PDF Generator (ReportLab)  │
    │  ↓ Resolve    │     │  Excel Generator (openpyxl) │
    │  Agent 2      │     └─────────────────────────────┘
    │  ↓ Collect    │
    │  Agent 3      │
    │  ↓ Analyze    │
    └───────────────┘
         │
    ┌────▼─────────────────────────────────────────────────┐
    │           PostgreSQL (Supabase)                       │
    │   BatchJob │ Researcher │ Publication │ Report       │
    └──────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.11+
- Redis (or Docker)
- Supabase account (or local PostgreSQL)
- Scopus API keys (already in `keys.txt`)

### 2. Setup Environment

```bash
cd researcher_eval
cp .env.example .env
```

Edit `.env` and fill in:
```env
# Supabase PostgreSQL (replace YOUR_PASSWORD)
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@db.vunxmuacaxyimfmpevwm.supabase.co:5432/postgres

# OpenAI (for researcher summaries)
OPENAI_API_KEY=sk-...

# Redis (local or Docker)
REDIS_URL=redis://localhost:6379/0
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Start Redis

```bash
# Using Docker (recommended):
docker run -d -p 6379:6379 redis:7-alpine

# Or install Redis locally and run:
# redis-server
```

### 5. Start FastAPI Backend

```bash
# From the project root (PythonProject4/)
uvicorn researcher_eval.api.main:app --host 0.0.0.0 --port 8000 --reload
```

API docs: http://localhost:8000/docs

### 6. Start Celery Workers

```bash
# Batch processing worker (run from PythonProject4/)
celery -A researcher_eval.workers.celery_app worker \
  --queues=batch_processing,default \
  --concurrency=8 \
  --loglevel=info

# Reports worker (new terminal)
celery -A researcher_eval.workers.celery_app worker \
  --queues=reports \
  --concurrency=2 \
  --loglevel=info
```

### 7. Start Streamlit Dashboard

```bash
streamlit run researcher_eval/dashboard/streamlit_app.py
```

Dashboard: http://localhost:8501

---

## 🐳 Docker Deployment (Recommended)

```bash
cd researcher_eval

# Build and start all services
docker compose up -d

# View logs
docker compose logs -f api
docker compose logs -f worker_batch

# Stop everything
docker compose down
```

Services:
| Service | Port | URL |
|---|---|---|
| FastAPI | 8000 | http://localhost:8000 |
| Streamlit | 8501 | http://localhost:8501 |
| Flower (monitoring) | 5555 | http://localhost:5555 |
| Redis | 6379 | internal |

---

## 📂 Project Structure

```
researcher_eval/
├── api/
│   ├── main.py              # FastAPI app entrypoint
│   ├── deps.py              # Shared dependencies
│   └── routers/
│       ├── jobs.py          # Batch job endpoints
│       ├── researchers.py   # Researcher profile endpoints
│       └── reports.py       # Report generation endpoints
├── agents/
│   ├── agent1_resolver.py   # Name → Scopus ID resolution
│   ├── agent2_collector.py  # Metric collection + SJR quartiles
│   └── agent3_analyzer.py   # Scoring + ranking + summaries
├── core/
│   ├── key_rotator.py       # Thread-safe API key rotation
│   ├── scopus_client.py     # Async Scopus API client
│   ├── cache.py             # Redis + PostgreSQL cache
│   └── scoring.py           # Weighted scoring engine
├── db/
│   ├── models.py            # SQLAlchemy ORM models
│   └── database.py          # Async engine + sessions
├── workers/
│   ├── celery_app.py        # Celery configuration
│   └── tasks.py             # Pipeline tasks
├── llm/
│   └── summarizer.py        # LangChain LLM summarizer
├── reports/
│   ├── pdf_generator.py     # ReportLab PDF generation
│   └── excel_generator.py   # openpyxl Excel generation
├── dashboard/
│   └── streamlit_app.py     # Full Streamlit UI
├── tests/
│   ├── test_scoring.py
│   └── test_key_rotator.py
├── config.py                # Pydantic settings
├── requirements.txt
├── .env.example
├── docker-compose.yml
├── Dockerfile.api
└── Dockerfile.worker
```

---

## 📊 Scoring Model

| Metric | Weight | Normalization |
|---|---|---|
| H-Index | **25%** | Percentile within batch |
| Total Citations | **20%** | log₁p → percentile |
| Total Publications | **15%** | log₁p → percentile |
| Q1/Q2 Journal Ratio | **20%** | Raw ratio (0–1) |
| Productivity Trend | **10%** | Linear slope → sigmoid |
| Co-author Count | **10%** | log₁p → percentile |

**Categories:**
| Score | Category |
|---|---|
| ≥ 80 | 🟢 Excellent |
| 65–79 | 🔵 Very Good |
| 50–64 | 🟣 Good |
| 35–49 | 🟡 Average |
| < 35 | 🔴 Weak |

---

## 📋 CSV Input Format

```csv
Name,Department
Mohammed Al-Ahmad,Computer Science
Sara Hassan,Medicine
Ahmed Khalil,Engineering
```

Required column: **Name** (full researcher name)
Optional column: **Department**

---

## 🔑 Scopus API Keys

Keys are loaded from `keys.txt` (one key per line, `#` for comments).
The system automatically rotates keys and handles 429 rate limits with 60-second cooldowns.

---

## 🧪 Running Tests

```bash
# From PythonProject4/ directory
pytest researcher_eval/tests/ -v --tb=short

# With coverage
pytest researcher_eval/tests/ --cov=researcher_eval --cov-report=html
```

---

## 🔧 Configuration Reference

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | Supabase PostgreSQL URL | — |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `OPENAI_API_KEY` | OpenAI key for summaries | — |
| `LLM_PROVIDER` | `openai` / `gemini` / `ollama` | `openai` |
| `LLM_ENABLED` | Toggle LLM summaries | `true` |
| `SCOPUS_AFFILIATION_ID` | Restrict to institution | empty (global) |
| `CELERY_WORKER_CONCURRENCY` | Parallel Celery workers | `8` |

---

## 📡 Key API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/jobs/upload` | Upload CSV/Excel, start batch |
| `GET` | `/jobs/{id}/status` | Poll progress |
| `GET` | `/jobs/{id}/results` | Get ranked results |
| `GET` | `/researchers/{id}` | Full researcher profile |
| `POST` | `/reports/pdf/{id}` | Generate individual PDF |
| `POST` | `/reports/excel/{job_id}` | Generate Excel workbook |
| `GET` | `/health` | System health check |

---

## 🐛 Troubleshooting

**Redis connection refused:**
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

**Database connection error:**
- Check `DATABASE_URL` in `.env`
- Ensure Supabase project is active
- Check if IP is allowed in Supabase network settings

**Scopus 429 errors:**
- The system auto-rotates keys and waits 60s
- Add more keys to `keys.txt` for higher throughput

**SJR CSV not found:**
- Ensure `scimagojr 2024.csv` is in the parent directory
- Update `SJR_CSV_PATH` in `.env`

---

## 📜 License

Internal university use. Not for redistribution.

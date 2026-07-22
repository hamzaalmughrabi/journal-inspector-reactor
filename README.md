<div align="center">
  <h1 align="center">☢️ Journal Inspector Nuclear Reactor</h1>

  <p align="center">
    An advanced academic evaluation platform utilizing Machine Learning to assess journal risks and manage research awards.
    <br />
    <br />
    <a href="#-features">✨ Features</a>
    ·
    <a href="#-tech-stack">💻 Tech Stack</a>
    ·
    <a href="#-getting-started">🚀 Getting Started</a>
  </p>
</div>

---

## 🌟 About The Project

**Journal Inspector Nuclear Reactor** is a powerful, high-performance web application designed to evaluate academic journals, compute dynamic institutional metrics, and manage research awards. Powered by a custom-built Machine Learning Risk Model and backed by robust data pipelines, this platform is tailored to empower research institutions in monitoring academic excellence and mitigating publication risks.

## ✨ Features

- 🧠 **ML-Powered Risk Assessment:** Evaluates journals using a pre-trained scikit-learn model to flag potentially risky publications.
- 🏆 **Research Awards Dashboard:** Seamlessly track and manage research awards and researcher evaluations.
- 📊 **Dynamic Analytics:** Computes real-time ZU (Zayed University or similar) metrics and provides a comprehensive dashboard for institutional monitoring.
- 🚀 **Asynchronous Processing:** Built with FastAPI and background workers to handle large datasets and APIs efficiently.
- 🐳 **Docker Ready:** Fully containerized for rapid deployment across any environment.
- 🔐 **Robust Database:** Leverages SQLite/PostgreSQL caching to ensure low latency and high availability.

## 💻 Tech Stack

- **Backend Framework:** FastAPI & Uvicorn
- **Data Science & ML:** Pandas, NumPy, scikit-learn, joblib
- **Database:** SQLite (local caching), PostgreSQL (via psycopg2)
- **Task Scheduling:** APScheduler, asyncio
- **Deployment:** Docker & AWS shell scripts

## 🚀 Getting Started

Follow these instructions to get a local copy up and running.

### Prerequisites

Ensure you have Python 3.9+ installed on your system.

### Installation

1. **Clone the repository** (if applicable) or download the source code:
   ```sh
   git clone https://github.com/your-username/journal-inspector.git
   cd journal-inspector
   ```

2. **Create a Virtual Environment** and activate it:
   ```sh
   python -m venv venv
   # On Windows
   venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```sh
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   - Copy `.env.example` to `.env` and configure your API keys and database credentials.
   ```sh
   cp .env.example .env
   ```

5. **Run the Application:**
   ```sh
   uvicorn app:app --reload --host 0.0.0.0 --port 8000
   ```
   *Alternatively, on Windows, you can simply run:*
   ```cmd
   run_app.bat
   ```

6. **Access the Application:**
   Open your browser and navigate to `http://localhost:8000`. To access the Awards Dashboard, go to `http://localhost:8000/awards-dashboard`.

## 📂 Project Structure

```text
├── app.py                      # Main FastAPI application entry point
├── awards_routes.py            # Routes for the Awards module
├── core/                       # Core metrics calculation and ML utilities
├── data/                       # Local SQLite caching & database files
├── data_assets/                # Reference lists and overrides (e.g., discontinued journals)
├── static/                     # Static assets (HTML, CSS, JS) for dashboards
├── docker-compose.yml          # Container deployment configuration
└── requirements.txt            # Python dependencies
```

## 📜 Copyright

Copyright (c) 2026 Hamza Almughrabi. All rights reserved. This code is provided for viewing purposes only. No permission is granted to use, modify, or distribute it.

---
<div align="center">
  <sub>Science is Elegant.</sub>
</div>

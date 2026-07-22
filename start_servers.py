import subprocess
import time
import os

env = os.environ.copy()
env['PYTHONUTF8'] = '1'

# Start Streamlit
sl = subprocess.Popen(
    ['python', '-m', 'streamlit', 'run', 'researcher_eval/dashboard/standalone_dashboard.py', '--server.port=8501', '--server.headless=true', '--browser.gatherUsageStats=false'],
    env=env
)

# Start FastAPI
api = subprocess.Popen(
    ['python', '-m', 'uvicorn', 'researcher_eval.api.main:app', '--host', '0.0.0.0', '--port', '8000', '--reload'],
    env=env
)

# Start Old Journal Scanner (app.py)
journal_app = subprocess.Popen(
    ['python', '-m', 'uvicorn', 'app:app', '--host', '0.0.0.0', '--port', '8080'],
    env=env
)

print('Servers launched. Press Ctrl+C to stop.')
try:
    sl.wait()
    api.wait()
    journal_app.wait()
except KeyboardInterrupt:
    print("Shutting down...")
    sl.terminate()
    api.terminate()
    journal_app.terminate()

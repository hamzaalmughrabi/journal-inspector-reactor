@echo off
echo ===================================================
echo Starting Scientific Research Awards System...
echo The app will be available at: http://localhost:8006
echo ===================================================
python -m uvicorn app:app --host 0.0.0.0 --port 8006 --reload
pause

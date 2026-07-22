"""
auto_import.py - Weekly automated Scopus import
Runs on the AWS server via cron every Sunday at 02:00 AM.
Calls the /import/start endpoint directly (no cycle needed).
"""

import requests
import time

BASE_URL = "http://127.0.0.1:8006/api/awards"

def auto_scan():
    print("=== Starting automated weekly Scopus scan ===")

    # Start import (settings + global_load_date_from read from DB automatically)
    try:
        resp = requests.post(f"{BASE_URL}/import/start", json={}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        batch_id = data.get("batch_id")
        print(f"Import started — batch_id: {batch_id}")
        print(f"Query: {data.get('query')}")
    except Exception as e:
        print(f"ERROR starting import: {e}")
        return

    # Poll until complete
    max_wait = 7200  # 2 hours max
    waited = 0
    while waited < max_wait:
        time.sleep(30)
        waited += 30
        try:
            status_resp = requests.get(f"{BASE_URL}/import/batches/{batch_id}", timeout=15)
            status = status_resp.json()
            prog = status.get("progress", 0)
            state = status.get("status", "running")
            print(f"  [{waited}s] {state} — {prog}% | new={status.get('new',0)} updated={status.get('updated',0)} errors={status.get('errors',0)}")
            if state in ("completed", "failed", "partial", "stopped"):
                break
        except Exception as e:
            print(f"  Poll error: {e}")

    print(f"Import finished with status: {state}")

    # Auto-calculate awards on new papers
    try:
        calc_resp = requests.post(f"{BASE_URL}/calculate", timeout=120)
        calc_data = calc_resp.json()
        print(f"Calculation done: {calc_data.get('message')}")
    except Exception as e:
        calc_data = {"message": f"Calculation failed: {e}"}
        print(f"ERROR during calculation: {e}")

    print("=== Sending Email Notification ===")
    try:
        from email_utils import send_email_notification
        subject = f"Weekly Scopus Scan: {state.capitalize()}"
        msg = f"Import status: {state}\nProgress: {prog}%\nNew papers: {status.get('new', 0)}\nUpdated papers: {status.get('updated', 0)}\nErrors: {status.get('errors', 0)}\n\nCalculation Status: {calc_data.get('message', 'N/A')}"
        send_email_notification(subject, msg)
    except Exception as e:
        print(f"Failed to send email notification: {e}")

    print("=== Weekly scan complete ===")

if __name__ == "__main__":
    auto_scan()

import requests

def test_api():
    try:
        response = requests.get("http://localhost:8006/api/zu-dashboard")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_api()

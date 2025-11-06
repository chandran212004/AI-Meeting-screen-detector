import requests

try:
    response = requests.get("http://127.0.0.1:8001/health", timeout=3)
    print(f"Minimal API Status: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Minimal API failed: {e}")

try:
    response = requests.get("http://127.0.0.1:8000/api/health", timeout=3)
    print(f"Debug API Status: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Debug API failed: {e}")

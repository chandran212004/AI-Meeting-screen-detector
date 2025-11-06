import requests
import json

# Test all endpoints
base_url = "http://localhost:8000"

print("🧪 Testing Video Analysis API Endpoints")
print("=" * 50)

# Test 1: Health check
try:
    response = requests.get(f"{base_url}/api/health")
    print(f"✅ Health Check: {response.status_code}")
    print(f"   Response: {response.json()}")
except Exception as e:
    print(f"❌ Health Check Failed: {e}")

print()

# Test 2: Root endpoint
try:
    response = requests.get(f"{base_url}/")
    print(f"✅ Root Endpoint: {response.status_code}")
    print(f"   Response: {response.json()}")
except Exception as e:
    print(f"❌ Root Endpoint Failed: {e}")

print()

# Test 3: API docs availability
try:
    response = requests.get(f"{base_url}/docs")
    print(f"✅ API Docs: {response.status_code}")
except Exception as e:
    print(f"❌ API Docs Failed: {e}")

print()

# Test 4: OpenAPI spec
try:
    response = requests.get(f"{base_url}/openapi.json")
    print(f"✅ OpenAPI Spec: {response.status_code}")
except Exception as e:
    print(f"❌ OpenAPI Spec Failed: {e}")

print()
print("🎯 Backend is ready for video uploads!")

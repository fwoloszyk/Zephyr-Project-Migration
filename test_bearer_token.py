"""Test Zephyr bearer token validity"""
import requests
import json
import base64
from datetime import datetime

# Load token from config.json
with open('config.json', 'r') as f:
    _config = json.load(f)
BEARER_TOKEN = _config['zephyr_bearer_token']
PROJECT_KEY = _config.get('source_project', 'AQA')

def decode_jwt_payload(token):
    """Decode JWT payload without verification"""
    parts = token.split('.')
    if len(parts) != 3:
        return None

    # Add padding if needed
    payload = parts[1]
    padding = 4 - len(payload) % 4
    if padding != 4:
        payload += '=' * padding

    decoded = base64.urlsafe_b64decode(payload)
    return json.loads(decoded)

print("=" * 60)
print("ZEPHYR BEARER TOKEN VALIDATION TEST")
print("=" * 60)

# Check token expiration
payload = decode_jwt_payload(BEARER_TOKEN)
if payload:
    print("\n1. JWT Payload:")
    print(json.dumps(payload, indent=2))

    exp_timestamp = payload.get('exp')
    iat_timestamp = payload.get('iat')

    if exp_timestamp:
        exp_date = datetime.fromtimestamp(exp_timestamp)
        iat_date = datetime.fromtimestamp(iat_timestamp) if iat_timestamp else None
        now = datetime.now()

        print(f"\n2. Token Dates:")
        if iat_date:
            print(f"   Issued:  {iat_date}")
        print(f"   Expires: {exp_date}")
        print(f"   Now:     {now}")

        if now < exp_date:
            print(f"   [OK] Token is VALID (expires in {(exp_date - now).days} days)")
        else:
            print(f"   [EXPIRED] Token is EXPIRED (expired {(now - exp_date).days} days ago)")

print("\n3. Testing API Call:")
print(f"   Endpoint: https://prod-api.zephyr4jiracloud.com/v2/testcases")

headers = {
    'Authorization': f'Bearer {BEARER_TOKEN}',
    'Content-Type': 'application/json'
}

# Try to fetch test cases with project filter
params = {
    'projectKey': PROJECT_KEY,
    'maxResults': 10
}

try:
    response = requests.get(
        'https://prod-api.zephyr4jiracloud.com/v2/testcases',
        headers=headers,
        params=params,
        timeout=30
    )

    print(f"\n   Status Code: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"   [OK] SUCCESS! Token is valid and working.")
        print(f"\n4. Response Data:")
        print(json.dumps(data, indent=2)[:1000])  # First 1000 chars

        if 'values' in data:
            print(f"\n   Found {len(data.get('values', []))} test cases")

    elif response.status_code == 401:
        print(f"   [X] AUTHENTICATION FAILED - Token is invalid or expired")
        print(f"   Response: {response.text}")
    else:
        print(f"   [X] ERROR: {response.status_code}")
        print(f"   Response: {response.text}")

except Exception as e:
    print(f"   [X] EXCEPTION: {e}")

print("\n" + "=" * 60)

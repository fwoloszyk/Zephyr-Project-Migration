#!/usr/bin/env python3
"""
Test script to probe Zephyr API and find the correct authentication method.
"""

import requests
import json
from requests.auth import HTTPBasicAuth

# Load config
with open('config.json', 'r') as f:
    config = json.load(f)

jira_url = config['jira_url']
email = config['email']
api_token = config['api_token']
project_key = config['source_project']

print("=" * 70)
print("ZEPHYR API PROBE")
print("=" * 70)
print()

# Test 1: Try to access Zephyr API with Jira credentials
print("TEST 1: Trying Zephyr API with Jira Basic Auth...")
try:
    zephyr_url = "https://prod-api.zephyr4jiracloud.com/v2/testcases"

    # Try with Basic Auth (Jira style)
    response = requests.get(
        zephyr_url,
        auth=HTTPBasicAuth(email, api_token),
        params={'projectKey': project_key, 'maxResults': 5},
        timeout=10
    )

    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")

    if response.status_code == 200:
        print("✓ SUCCESS! Can use Jira credentials with Zephyr API")
        data = response.json()
        print(f"Data structure: {list(data.keys()) if isinstance(data, dict) else type(data)}")
    elif response.status_code == 401:
        print("✗ Need different authentication method")
    else:
        print(f"✗ Error: {response.status_code}")

except Exception as e:
    print(f"✗ Error: {e}")

print()

# Test 2: Try with Bearer token (using Jira token as Bearer)
print("TEST 2: Trying Zephyr API with Bearer token (Jira token)...")
try:
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }

    response = requests.get(
        zephyr_url,
        headers=headers,
        params={'projectKey': project_key, 'maxResults': 5},
        timeout=10
    )

    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")

    if response.status_code == 200:
        print("✓ SUCCESS! Can use Jira token as Bearer token")
        data = response.json()
        print(f"Data structure: {list(data.keys()) if isinstance(data, dict) else type(data)}")
    elif response.status_code == 401:
        print("✗ Need different authentication method")
    else:
        print(f"✗ Error: {response.status_code}")

except Exception as e:
    print(f"✗ Error: {e}")

print()

# Test 3: Check if there's a Zephyr section in Jira project
print("TEST 3: Checking for Zephyr configuration in Jira...")
try:
    # Try to get project details with Zephyr fields
    url = f"{jira_url}/rest/api/3/project/{project_key}"
    response = requests.get(
        url,
        auth=HTTPBasicAuth(email, api_token),
        timeout=10
    )

    if response.status_code == 200:
        data = response.json()
        print(f"✓ Project name: {data.get('name')}")

        # Look for Zephyr-related fields
        print("\nLooking for Zephyr configuration...")
        for key, value in data.items():
            if 'zephyr' in key.lower() or 'test' in key.lower():
                print(f"  - {key}: {value}")

except Exception as e:
    print(f"✗ Error: {e}")

print()
print("=" * 70)
print("PROBE COMPLETE")
print("=" * 70)

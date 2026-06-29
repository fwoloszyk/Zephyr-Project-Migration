#!/usr/bin/env python3
"""
Zephyr Essentials Diagnostic Tool
Helps identify the correct API endpoints and data structure for your Zephyr setup.
"""

import requests
import json
from requests.auth import HTTPBasicAuth
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def diagnose_zephyr(jira_url, email, api_token, project_key):
    """Run diagnostics to understand the Zephyr setup."""

    auth = HTTPBasicAuth(email, api_token)
    session = requests.Session()
    session.auth = auth
    session.headers.update({
        'Accept': 'application/json',
        'Content-Type': 'application/json'
    })

    print("=" * 70)
    print("ZEPHYR ESSENTIALS DIAGNOSTIC TOOL")
    print("=" * 70)
    print()

    # Test 1: Check Jira API v3 connectivity
    print("TEST 1: Checking Jira API v3 connectivity (Jira Cloud)...")
    try:
        response = session.get(f'{jira_url}/rest/api/3/myself')
        if response.status_code == 200:
            user_data = response.json()
            print(f"✓ Connected as: {user_data.get('displayName')} ({user_data.get('emailAddress')})")
        else:
            print(f"✗ Connection failed: {response.status_code}")
    except Exception as e:
        print(f"✗ Error: {e}")
    print()

    # Test 2: Check project exists
    print(f"TEST 2: Checking project '{project_key}'...")
    try:
        response = session.get(f'{jira_url}/rest/api/3/project/{project_key}')
        if response.status_code == 200:
            project_data = response.json()
            print(f"✓ Project found: {project_data.get('name')}")
            print(f"  Issue Types in project:")
            for issue_type in project_data.get('issueTypes', []):
                print(f"    - {issue_type.get('name')} (ID: {issue_type.get('id')})")
        else:
            print(f"✗ Project not found: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"✗ Error: {e}")
    print()

    # Test 3: Try JQL search for Test issue type
    print("TEST 3: Searching for 'Test' issue type via JQL...")
    try:
        jql = f'project = {project_key} AND issuetype = Test'
        response = session.get(
            f'{jira_url}/rest/api/3/search/jql',
            params={'jql': jql, 'maxResults': 5}
        )
        if response.status_code == 200:
            data = response.json()
            total = data.get('total', 0)
            print(f"✓ Found {total} test cases using 'issuetype = Test'")
            if total > 0:
                print(f"  Sample test cases:")
                for issue in data.get('issues', [])[:3]:
                    print(f"    - {issue['key']}: {issue['fields']['summary']}")
        else:
            print(f"✗ Query failed: {response.status_code}")
            print(f"  Response: {response.text}")
    except Exception as e:
        print(f"✗ Error: {e}")
    print()

    # Test 4: Check Zephyr API endpoints
    print("TEST 4: Checking Zephyr API endpoints...")

    zephyr_endpoints = [
        '/rest/zephyr/latest/test',
        '/rest/zephyr/latest/testcase',
        '/rest/zephyr/latest/tests',
        '/rest/atm/1.0/testcase/search',  # Zephyr Scale
        '/rest/tests/1.0/test/search',     # Alternative
    ]

    for endpoint in zephyr_endpoints:
        try:
            url = f'{jira_url}{endpoint}'
            response = session.get(url, params={'projectKey': project_key})
            if response.status_code == 200:
                print(f"✓ Endpoint available: {endpoint}")
                try:
                    data = response.json()
                    print(f"  Response structure: {list(data.keys()) if isinstance(data, dict) else type(data).__name__}")
                except:
                    print(f"  Response is not JSON")
            elif response.status_code == 404:
                print(f"✗ Endpoint not found: {endpoint}")
            else:
                print(f"⚠ Endpoint {endpoint} returned: {response.status_code}")
        except Exception as e:
            print(f"✗ Error testing {endpoint}: {e}")
    print()

    # Test 5: Try generic JQL search
    print("TEST 5: Searching all issues in project (first 5)...")
    try:
        jql = f'project = {project_key}'
        response = session.get(
            f'{jira_url}/rest/api/3/search/jql',
            params={'jql': jql, 'maxResults': 5}
        )
        if response.status_code == 200:
            data = response.json()
            total = data.get('total', 0)
            print(f"✓ Found {total} total issues in project")
            print(f"  Issue types found:")
            issue_types = set()
            for issue in data.get('issues', []):
                issue_type = issue['fields']['issuetype']['name']
                issue_types.add(issue_type)
                print(f"    - {issue['key']}: {issue_type} - {issue['fields']['summary']}")
            print(f"\n  Unique issue types: {', '.join(sorted(issue_types))}")
        else:
            print(f"✗ Query failed: {response.status_code}")
    except Exception as e:
        print(f"✗ Error: {e}")
    print()

    print("=" * 70)
    print("DIAGNOSTIC COMPLETE")
    print("=" * 70)
    print("\nPlease share these results to help diagnose the issue.")


if __name__ == '__main__':
    # Load configuration
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)

        # Get credentials
        email = config.get('email')
        api_token = config.get('api_token')

        if not email or not api_token:
            print("Error: Missing email or api_token in config.json")
            sys.exit(1)

        diagnose_zephyr(
            jira_url=config['jira_url'],
            email=email,
            api_token=api_token,
            project_key=config['source_project']
        )
    except FileNotFoundError:
        print("Error: config.json not found")
    except Exception as e:
        print(f"Error: {e}")

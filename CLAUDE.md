# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python tool for migrating Jira test cases between projects using the Zephyr Essentials API. It consists of:
- Main migration script: [zephyr_test_case_migrator.py](zephyr_test_case_migrator.py)
- List and select tool: [list_and_select.py](list_and_select.py)
- Web interface: [select_tests.html](select_tests.html)

## Running the Application

### Setup and Configuration
```bash
# Install dependencies
pip install -r requirements.txt

# Create config from template
cp config.template.json config.json
# Edit config.json with Jira credentials and project keys
```

### Execution Options

**Two-Step Workflow (Recommended)**:
```bash
# Step 1: List and select test cases via web interface
python list_and_select.py

# Step 2: Migrate selected test cases
python zephyr_test_case_migrator.py
```

**Direct Migration**:
```bash
# Migrate all test cases (or filtered/specific ones from config.json)
python zephyr_test_case_migrator.py
```

## Architecture

### Two-Step Workflow

**List and Select Tool** ([list_and_select.py](list_and_select.py)):
1. Uses `ZephyrTestCaseMigrator` to fetch test cases from source project
2. Applies filters from config.json
3. Saves results to `test_cases_list.json`
4. Starts local HTTP server (port 8080)
5. Opens web interface in browser

**Web Interface** ([select_tests.html](select_tests.html)):
- Static HTML/CSS/JavaScript (no backend dependencies)
- Loads `test_cases_list.json` via fetch API
- Provides searchable table with checkboxes
- Exports selected keys to `selected_test_cases.json` (browser download)

**Migration Script** ([zephyr_test_case_migrator.py](zephyr_test_case_migrator.py)):
- Priority 1: Checks for `selected_test_cases.json` (from web tool)
- Priority 2: Falls back to `specific_test_cases` from config.json
- Priority 3: Uses filters from config.json
- Priority 4: Migrates all test cases

### Single-Class Design
The core migration logic is structured around the `ZephyrTestCaseMigrator` class in [zephyr_test_case_migrator.py](zephyr_test_case_migrator.py). This class:
- Manages dual authentication:
  - Jira API: HTTPBasicAuth (email + API token) - for future Jira operations
  - Zephyr API: Bearer token (JWT) - for test case operations
- Uses separate `requests.Session` objects for Jira and Zephyr APIs
- All test case operations use Zephyr API v2 directly

### API Integration Points

**Zephyr API v2** (all test case operations):
- Base URL: `https://prod-api.zephyr4jiracloud.com/v2`
- Authentication: Bearer token (JWT)
- `/testcases` - GET to retrieve test cases, POST to create
  - Query params: `projectKey`, `startAt`, `maxResults`
  - Pagination: Returns `values` array with `isLast` indicator
- `/testcases/{testCaseId}/teststeps` - GET to fetch test steps, POST to create
- 404 responses on test step GET are normal (indicates no steps exist)

**Jira REST API v3** (reserved for future use):
- `/rest/api/3/issue` - Can create standard Jira issues (not currently used)
- Authentication: HTTPBasicAuth (email + API token)

### Data Flow
1. Fetch test cases from source project (Zephyr API v2, paginated)
2. For each test case:
   - Retrieve test steps from Zephyr API v2
   - Create new test case in target project (Zephyr API v2)
   - Create test steps for new test case (Zephyr API v2)
3. Generate migration_map.json (old key → new key)

### Key Data Structures

**Zephyr Test Case** (from API v2):
- `id` - Zephyr test case ID (integer)
- `key` - Jira issue key (e.g., "AQA-T18476")
- `name` - Test case name/summary
- `objective` - Description (HTML format)
- `priority` - Priority object with name
- `labels` - Array of label strings
- `component` - Component object with name
- `customFields` - Custom field values

**Test Steps** (Zephyr API v2 format):
- `inline` object containing:
  - `description` - The action to perform
  - `testData` - Test data to use
  - `expectedResult` - Expected result

**Migration Map**: JSON file mapping source keys to target keys:
```json
{
  "SOURCE-123": "TARGET-456",
  "SOURCE-124": "TARGET-457"
}
```

## Configuration

**config.json** (created from config.template.json):
- NEVER commit this file - contains API credentials
- Required fields:
  - `jira_url` - Your Jira Cloud instance URL (e.g., "https://your-domain.atlassian.net")
  - `email` - Your Jira account email
  - `api_token` - Jira API token (from Atlassian account settings)
  - `zephyr_bearer_token` - Zephyr JWT bearer token (from Zephyr Essentials)
  - `source_project` - Source project key (e.g., "AQA")
  - `target_project` - Target project key (e.g., "CAD")
- Optional filtering:
  - `specific_test_cases` - Array of specific issue keys (e.g., `["PROJ-123", "PROJ-456"]`)
  - `filter_labels` - Array of labels to match (OR logic, case-insensitive)
  - `filter_components` - Array of components to match (OR logic, case-insensitive)
  - `filter_name_contains` - String for partial name matching (case-insensitive)
  - Filters can be combined: AND logic between filter types, OR logic within arrays

### Obtaining Credentials

**Jira API Token**: Generate from https://id.atlassian.com/manage-profile/security/api-tokens

**Zephyr Bearer Token**:
1. In Jira Cloud, open browser DevTools (F12)
2. Navigate to any Zephyr test case
3. Go to Network tab, find requests to `prod-api.zephyr4jiracloud.com`
4. Look for the `Authorization: Bearer` header
5. Copy the JWT token (starts with "eyJ...")

## Output Files

**List and Select Tool**:
- `test_cases_list.json` - Full list of fetched test cases with metadata

**Web Interface**:
- `selected_test_cases.json` - User-selected test case keys (browser download)

**Migration Script**:
- `migration_{timestamp}.log` - Detailed execution log
- `migration_map.json` - Key mapping (source key → target key)

## Migration Behavior

### What's Migrated
- Test case name (summary)
- Objective (description in HTML format)
- Test steps with description, test data, and expected results
- Labels, priority, components
- Custom fields (if present and compatible)

### What's NOT Migrated
- Test execution history
- Attachments
- Issue links
- Comments and activity

## Development Considerations

### Error Handling
- API errors log response text for debugging
- Test step fetch failures don't stop migration (logged as warnings)
- Custom field copy failures are logged at debug level (expected for incompatible fields)

### Rate Limiting
- No built-in retry logic for rate limits
- Large migrations should be batched manually via `specific_test_cases`

### Zephyr Essentials vs Scale
This script is for **Zephyr Essentials** (free version). Zephyr Scale uses different API endpoints and data structures.

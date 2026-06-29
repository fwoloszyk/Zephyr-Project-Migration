# Zephyr Essentials Test Case Migrator

A Python tool to migrate test cases between Jira projects using Zephyr Essentials for Jira Cloud.

> **Quick Start:** See [QUICK_START.md](QUICK_START.md) for a condensed setup and usage guide.

## Features

- Migrates test cases from one Jira project to another
- Preserves test steps and expected results
- Maintains custom fields and labels
- Maintains components and priority
- Detailed logging for tracking migration progress
- Outputs a migration map (old key → new key) for reference

## Prerequisites

- Python 3.7 or higher
- Jira Cloud instance with Zephyr Essentials installed
- Jira API access (email + API token)
- Appropriate permissions in both source and target projects

## Setup

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Your Jira API Token

1. Log in to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click **Create API token**
3. Give it a descriptive name (e.g., "Zephyr Migration")
4. Copy the token (you won't be able to see it again!)

### 3. Configure the Migration

1. Copy the configuration template:
   ```bash
   cp config.template.json config.json
   ```

2. Edit `config.json` with your details:
   ```json
   {
     "jira_url": "https://your-domain.atlassian.net",
     "email": "your-email@example.com",
     "api_token": "your-jira-api-token-here",
     "source_project": "SOURCE",
     "target_project": "TARGET",
     "specific_test_cases": []
   }
   ```

   - **jira_url**: Your Jira Cloud URL
   - **email**: Your Jira account email
   - **api_token**: The API token from step 2
   - **source_project**: Source project key (e.g., "PROJ1")
   - **target_project**: Target project key (e.g., "PROJ2")
   - **specific_test_cases**: Leave empty `[]` to migrate all test cases, or specify keys like `["PROJ1-123", "PROJ1-456"]`

**IMPORTANT**: Never commit `config.json` to version control! It contains sensitive credentials.

## Usage

### Option 1: List, Select, and Migrate (Recommended)

The best way to migrate is to first preview and select which test cases you want to migrate:

**Step 1: List and Preview Test Cases**

Windows:
```bash
1_list_and_select.bat
```

Linux/Mac:
```bash
chmod +x 1_list_and_select.sh
./1_list_and_select.sh
```

Or run directly:
```bash
python list_and_select.py
```

This will:
- Fetch all test cases from your source project
- Apply any filters from `config.json`
- Save results to `test_cases_list.json`
- Open a web interface in your browser

**Step 2: Select Test Cases in Web Interface**

The web interface allows you to:
- View all matching test cases in a searchable table
- Filter by key, summary, labels, or components
- Select/deselect individual test cases or use "Select All"
- Click "Save Selection" to download `selected_test_cases.json`

**Important:** Move the downloaded `selected_test_cases.json` file from your Downloads folder to the project directory (same location as `config.json` and the Python scripts).

**Step 3: Run Migration**

Windows:
```bash
2_migrate.bat
```

Linux/Mac:
```bash
chmod +x 2_migrate.sh
./2_migrate.sh
```

Or run directly:
```bash
python zephyr_test_case_migrator.py
```

The script will automatically use `selected_test_cases.json` if it exists.

### Option 2: Migrate All Test Cases

To migrate all test cases from the source project without previewing:

```bash
python zephyr_test_case_migrator.py
```

### Migrate Specific Test Cases

Edit `config.json` and add specific test case keys:

```json
{
  ...
  "specific_test_cases": ["PROJ1-123", "PROJ1-456", "PROJ1-789"]
}
```

Then run:

```bash
python zephyr_test_case_migrator.py
```

### Filter Test Cases by Labels, Components, or Name

You can filter test cases using multiple criteria. All filters can be combined and use AND logic between filter types:

**Filter by Labels** (matches test cases with ANY of the specified labels):
```json
{
  ...
  "filter_labels": ["automation", "regression", "smoke-test"]
}
```

**Filter by Components** (matches test cases with ANY of the specified components):
```json
{
  ...
  "filter_components": ["Login", "Dashboard", "Reports"]
}
```

**Filter by Name** (case-insensitive partial match in test case summary):
```json
{
  ...
  "filter_name_contains": "login flow"
}
```

**Combine Multiple Filters** (AND logic between types, OR within arrays):
```json
{
  ...
  "filter_labels": ["automation"],
  "filter_components": ["Login", "Dashboard"],
  "filter_name_contains": "user"
}
```
This will migrate test cases that:
- Have the "automation" label AND
- Belong to either "Login" OR "Dashboard" component AND
- Contain "user" in their name

Then run:

```bash
python zephyr_test_case_migrator.py
```

## Output

The script generates:

1. **Console output**: Real-time progress and status updates
2. **Log file**: Detailed log saved as `migration_YYYYMMDD_HHMMSS.log`
3. **Migration map**: JSON file (`migration_map.json`) mapping old keys to new keys:
   ```json
   {
     "SOURCE-123": "TARGET-456",
     "SOURCE-124": "TARGET-457"
   }
   ```

## What Gets Migrated?

### ✅ Included
- Test case summary
- Description
- Test steps (step, test data, expected result)
- Labels
- Priority
- Components
- Custom fields (where compatible)

### ❌ Not Included
- Test execution history (past test runs)
- Attachments (may need manual migration)
- Links to other issues (will need to be recreated)
- Comments and activity history

## Troubleshooting

### "No test cases found to migrate"
- Verify the source project key is correct
- Check that the project contains issues with issue type "Test"
- Ensure you have permission to view test cases in the source project

### "Error creating test case"
- Check that you have permission to create issues in the target project
- Verify the target project has the "Test" issue type enabled
- Some custom fields may not be compatible between projects

### "Could not fetch test steps"
- This may indicate the test case has no steps, which is normal
- Zephyr Essentials API endpoints may vary by version

### Authentication Errors
- Verify your API token is correct and hasn't expired
- Ensure your email is correct
- Check that your account has API access enabled

### Rate Limiting
- Jira Cloud has rate limits on API calls
- The script includes basic error handling but may need retries for large migrations
- Consider running migrations in smaller batches

## Zephyr Essentials vs Zephyr Scale

This script is designed for **Zephyr Essentials** (the free version). If you're using **Zephyr Scale** (paid version), the API endpoints may differ.

Key differences:
- Zephyr Scale has more robust API documentation
- Different test step endpoints and data structures
- Additional features like test cycles and folders

## Security Best Practices

1. Never commit `config.json` to version control
2. Use API tokens instead of passwords
3. Rotate API tokens regularly
4. Limit API token permissions if possible
5. Delete tokens when no longer needed

## Limitations

- Large migrations (500+ test cases) may take time
- Some custom fields may not transfer between projects
- Execution history cannot be migrated
- Attachments require manual migration or additional API calls

## Support

For issues or questions:
1. Check the log file for detailed error messages
2. Verify your configuration and permissions
3. Test with a small subset of test cases first

## Example Workflow

### Recommended: Using List and Select Tool

```bash
# 1. Set up configuration
cp config.template.json config.json
# Edit config.json with your credentials and filters

# 2. List and preview test cases
python list_and_select.py
# Opens web browser automatically

# 3. Select test cases in web interface
# Use search, filters, and checkboxes to select desired test cases
# Click "Save Selection" to download selected_test_cases.json
# Move the downloaded file to your project directory

# 4. Run migration with selected test cases
python zephyr_test_case_migrator.py

# 5. Review the results
cat migration_map.json
cat migration_*.log
```

### Alternative: Direct Migration

```bash
# 1. Set up configuration
cp config.template.json config.json
# Edit config.json with your credentials

# 2. Test with a single test case first
# Edit config.json to include one test case in specific_test_cases
python zephyr_test_case_migrator.py

# 3. Review the results
cat migration_map.json
cat migration_*.log

# 4. Run full migration
# Clear specific_test_cases in config.json
python zephyr_test_case_migrator.py
```

## License

This tool is provided as-is for use with Jira Cloud and Zephyr Essentials.

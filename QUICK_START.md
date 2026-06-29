# Quick Start Guide

## Initial Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure credentials**
   ```bash
   cp config.template.json config.json
   ```

   Edit `config.json`:
   - Add your Jira API token (get from https://id.atlassian.com/manage-profile/security/api-tokens)
   - Set source and target projects
   - Optionally add filters (labels, components, name)

## Workflow

### Step 1: Preview Test Cases
```bash
python list_and_select.py
```
- Opens browser automatically
- Shows all test cases matching your filters
- Use search to find specific tests

### Step 2: Select Test Cases
- Check the test cases you want to migrate
- Click **"Save Selection"** button
- Move downloaded `selected_test_cases.json` to project directory

### Step 3: Migrate
```bash
python zephyr_test_case_migrator.py
```
- Migrates your selected test cases
- Creates `migration_map.json` with old → new key mapping
- Saves detailed log

## Example Filters in config.json

**Migrate only automation tests:**
```json
{
  "filter_labels": ["automation"]
}
```

**Migrate specific components:**
```json
{
  "filter_components": ["Login", "Dashboard"]
}
```

**Migrate tests with "user" in name:**
```json
{
  "filter_name_contains": "user"
}
```

**Combine filters (AND logic between types):**
```json
{
  "filter_labels": ["automation"],
  "filter_components": ["Login"],
  "filter_name_contains": "user"
}
```

## Tips

- Test with 1-2 test cases first before running large migrations
- Keep the log files for troubleshooting
- `migration_map.json` maps old keys to new keys for reference
- Filters are case-insensitive
- Within arrays (labels/components): OR logic
- Between filter types: AND logic

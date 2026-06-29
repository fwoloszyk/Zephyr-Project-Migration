#!/usr/bin/env python3
"""
Zephyr Essentials Test Case Migration Script
Moves test cases from one Jira project to another, preserving test steps,
expected results, custom fields, and labels.
"""

import requests
import json
import sys
from typing import List, Dict, Optional
from requests.auth import HTTPBasicAuth
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'migration_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ZephyrTestCaseMigrator:
    """Handles migration of test cases between Jira projects using Zephyr Essentials."""

    def __init__(self, jira_url: str, email: str, api_token: str, zephyr_bearer_token: str):
        """
        Initialize the migrator with Jira Cloud and Zephyr credentials.

        Args:
            jira_url: Your Jira Cloud instance URL (e.g., https://your-domain.atlassian.net)
            email: Your Jira account email
            api_token: Your Jira API token
            zephyr_bearer_token: Your Zephyr API bearer token (JWT)
        """
        self.jira_url = jira_url.rstrip('/')
        self.zephyr_api_url = 'https://prod-api.zephyr4jiracloud.com/v2'

        # Jira API session (for creating issues)
        self.auth = HTTPBasicAuth(email, api_token)
        self.jira_session = requests.Session()
        self.jira_session.auth = self.auth
        self.jira_session.headers.update({
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })

        # Zephyr API session (for test cases and steps)
        self.zephyr_session = requests.Session()
        self.zephyr_session.headers.update({
            'Authorization': f'Bearer {zephyr_bearer_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })

        # Keep reference for backward compatibility
        self.session = self.jira_session

    def get_test_cases(self, project_key: str, max_fetch_limit: int = 0) -> List[Dict]:
        """
        Retrieve all test cases from a project using Zephyr API v2.

        Args:
            project_key: The Jira project key (e.g., 'PROJ')
            max_fetch_limit: Maximum number of test cases to fetch (0 = no limit)

        Returns:
            List of test case issues
        """
        logger.info(f"Fetching test cases from project: {project_key}")
        if max_fetch_limit > 0:
            logger.info(f"Fetch limit set to: {max_fetch_limit}")

        all_test_cases = []
        start_at = 0
        max_results = 50

        while True:
            url = f'{self.zephyr_api_url}/testcases'
            params = {
                'projectKey': project_key,
                'startAt': start_at,
                'maxResults': max_results
            }

            try:
                response = self.zephyr_session.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                test_cases = data.get('values', [])
                all_test_cases.extend(test_cases)

                total = data.get('total', 0)
                is_last = data.get('isLast', True)

                logger.info(f"Retrieved {len(all_test_cases)} of {total} test cases")

                # Check if we've reached the fetch limit
                if max_fetch_limit > 0 and len(all_test_cases) >= max_fetch_limit:
                    logger.info(f"Reached fetch limit of {max_fetch_limit}, stopping")
                    all_test_cases = all_test_cases[:max_fetch_limit]
                    break

                if is_last or len(all_test_cases) >= total:
                    break

                start_at += max_results

            except requests.exceptions.RequestException as e:
                logger.error(f"Error fetching test cases: {e}")
                if hasattr(e, 'response') and hasattr(e.response, 'text'):
                    logger.error(f"Response: {e.response.text}")
                raise

        logger.info(f"Successfully retrieved {len(all_test_cases)} test cases")
        return all_test_cases

    def get_test_steps(self, test_case_id: int, test_case_key: str) -> List[Dict]:
        """
        Retrieve test steps for a specific test case using Zephyr API v2.

        Args:
            test_case_id: The test case ID from Zephyr
            test_case_key: The test case issue key (e.g., 'PROJ-123') for logging

        Returns:
            List of test steps
        """
        logger.debug(f"Fetching test steps for: {test_case_key} (ID: {test_case_id})")

        url = f'{self.zephyr_api_url}/testcases/{test_case_id}/teststeps'

        try:
            response = self.zephyr_session.get(url)

            # If 404, test case might not have steps
            if response.status_code == 404:
                logger.debug(f"No test steps found for {test_case_key}")
                return []

            response.raise_for_status()
            data = response.json()

            # Zephyr API v2 returns steps in 'values' array
            steps = data.get('values', [])

            logger.debug(f"Retrieved {len(steps)} test steps for {test_case_key}")
            return steps

        except requests.exceptions.RequestException as e:
            logger.warning(f"Could not fetch test steps for {test_case_key}: {e}")
            return []

    def create_test_case(self, target_project_key: str, source_test_case: Dict,
                        test_steps: Optional[List[Dict]] = None) -> Optional[Dict]:
        """
        Create a new test case in the target project using Zephyr API v2.

        Args:
            target_project_key: The target project key
            source_test_case: The source test case data from Zephyr API
            test_steps: List of test steps to create

        Returns:
            The new test case data (with 'key' and 'id') if successful, None otherwise
        """
        source_key = source_test_case.get('key')
        source_name = source_test_case.get('name', '')

        logger.info(f"Creating test case from {source_key} in project {target_project_key}")

        # Build the test case creation payload for Zephyr API v2
        new_test_case_data = {
            'projectKey': target_project_key,
            'name': source_name,
        }

        # Add objective/description if present
        if source_test_case.get('objective'):
            new_test_case_data['objective'] = source_test_case['objective']

        # Add labels if present
        if source_test_case.get('labels'):
            new_test_case_data['labels'] = source_test_case['labels']

        # Add priority if present
        if source_test_case.get('priority'):
            new_test_case_data['priority'] = source_test_case['priority']

        # Try to add custom fields, but don't fail if they're not compatible
        # First attempt with custom fields
        if source_test_case.get('customFields'):
            new_test_case_data['customFields'] = source_test_case['customFields']

        # Create the test case via Zephyr API
        url = f'{self.zephyr_api_url}/testcases'

        try:
            response = self.zephyr_session.post(url, json=new_test_case_data)
            response.raise_for_status()
            result = response.json()
            new_key = result.get('key')
            new_id = result.get('id')

            logger.info(f"Successfully created test case: {new_key}")

            # Create test steps if provided
            if test_steps and new_id:
                self._create_test_steps(new_id, new_key, test_steps)

            return result

        except requests.exceptions.RequestException as e:
            # Check if custom fields caused the error by looking at response text
            error_response = ""
            if hasattr(e, 'response') and hasattr(e.response, 'text'):
                error_response = e.response.text

            # If custom fields caused the error, retry without them
            if 'customFields' in new_test_case_data and 'custom field' in error_response.lower():
                logger.warning(f"Custom fields not compatible, retrying without them for {source_key}")
                new_test_case_data_no_custom = new_test_case_data.copy()
                del new_test_case_data_no_custom['customFields']

                try:
                    response = self.zephyr_session.post(url, json=new_test_case_data_no_custom)
                    response.raise_for_status()
                    result = response.json()
                    new_key = result.get('key')
                    new_id = result.get('id')

                    logger.info(f"Successfully created test case without custom fields: {new_key}")

                    # Create test steps if provided
                    if test_steps and new_id:
                        self._create_test_steps(new_id, new_key, test_steps)

                    return result
                except requests.exceptions.RequestException as retry_error:
                    logger.error(f"Error creating test case from {source_key} (even without custom fields): {retry_error}")
                    if hasattr(retry_error, 'response') and hasattr(retry_error.response, 'text'):
                        logger.error(f"Response: {retry_error.response.text}")
                    return None
            else:
                logger.error(f"Error creating test case from {source_key}: {e}")
                if error_response:
                    logger.error(f"Response: {error_response}")
                return None

    def _create_test_steps(self, test_case_id: int, test_case_key: str, test_steps: List[Dict]) -> bool:
        """
        Create test steps for a test case using Zephyr API v2.

        Args:
            test_case_id: The test case ID in Zephyr
            test_case_key: The test case issue key for logging
            test_steps: List of test steps to create

        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Creating {len(test_steps)} test steps for {test_case_key}")

        url = f'{self.zephyr_api_url}/testcases/{test_case_id}/teststeps'

        for idx, step in enumerate(test_steps, 1):
            step_data = {
                'inline': {
                    'description': step.get('description', step.get('step', '')),
                    'testData': step.get('testData', step.get('data', '')),
                    'expectedResult': step.get('expectedResult', step.get('result', ''))
                }
            }

            try:
                response = self.zephyr_session.post(url, json=step_data)
                response.raise_for_status()
                logger.debug(f"Created test step {idx} for {test_case_key}")

            except requests.exceptions.RequestException as e:
                logger.warning(f"Could not create test step {idx} for {test_case_key}: {e}")
                if hasattr(e, 'response') and hasattr(e.response, 'text'):
                    logger.debug(f"Response: {e.response.text}")
                return False

        logger.info(f"Successfully created all test steps for {test_case_key}")
        return True

    def _migrate_description(self, description: Optional[Dict]) -> Dict:
        """
        Migrate description field handling ADF format.

        Args:
            description: The description field (can be ADF format or string)

        Returns:
            Formatted description for new issue
        """
        if not description:
            return {
                'type': 'doc',
                'version': 1,
                'content': []
            }

        # If already in ADF format, return as-is
        if isinstance(description, dict) and description.get('type') == 'doc':
            return description

        # If string, convert to ADF format
        if isinstance(description, str):
            return {
                'type': 'doc',
                'version': 1,
                'content': [
                    {
                        'type': 'paragraph',
                        'content': [
                            {
                                'type': 'text',
                                'text': description
                            }
                        ]
                    }
                ]
            }

        return description

    def get_test_case_by_key(self, test_case_key: str) -> Optional[Dict]:
        """
        Retrieve a single test case by its key using Zephyr API v2.

        Args:
            test_case_key: The test case key (e.g., 'AQA-T123')

        Returns:
            Test case data if found, None otherwise
        """
        logger.debug(f"Fetching test case: {test_case_key}")

        url = f'{self.zephyr_api_url}/testcases/{test_case_key}'

        try:
            response = self.zephyr_session.get(url)

            if response.status_code == 404:
                logger.warning(f"Test case {test_case_key} not found")
                return None

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching test case {test_case_key}: {e}")
            return None

    def get_component_name(self, component_id: int) -> Optional[str]:
        """
        Retrieve component name by ID from Jira API.

        Args:
            component_id: The component ID

        Returns:
            Component name if found, None otherwise
        """
        logger.debug(f"Fetching component name for ID: {component_id}")

        url = f'{self.jira_url}/rest/api/3/component/{component_id}'

        try:
            response = self.jira_session.get(url)

            if response.status_code == 404:
                logger.warning(f"Component {component_id} not found")
                return None

            response.raise_for_status()
            data = response.json()
            return data.get('name')

        except requests.exceptions.RequestException as e:
            logger.warning(f"Error fetching component {component_id}: {e}")
            return None

    def migrate_test_cases(self, source_project: str, target_project: str,
                          test_case_keys: Optional[List[str]] = None,
                          filter_labels: Optional[List[str]] = None,
                          filter_components: Optional[List[str]] = None,
                          filter_name_contains: Optional[str] = None) -> Dict[str, str]:
        """
        Migrate test cases from source to target project.

        Args:
            source_project: Source project key
            target_project: Target project key
            test_case_keys: Optional list of specific test case keys to migrate.
                          If None, all test cases will be migrated.
            filter_labels: Optional list of labels to filter by (OR logic)
            filter_components: Optional list of components to filter by (OR logic)
            filter_name_contains: Optional string to filter by name (case-insensitive partial match)

        Returns:
            Dictionary mapping old keys to new keys
        """
        logger.info(f"Starting migration from {source_project} to {target_project}")

        # If specific keys provided, fetch only those test cases directly
        if test_case_keys:
            logger.info(f"Fetching {len(test_case_keys)} specific test cases by key (not fetching all 25k+)")
            test_cases = []
            for key in test_case_keys:
                tc = self.get_test_case_by_key(key)
                if tc:
                    test_cases.append(tc)
                else:
                    logger.warning(f"Skipping {key} - not found")
            logger.info(f"Successfully fetched {len(test_cases)} of {len(test_case_keys)} requested test cases")
        else:
            # Get all test cases from source project (no fetch limit during migration)
            all_test_cases = self.get_test_cases(source_project)
            test_cases = all_test_cases

        # Apply label filter (OR logic - match any label)
        if filter_labels:
            filter_labels_lower = [label.lower() for label in filter_labels]
            test_cases = [
                tc for tc in test_cases
                if any(label.lower() in filter_labels_lower
                      for label in tc.get('labels', []))
            ]
            logger.info(f"Filtered to {len(test_cases)} test cases matching labels: {filter_labels}")

        # Apply component filter (OR logic - match any component)
        if filter_components:
            filter_components_lower = [comp.lower() for comp in filter_components]
            test_cases = [
                tc for tc in test_cases
                if tc.get('component') and any(comp.lower() in filter_components_lower
                      for comp in (tc.get('component', {}).get('name', '') or '').lower().split(','))
            ]
            logger.info(f"Filtered to {len(test_cases)} test cases matching components: {filter_components}")

        # Apply name filter (case-insensitive partial match)
        if filter_name_contains:
            filter_name_lower = filter_name_contains.lower()
            test_cases = [
                tc for tc in test_cases
                if filter_name_lower in tc.get('name', '').lower()
            ]
            logger.info(f"Filtered to {len(test_cases)} test cases with name containing: '{filter_name_contains}'")

        if not test_cases:
            logger.warning("No test cases found to migrate after applying filters")
            return {}

        migration_map = {}
        success_count = 0
        fail_count = 0

        for idx, test_case in enumerate(test_cases, 1):
            source_key = test_case['key']
            source_id = test_case['id']
            logger.info(f"\n[{idx}/{len(test_cases)}] Processing {source_key}")

            # Get test steps
            test_steps = self.get_test_steps(source_id, source_key)

            # Create in target project
            new_test_case = self.create_test_case(target_project, test_case, test_steps)

            if new_test_case:
                new_key = new_test_case.get('key')
                migration_map[source_key] = new_key
                success_count += 1
                logger.info(f"Migrated {source_key} -> {new_key}")
            else:
                fail_count += 1
                logger.error(f"Failed to migrate {source_key}")

        logger.info(f"\n=== Migration Summary ===")
        logger.info(f"Total: {len(test_cases)}")
        logger.info(f"Success: {success_count}")
        logger.info(f"Failed: {fail_count}")
        logger.info(f"Migration map saved to migration_map.json")

        # Save migration map
        with open('migration_map.json', 'w') as f:
            json.dump(migration_map, f, indent=2)

        return migration_map


def main():
    """Main execution function."""

    # Load configuration
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        logger.error("Config file 'config.json' not found. Please create it from config.template.json")
        sys.exit(1)
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing config.json: {e}")
        sys.exit(1)

    # Validate required config
    required_fields = ['jira_url', 'email', 'api_token', 'zephyr_bearer_token', 'source_project', 'target_project']
    missing = [field for field in required_fields if not config.get(field)]
    if missing:
        logger.error(f"Missing required config fields: {', '.join(missing)}")
        sys.exit(1)

    # Initialize migrator
    migrator = ZephyrTestCaseMigrator(
        jira_url=config['jira_url'],
        email=config['email'],
        api_token=config['api_token'],
        zephyr_bearer_token=config['zephyr_bearer_token']
    )

    # Check if selected_test_cases.json exists (from web selection tool)
    specific_keys = []
    try:
        with open('selected_test_cases.json', 'r') as f:
            selection_data = json.load(f)
            specific_keys = selection_data.get('selected_test_cases', [])
            logger.info(f"Loaded {len(specific_keys)} test cases from selected_test_cases.json")
    except FileNotFoundError:
        # Fall back to config.json
        specific_keys = config.get('specific_test_cases', [])

    # Get filter options (only used if no specific keys provided)
    filter_labels = config.get('filter_labels', [])
    filter_components = config.get('filter_components', [])
    filter_name_contains = config.get('filter_name_contains', '')

    # Run migration
    try:
        migration_map = migrator.migrate_test_cases(
            source_project=config['source_project'],
            target_project=config['target_project'],
            test_case_keys=specific_keys if specific_keys else None,
            filter_labels=filter_labels if filter_labels else None,
            filter_components=filter_components if filter_components else None,
            filter_name_contains=filter_name_contains if filter_name_contains else None
        )

        logger.info("\nMigration completed successfully!")

    except Exception as e:
        logger.error(f"Migration failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

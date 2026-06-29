#!/usr/bin/env python3
"""
Zephyr Test Case List and Selection Tool
Lists test cases based on filters and launches a web interface for selection.
"""

import json
import sys
import webbrowser
import http.server
import socketserver
import threading
import os
import argparse
from pathlib import Path
from zephyr_test_case_migrator import ZephyrTestCaseMigrator
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def list_test_cases(config):
    """List test cases based on config filters and save to JSON."""

    # Initialize migrator
    migrator = ZephyrTestCaseMigrator(
        jira_url=config['jira_url'],
        email=config['email'],
        api_token=config['api_token'],
        zephyr_bearer_token=config['zephyr_bearer_token']
    )

    logger.info(f"Fetching test cases from project: {config['source_project']}")

    # Get test cases (with optional fetch limit)
    max_fetch_limit = config.get('max_fetch_limit', 0)
    all_test_cases = migrator.get_test_cases(config['source_project'], max_fetch_limit=max_fetch_limit)
    test_cases = all_test_cases

    # Fetch component names for all unique component IDs
    component_cache = {}
    unique_component_ids = set()
    for tc in all_test_cases:
        if tc.get('component') and tc['component'].get('id'):
            unique_component_ids.add(tc['component']['id'])

    if unique_component_ids:
        logger.info(f"Fetching names for {len(unique_component_ids)} unique components")
        for comp_id in unique_component_ids:
            comp_name = migrator.get_component_name(comp_id)
            if comp_name:
                component_cache[comp_id] = comp_name

    # Apply filters
    filter_labels = config.get('filter_labels', [])
    filter_components = config.get('filter_components', [])
    filter_name_contains = config.get('filter_name_contains', '')

    # Apply label filter
    if filter_labels:
        filter_labels_lower = [label.lower() for label in filter_labels]
        test_cases = [
            tc for tc in test_cases
            if any(label.lower() in filter_labels_lower
                  for label in tc.get('labels', []))
        ]
        logger.info(f"Filtered to {len(test_cases)} test cases matching labels: {filter_labels}")

    # Apply component filter
    if filter_components:
        filter_components_lower = [comp.lower() for comp in filter_components]
        filtered = []
        for tc in test_cases:
            if tc.get('component') and tc['component'].get('id'):
                comp_id = tc['component']['id']
                if comp_id in component_cache:
                    comp_name = component_cache[comp_id].lower()
                    if any(filter_comp in comp_name for filter_comp in filter_components_lower):
                        filtered.append(tc)
        test_cases = filtered
        logger.info(f"Filtered to {len(test_cases)} test cases matching components: {filter_components}")

    # Apply name filter
    if filter_name_contains:
        filter_name_lower = filter_name_contains.lower()
        test_cases = [
            tc for tc in test_cases
            if filter_name_lower in tc.get('name', '').lower()
        ]
        logger.info(f"Filtered to {len(test_cases)} test cases with name containing: '{filter_name_contains}'")

    if not test_cases:
        logger.warning("No test cases found matching the filters")
        return []

    # Extract relevant information for display
    test_case_list = []
    for tc in test_cases:
        # Get component name from cache
        component_names = []
        if tc.get('component') and tc['component'].get('id'):
            comp_id = tc['component']['id']
            if comp_id in component_cache:
                component_names = [component_cache[comp_id]]

        test_case_list.append({
            'key': tc.get('key'),
            'summary': tc.get('name', ''),
            'status': tc.get('status', {}).get('name', '') if tc.get('status') else '',
            'priority': tc.get('priority', {}).get('name', '') if tc.get('priority') else '',
            'labels': tc.get('labels', []),
            'components': component_names,
            'url': f"{config['jira_url']}/browse/{tc.get('key')}"
        })

    # Save to JSON file
    output_file = 'test_cases_list.json'
    with open(output_file, 'w') as f:
        json.dump({
            'source_project': config['source_project'],
            'target_project': config['target_project'],
            'total_count': len(test_case_list),
            'test_cases': test_case_list
        }, f, indent=2)

    logger.info(f"Saved {len(test_case_list)} test cases to {output_file}")
    return test_case_list


class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom handler to serve files from the current directory."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.getcwd(), **kwargs)

    def log_message(self, format, *args):
        """Suppress server log messages."""
        pass

    def do_POST(self):
        """Handle POST requests for saving selection and triggering migration."""
        if self.path == '/api/save_selection':
            self._handle_save_selection()
        elif self.path == '/api/migrate':
            self._handle_migrate()
        else:
            self.send_error(404, "Not found")

    def _handle_save_selection(self):
        """Save the test case selection to JSON file."""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            selection_data = json.loads(post_data.decode('utf-8'))

            # Save to selected_test_cases.json
            with open('selected_test_cases.json', 'w') as f:
                json.dump(selection_data, f, indent=2)

            logger.info(f"Saved {len(selection_data.get('selected_test_cases', []))} test cases to selected_test_cases.json")

            # Send success response
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'success': True, 'message': 'Selection saved'}).encode())

        except Exception as e:
            logger.error(f"Error saving selection: {e}")
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'success': False, 'error': str(e)}).encode())

    def _handle_migrate(self):
        """Trigger the migration process."""
        try:
            # Load config
            with open('config.json', 'r') as f:
                config = json.load(f)

            # Load selected test cases
            with open('selected_test_cases.json', 'r') as f:
                selection_data = json.load(f)

            selected_keys = selection_data.get('selected_test_cases', [])
            target_project = selection_data.get('target_project', config.get('target_project'))

            if not selected_keys:
                raise ValueError("No test cases selected")

            logger.info(f"Starting migration of {len(selected_keys)} test cases to {target_project}")

            # Initialize migrator
            migrator = ZephyrTestCaseMigrator(
                jira_url=config['jira_url'],
                email=config['email'],
                api_token=config['api_token'],
                zephyr_bearer_token=config['zephyr_bearer_token']
            )

            # Run migration
            migration_map = migrator.migrate_test_cases(
                source_project=config['source_project'],
                target_project=target_project,
                test_case_keys=selected_keys
            )

            # Send success response
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            response_data = {
                'success': True,
                'message': f'Successfully migrated {len(migration_map)} test cases',
                'migration_map': migration_map
            }
            self.wfile.write(json.dumps(response_data).encode())

        except Exception as e:
            logger.error(f"Error during migration: {e}", exc_info=True)
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'success': False, 'error': str(e)}).encode())

    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()


def find_available_port(start_port=8080, max_attempts=10):
    """Find an available port starting from start_port."""
    import socket

    for port in range(start_port, start_port + max_attempts):
        try:
            # Try to bind to the port
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', port))
                return port
        except OSError:
            continue

    raise OSError(f"Could not find an available port in range {start_port}-{start_port + max_attempts}")


def start_web_server(port):
    """Start a simple web server to serve the HTML interface."""
    handler = CustomHTTPRequestHandler

    with socketserver.TCPServer(("", port), handler) as httpd:
        logger.info(f"Web server running on http://localhost:{port}")
        httpd.serve_forever()


def main():
    """Main execution function."""

    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description='List and select Zephyr test cases for migration',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python list_and_select.py                # Interactive: prompt to use cache if available
  python list_and_select.py --use-cache    # Always use cached data (no prompt)
  python list_and_select.py --refresh      # Always fetch fresh data (no prompt)
        """
    )
    parser.add_argument('--use-cache', action='store_true',
                        help='Use cached test case list without prompting')
    parser.add_argument('--refresh', action='store_true',
                        help='Fetch fresh test case data, ignore cache')
    args = parser.parse_args()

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

    try:
        # Check if cached test_cases_list.json exists
        cache_file = 'test_cases_list.json'
        use_cache = False

        if args.refresh:
            logger.info("Refresh flag set - fetching fresh data")
            use_cache = False
        elif os.path.exists(cache_file):
            # Get file modification time
            import datetime
            mtime = os.path.getmtime(cache_file)
            mod_date = datetime.datetime.fromtimestamp(mtime)

            # Load cached data to show info
            try:
                with open(cache_file, 'r') as f:
                    cached_data = json.load(f)
                    cached_count = cached_data.get('total_count', 0)
                    cached_project = cached_data.get('source_project', 'unknown')

                logger.info(f"\nFound cached test case list:")
                logger.info(f"  File: {cache_file}")
                logger.info(f"  Project: {cached_project}")
                logger.info(f"  Test cases: {cached_count}")
                logger.info(f"  Last updated: {mod_date.strftime('%Y-%m-%d %H:%M:%S')}")

                # Check if project matches
                if cached_project == config['source_project']:
                    if args.use_cache:
                        logger.info("Use-cache flag set - using cached data")
                        use_cache = True
                    else:
                        response = input("\nUse cached data? (y/n, default=y): ").strip().lower()
                        use_cache = response in ('', 'y', 'yes')
                else:
                    logger.warning(f"Cached project '{cached_project}' doesn't match config project '{config['source_project']}'")
                    logger.info("Will re-fetch test cases")

            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"Could not read cached file: {e}")
                logger.info("Will re-fetch test cases")

        if use_cache:
            logger.info("Using cached test case list")
            test_cases = cached_data.get('test_cases', [])
        else:
            # List test cases
            test_cases = list_test_cases(config)

        if not test_cases:
            logger.info("No test cases to display")
            return

        logger.info(f"\nFound {len(test_cases)} test cases")
        logger.info("Opening web interface for selection...")

        # Find an available port
        port = find_available_port()
        logger.info(f"Using port {port}")

        # Start web server in background thread
        server_thread = threading.Thread(target=start_web_server, args=(port,), daemon=True)
        server_thread.start()

        # Give server a moment to start
        import time
        time.sleep(0.5)

        # Open browser
        url = f'http://localhost:{port}/select_tests.html'
        webbrowser.open(url)

        logger.info(f"\nWeb interface is running at {url}")
        logger.info("Select your test cases and click 'Save Selection'")
        logger.info("Press Ctrl+C to stop the server when done")

        # Keep the server running
        try:
            server_thread.join()
        except KeyboardInterrupt:
            logger.info("\nServer stopped")

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

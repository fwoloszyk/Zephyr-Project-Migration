#!/bin/bash

echo "==================================="
echo "Zephyr Test Case Migration"
echo "==================================="
echo ""
echo "Make sure you have moved selected_test_cases.json to this directory!"
echo ""
read -p "Press Enter to continue..."
echo ""
echo "Starting migration..."
echo ""

python3 zephyr_test_case_migrator.py

echo ""
echo "==================================="
echo "Migration Complete!"
echo "Check migration_map.json and the log file for results."
echo "==================================="

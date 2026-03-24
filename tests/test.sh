#!/bin/bash
# Test runner for HR Offboarding Report task
# Reward: 1 (pass) if all pytest assertions succeed, 0 (fail) otherwise
set -e

pip install pytest > /dev/null 2>&1

pytest /app/tests/test_outputs.py -v --tb=short

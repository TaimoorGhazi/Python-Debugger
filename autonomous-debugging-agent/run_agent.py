#!/usr/bin/env python3
"""
Wrapper script to run the autonomous debugging agent from any directory.
This ensures proper imports by temporarily adding the agent directory to sys.path.
"""
import sys
import os
from pathlib import Path

# Get the directory where this script is located
AGENT_DIR = Path(__file__).parent.absolute()

# Add agent directory to Python path
sys.path.insert(0, str(AGENT_DIR))

# Change to agent directory for .env file loading
original_dir = os.getcwd()
os.chdir(AGENT_DIR)

try:
    # Now import and run the CLI
    from cli.main import cli

    # Restore original directory before running
    # This allows the agent to read files from the user's project
    os.chdir(original_dir)

    # Run the CLI
    cli()
finally:
    # Ensure we restore directory even if there's an error
    os.chdir(original_dir)
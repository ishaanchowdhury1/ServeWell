"""
Test runner for ServeWell. Runs every test in the tests/ folder with pytest.

    python3 run_tests.py
"""

import os
import sys

import pytest

if __name__ == "__main__":
    root = os.path.abspath(os.path.dirname(__file__))
    sys.path.insert(0, root)
    sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "-W", "ignore::FutureWarning",
                          os.path.join(root, "tests")]))

"""
Zero-dependency Unit Test Runner for ServeWell.
Runs all test modules using standard Python assertions.
"""

import sys
import os

# Add root directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from tests.test_guardrails import (
    test_guardrail_unverified_asset,
    test_guardrail_unsupported_system,
    test_guardrail_insufficient_info,
    test_guardrail_privilege_escalation,
    test_guardrail_clean_ticket
)
from tests.test_rag import (
    test_hybrid_rag_search,
    test_rag_benchmark
)
from tests.test_router import (
    test_l1_routing,
    test_l2_escalation_routing,
    test_router_performance
)
from tests.test_agent import (
    test_full_agent_l1_workflow,
    test_full_agent_guardrail_blocked
)

def run_tests():
    test_funcs = [
        test_guardrail_unverified_asset,
        test_guardrail_unsupported_system,
        test_guardrail_insufficient_info,
        test_guardrail_privilege_escalation,
        test_guardrail_clean_ticket,
        test_hybrid_rag_search,
        test_rag_benchmark,
        test_l1_routing,
        test_l2_escalation_routing,
        test_router_performance,
        test_full_agent_l1_workflow,
        test_full_agent_guardrail_blocked,
    ]

    passed = 0
    failed = 0

    print("Running ServeWell Test Suite...")
    print("-" * 50)
    for func in test_funcs:
        try:
            func()
            print(f"  [PASS] {func.__name__}")
            passed += 1
        except Exception as e:
            print(f"  [FAIL] {func.__name__}: {e}")
            failed += 1

    print("-" * 50)
    print(f"Results: {passed} PASSED, {failed} FAILED out of {len(test_funcs)} tests.")
    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    run_tests()

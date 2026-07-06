# orchestrator/tests/test_validator_exact.py
"""测试精确答案验证器。"""

import pytest
from orchestrator.validators.validate_exact_answer import ExactAnswerValidator


class TestExactAnswerValidator:
    def test_exact_match_passes(self):
        v = ExactAnswerValidator()
        result = v.validate(
            expected={
                "checks": [
                    {"field": "name", "rule": "exact_match", "expected": "Robert Shiller"},
                ]
            },
            actual={"name": "Robert Shiller"},
            artifacts={},
        )
        assert result.passed
        assert result.score > 0

    def test_exact_match_fails(self):
        v = ExactAnswerValidator()
        result = v.validate(
            expected={
                "checks": [
                    {"field": "name", "rule": "exact_match", "expected": "Robert Shiller"},
                ]
            },
            actual={"name": "Wrong Name"},
            artifacts={},
        )
        assert not result.passed

    def test_tolerance_check(self):
        v = ExactAnswerValidator()
        result = v.validate(
            expected={
                "checks": [
                    {"field": "stars", "rule": "tolerance_1_percent", "expected": 10000},
                ]
            },
            actual={"stars": 10050},
            artifacts={},
        )
        # 0.5% 偏差在 1% 容差内
        assert result.passed

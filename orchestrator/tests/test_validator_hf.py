# orchestrator/tests/test_validator_hf.py
"""测试 HuggingFace 分页聚合验证器。"""

import pytest
from orchestrator.validators.validate_hf_aggregate import HFAggregateValidator


class TestHFAggregateValidator:
    def test_correct_top3_passes(self):
        v = HFAggregateValidator()
        result = v.validate(
            expected={
                "checks": [
                    {"field": "top_3", "rule": "exact_order",
                     "expected": [
                         {"name": "unsloth/llama-3-8b", "downloads": 5000000},
                         {"name": "unsloth/mistral-7b", "downloads": 3000000},
                         {"name": "unsloth/gemma-7b", "downloads": 2000000},
                     ]},
                ]
            },
            actual={
                "top_3": [
                    {"name": "unsloth/llama-3-8b", "downloads": 5000000},
                    {"name": "unsloth/mistral-7b", "downloads": 3000000},
                    {"name": "unsloth/gemma-7b", "downloads": 2000000},
                ]
            },
            artifacts={},
        )
        assert result.passed

    def test_coverage_incomplete_fails(self):
        v = HFAggregateValidator()
        result = v.validate(
            expected={
                "checks": [
                    {"field": "coverage", "rule": "all_pages",
                     "expected": True},
                ]
            },
            actual={"coverage": {"all_pages": False}, "model_count": 50},
            artifacts={},
        )
        assert not result.passed

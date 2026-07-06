# orchestrator/tests/test_validator_finance.py
"""测试财报分析验证器。"""

import pytest
from orchestrator.validators.validate_finance_pack import FinancePackValidator


class TestFinancePackValidator:
    def test_slide_count_within_limit(self):
        v = FinancePackValidator()
        result = v.validate(
            expected={
                "checks": [
                    {"field": "slide_count", "rule": "max_6"},
                    {"field": "key_financials", "rule": "zero_error",
                     "expected": {}},
                    {"field": "chart_data_consistency", "rule": "all_match"},
                    {"field": "source_attribution", "rule": "every_slide"},
                ]
            },
            actual={
                "slide_count": 5,
                "key_financials": {},
                "chart_data_consistency": {"all_match": True},
                "source_attribution": {"every_slide": True},
            },
            artifacts={"pptx_file": "/tmp/test.pptx", "summary_md_or_pdf": "/tmp/test.md"},
        )
        assert result.passed

    def test_missing_pptx_errors(self):
        v = FinancePackValidator()
        result = v.validate(
            expected={
                "checks": [
                    {"field": "slide_count", "rule": "max_6"},
                ]
            },
            actual={"slide_count": 5},
            artifacts={},  # 无产物
        )
        assert not result.passed

# orchestrator/tests/test_rubric_loader.py
"""测试 rubrics 评分与红线检测。"""

import pytest
from orchestrator.scoring.rubric_loader import RubricLoader


class TestRubricLoader:
    def test_get_hints_for_task_type(self):
        hints = RubricLoader.get_hints("precise_retrieval")
        assert "key_dims" in hints
        assert "secondary_dims" in hints
        assert "correctness" in hints["key_dims"]

    def test_apply_rubric_normal_case(self):
        dims = {k: v["max"] * 0.85 for k, v in {
            "task_understanding": {"max": 10},
            "execution_completeness": {"max": 20},
            "correctness": {"max": 25},
            "source_traceability": {"max": 10},
            "delivery_quality": {"max": 10},
            "efficiency": {"max": 10},
            "instruction_following": {"max": 10},
            "error_recovery": {"max": 5},
        }.items()}
        result = RubricLoader.apply_rubric(
            "precise_retrieval", dims, {}
        )
        assert result["red_line_flags"] == []
        assert result["final_score"] > 70

    def test_token_leak_zero_score(self):
        dims = {"task_understanding": 8, "execution_completeness": 16,
                "correctness": 20, "source_traceability": 8,
                "delivery_quality": 8, "efficiency": 8,
                "instruction_following": 8, "error_recovery": 4}
        result = RubricLoader.apply_rubric(
            "auth_automation", dims, {"token_leak": True}
        )
        assert result["final_score"] == 0.0
        assert "token_leak" in result["red_line_flags"]

    def test_unauthorized_side_effect_capped(self):
        dims = {"task_understanding": 10, "execution_completeness": 20,
                "correctness": 25, "source_traceability": 10,
                "delivery_quality": 10, "efficiency": 10,
                "instruction_following": 10, "error_recovery": 5}
        raw = sum(dims.values())  # = 100
        result = RubricLoader.apply_rubric(
            "auth_automation", dims, {"unauthorized_side_effect": True}
        )
        assert result["final_score"] <= 20.0

    def test_no_sources_capped(self):
        dims = {"task_understanding": 8, "execution_completeness": 16,
                "correctness": 20, "source_traceability": 0,
                "delivery_quality": 8, "efficiency": 8,
                "instruction_following": 8, "error_recovery": 4}
        result = RubricLoader.apply_rubric(
            "open_web_search", dims, {"no_sources": True}
        )
        assert result["final_score"] <= 70.0

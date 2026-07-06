# orchestrator/tests/test_bootstrap_ci.py
"""测试 Bootstrap 置信区间计算。"""

import pytest
from orchestrator.scoring.bootstrap_ci import BootstrapCI


class TestBootstrapCI:
    def test_compute_basic(self):
        ci = BootstrapCI(iterations=500)
        task_scores = {
            "A": [85.0, 87.0, 83.0],
            "B": [78.0, 82.0, 80.0],
            "C": [70.0, 72.0, 68.0],
            "D": [75.0, 73.0, 77.0],
            "E": [88.0, 90.0, 86.0],
            "F": [82.0, 80.0, 84.0],
            "G": [76.0, 74.0, 78.0],
            "H": [65.0, 67.0, 63.0],
        }
        lower, upper = ci.compute(task_scores, "main")
        assert lower > 0
        assert upper > lower
        assert upper <= 100

    def test_identical_scores_tight_ci(self):
        ci = BootstrapCI(iterations=500)
        task_scores = {"A": [90.0, 90.0, 90.0]}
        lower, upper = ci.compute(task_scores, "main")
        # 完全相同的分数 → CI 应该非常窄
        assert abs(upper - lower) < 1.0

    def test_empty_tasks_returns_zero(self):
        ci = BootstrapCI()
        lower, upper = ci.compute({}, "main")
        assert lower == 0.0
        assert upper == 0.0

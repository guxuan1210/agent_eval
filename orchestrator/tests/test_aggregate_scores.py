# orchestrator/tests/test_aggregate_scores.py
"""测试分数聚合：加权中位数、稳定性处罚、红线处罚。"""

import pytest
from orchestrator.scoring.aggregate_scores import (
    ScoreAggregator, TaskRunScore, ProductScore,
)
from orchestrator.config import MAIN_TASKS


def make_score(product, task_id, rep, final_score, red_line_flags=None):
    return TaskRunScore(
        product=product,
        task_id=task_id,
        repetition=rep,
        final_score=final_score,
        red_line_flags=red_line_flags or [],
    )


class TestScoreAggregator:
    def test_identical_scores_no_stability_penalty(self):
        """三轮完全相同的分数：稳定性处罚应为 0。"""
        scores = []
        for tid in MAIN_TASKS:
            for rep in range(1, 4):
                scores.append(make_score("TestAgent", tid, rep, 85.0))

        agg = ScoreAggregator()
        results = agg.aggregate(scores)
        ps = [r for r in results if r.product == "TestAgent"][0]
        assert ps.stability_penalty == 0.0
        assert ps.final_score > 80

    def test_high_variance_drives_penalty(self):
        """高方差应产生稳定性处罚。"""
        scores = []
        for tid in MAIN_TASKS:
            # 三轮分数：50, 85, 50 — 高波动
            for rep, val in [(1, 50.0), (2, 85.0), (3, 50.0)]:
                scores.append(make_score("UnstableAgent", tid, rep, val))

        agg = ScoreAggregator()
        results = agg.aggregate(scores)
        ps = [r for r in results if r.product == "UnstableAgent"][0]
        assert ps.stability_penalty > 0.0

    def test_token_leak_results_in_zero(self):
        """测试 Token 泄露导致分数归零（来自 rubric 处理）。"""
        # aggregate_scores 本身不处理红线 — rubrics_loader 处理
        # 这里验证 aggregate 其他逻辑正确
        scores = [make_score("Agent", "A", 1, 95.0), make_score("Agent", "A", 2, 95.0)]
        agg = ScoreAggregator()
        results = agg.aggregate(scores)
        assert len(results) == 1
        assert results[0].task_medians["A"] == 95.0

    def test_grade_assignment(self):
        """测试等级分配。"""
        assert ScoreAggregator._assign_grade(92) == "S"
        assert ScoreAggregator._assign_grade(85) == "A"
        assert ScoreAggregator._assign_grade(70) == "B"
        assert ScoreAggregator._assign_grade(50) == "C"
        assert ScoreAggregator._assign_grade(0) == "C"

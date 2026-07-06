# orchestrator/tests/conftest.py
"""共享测试 fixtures：mock 运行数据、评分数据、异常日志。"""

import json
import os
import tempfile
from pathlib import Path

import pytest

from orchestrator.mock_data import generate_task_scores, generate_anomaly_logs


@pytest.fixture
def sample_task_scores():
    """为 6 产品 × 10 任务各生成 3 轮 mock 评分。"""
    return generate_task_scores(seed=42)


@pytest.fixture
def sample_product_scores(sample_task_scores):
    """从 task scores 构建聚合后的产品得分数据。"""
    from orchestrator.scoring.aggregate_scores import ScoreAggregator, TaskRunScore

    run_scores = [TaskRunScore.from_dict(s) for s in sample_task_scores]
    agg = ScoreAggregator()
    results = agg.aggregate(run_scores, "extended")

    # 添加 task_scores (跨轮原始值) 供稳定性分析
    grouped = {}
    for s in sample_task_scores:
        grouped.setdefault(s["product"], {}).setdefault(s["task_id"], []).append(s["final_score"])

    output = []
    for ps in results:
        d = {
            "product": ps.product,
            "weighted_score": ps.weighted_score,
            "stability_penalty": round(ps.stability_penalty, 2),
            "red_line_count": ps.red_line_count,
            "final_score": round(ps.final_score, 2),
            "grade": ps.grade,
            "ci_lower": round(ps.final_score - 2, 1),
            "ci_upper": round(ps.final_score + 2, 1),
            "task_medians": ps.task_medians,
            "task_scores": grouped.get(ps.product, {}),
        }
        output.append(d)
    return output


@pytest.fixture
def sample_anomaly_logs():
    """少量 mock 异常日志。"""
    return generate_anomaly_logs()


@pytest.fixture
def temp_output_dir():
    """临时输出目录。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir

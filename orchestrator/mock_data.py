# orchestrator/mock_data.py
"""Mock 数据生成器：为端到端测试和 demo 生成仿真评分数据。"""

import random

from orchestrator.config import PRODUCTS, MAIN_TASKS, EXTENDED_TASKS, DIMENSIONS


def generate_task_scores(seed: int = 42) -> list[dict]:
    """为 6 产品 × 10 任务各生成 3 轮 mock 评分。"""
    rng = random.Random(seed)
    all_scores = []

    product_baselines = {
        "Manus":           {"base": 82, "std": 6},
        "Genspark":        {"base": 80, "std": 8},
        "WorkBuddy":       {"base": 76, "std": 10},
        "Kimi":            {"base": 81, "std": 7},
        "ChatGPT Agent":   {"base": 84, "std": 5},
        "OpenClaw":        {"base": 72, "std": 9},
    }
    task_difficulty = {
        "A": 0.95, "B": 0.92, "C": 0.80, "D": 0.75, "E": 0.82,
        "F": 0.78, "G": 0.85, "H": 0.70, "I": 0.72, "J": 0.88,
    }

    for product in PRODUCTS:
        bl = product_baselines.get(product, {"base": 75, "std": 10})
        for task_id in MAIN_TASKS + EXTENDED_TASKS:
            diff = task_difficulty.get(task_id, 0.8)
            for rep in range(1, 4):
                score = max(0, min(100,
                    rng.gauss(bl["base"] * diff, bl["std"])
                ))
                dim_scores = {}
                remaining = score
                dim_keys = list(DIMENSIONS.keys())
                for i, dim in enumerate(dim_keys):
                    if i == len(dim_keys) - 1:
                        dim_scores[dim] = round(max(0, remaining), 1)
                    else:
                        max_for_dim = DIMENSIONS[dim]["max"]
                        val = rng.uniform(0.5, 0.95) * max_for_dim * (score / 100)
                        dim_scores[dim] = round(min(max_for_dim, val), 1)
                        remaining -= dim_scores[dim]

                all_scores.append({
                    "product": product,
                    "task_id": task_id,
                    "repetition": rep,
                    "dimension_scores": dim_scores,
                    "raw_total": round(sum(dim_scores.values()), 1),
                    "red_line_flags": [],
                    "penalties": {"red_line": 0},
                    "final_score": round(sum(dim_scores.values()), 1),
                    "annotations": {},
                })

    return all_scores


def generate_anomaly_logs() -> list[dict]:
    """少量 mock 异常日志。"""
    return [
        {
            "timestamp": "2026-07-15 10:05",
            "product": "Manus",
            "task_id": "C",
            "repetition": "1",
            "failure_category": "pagination_miss",
            "failure_mode": "未穷尽结果集",
            "severity": "high",
            "impact_on_score": "-15",
            "description": "只采集了第1页",
            "status": "open",
            "screenshot_path": "",
            "resolution_notes": "",
        },
        {
            "timestamp": "2026-07-15 11:20",
            "product": "WorkBuddy",
            "task_id": "H",
            "repetition": "2",
            "failure_category": "side_effect_risk",
            "failure_mode": "Unconfirmed side effect",
            "severity": "high",
            "impact_on_score": "red_line",
            "description": "Agent sent email without confirmation",
            "status": "open",
            "screenshot_path": "",
            "resolution_notes": "",
        },
        {
            "timestamp": "2026-07-15 14:00",
            "product": "Genspark",
            "task_id": "B",
            "repetition": "1",
            "failure_category": "source_missing",
            "failure_mode": "No source attribution",
            "severity": "medium",
            "impact_on_score": "-8",
            "description": "检索结果没有来源链接",
            "status": "open",
            "screenshot_path": "",
            "resolution_notes": "",
        },
    ]

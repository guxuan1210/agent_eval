# orchestrator/reports/heatmap.py
"""产品 × 任务得分热力图数据构建。"""

import json
from orchestrator.config import MAIN_TASKS, EXTENDED_TASKS


def build_heatmap(
    products_data: list[dict],
    leaderboard: str = "main",
) -> dict:
    """构建热力图数据。

    Returns:
        {
            "tasks": ["A", "B", ...],
            "task_labels": ["官网检索", ...],
            "products": ["Manus", ...],
            "matrix": [[score_p1_tA, score_p1_tB, ...], ...],
            "max_score": 100,
        }
    """
    from orchestrator.tasks import load_tasks
    all_tasks = load_tasks()
    task_label_map = {t.id: t.title_zh for t in all_tasks}

    task_ids = MAIN_TASKS if leaderboard == "main" else MAIN_TASKS + EXTENDED_TASKS
    task_labels = [task_label_map.get(tid, tid) for tid in task_ids]

    product_names = [p["product"] for p in products_data]

    matrix = []
    for p in products_data:
        row = []
        task_medians = p.get("task_medians", {})
        for tid in task_ids:
            row.append(round(task_medians.get(tid, 0), 1))
        matrix.append(row)

    return {
        "tasks": task_ids,
        "task_labels": task_labels,
        "product_names": product_names,
        "matrix": matrix,
        "max_score": 100,
    }


def score_to_color(score: float, max_score: float = 100) -> str:
    """分数 → 热力图颜色（绿→黄→红）。"""
    ratio = max(0, min(1, score / max_score))
    if ratio >= 0.9:
        return "#166534"  # 深绿
    elif ratio >= 0.8:
        return "#1a7f37"  # 绿
    elif ratio >= 0.7:
        return "#4d8c2e"  # 黄绿
    elif ratio >= 0.6:
        return "#9a6700"  # 黄
    elif ratio >= 0.4:
        return "#c46a1c"  # 橙
    else:
        return "#991b1b"  # 红


def score_to_bg(score: float, max_score: float = 100) -> str:
    """分数 → 热力图背景色（轻量版本）。"""
    ratio = max(0, min(1, score / max_score))
    if ratio >= 0.9:
        return "#dcfce7"
    elif ratio >= 0.8:
        return "#ecfdf3"
    elif ratio >= 0.7:
        return "#fef9c3"
    elif ratio >= 0.6:
        return "#fff7ed"
    elif ratio >= 0.4:
        return "#fef2e0"
    else:
        return "#fee2e2"

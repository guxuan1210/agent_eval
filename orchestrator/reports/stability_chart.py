# orchestrator/reports/stability_chart.py
"""跨轮方差稳定性数据分析。"""

import statistics


def build_stability(products_data: list[dict]) -> dict:
    """构建稳定性分析数据。

    Returns:
        {
            "products": ["Manus", ...],
            "avg_std": [1.2, ...],          # 平均跨任务标准差
            "stability_penalty": [0.3, ...], # 稳定性处罚
            "per_task_std": {  # 每个产品的逐任务标准差
                "Manus": {"A": 0.5, "B": 2.1, ...}
            },
        }
    """
    products = []
    avg_stds = []
    penalties = []
    per_task_std = {}

    for p in products_data:
        name = p["product"]
        products.append(name)
        task_scores = p.get("task_scores", {})
        stds = []
        task_stds = {}
        for tid, vals in task_scores.items():
            if len(vals) >= 2:
                std_val = statistics.stdev(val for val in vals)
                # 处理所有分数相同导致 stdev=0 的情况
                if std_val < 0.01:
                    std_val = 0.0
                stds.append(std_val)
                task_stds[tid] = round(std_val, 2)
        per_task_std[name] = task_stds
        avg_std = sum(stds) / len(stds) if stds else 0.0
        avg_stds.append(round(avg_std, 2))
        penalties.append(round(p.get("stability_penalty", 0), 2))

    return {
        "products": products,
        "avg_std": avg_stds,
        "stability_penalty": penalties,
        "per_task_std": per_task_std,
    }

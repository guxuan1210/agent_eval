# -*- coding: utf-8 -*-
"""端到端集成脚本：从 mock 数据 → 聚合评分 → HTML 报告。

用法:
    python scripts/e2e_demo.py
"""

import csv
import json
import os
import sys

# 确保项目根在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from orchestrator.scoring.aggregate_scores import ScoreAggregator, TaskRunScore
from orchestrator.scoring.bootstrap_ci import BootstrapCI
from orchestrator.reports.generate_report import generate_report
from orchestrator.mock_data import generate_task_scores, generate_anomaly_logs


def main():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    runs_dir = os.path.join(base_dir, "outputs", "runs")
    reports_dir = os.path.join(base_dir, "outputs", "reports")
    os.makedirs(runs_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    # 1. 生成 mock task scores
    print("1. 生成 mock 评分数据...")
    task_scores = generate_task_scores(seed=42)
    run_scores = [TaskRunScore.from_dict(s) for s in task_scores]

    # 2. 聚合
    print("2. 运行分数聚合...")
    agg = ScoreAggregator()
    results_extended = agg.aggregate(run_scores, "extended")

    # 3. Bootstrap CI
    print("3. 计算 Bootstrap 置信区间...")
    ci = BootstrapCI()
    grouped = {}
    for s in task_scores:
        grouped.setdefault(s["product"], {}).setdefault(s["task_id"], []).append(s["final_score"])
    ci_results = ci.compute_all(grouped, "extended")

    # 4. 构建聚合 JSON
    print("4. 构建聚合评分 JSON...")
    products_output = []
    for ps in results_extended:
        product = ps.product
        product_ci = ci_results.get(product, (0, 0))
        products_output.append({
            "product": product,
            "weighted_score": round(ps.weighted_score, 2),
            "stability_penalty": round(ps.stability_penalty, 2),
            "red_line_count": ps.red_line_count,
            "final_score": round(ps.final_score, 2),
            "grade": ps.grade,
            "ci_lower": round(product_ci[0], 2),
            "ci_upper": round(product_ci[1], 2),
            "task_medians": {tid: round(s, 1) for tid, s in ps.task_medians.items()},
            "task_scores": grouped.get(product, {}),
        })

    scores_json_path = os.path.join(runs_dir, "aggregated_scores.json")
    with open(scores_json_path, "w", encoding="utf-8") as f:
        json.dump({
            "products": products_output,
            "all_task_scores": grouped,
            "generated_at": "2026-07-06T12:00:00+08:00",
        }, f, ensure_ascii=False, indent=2)
    print(f"   -> {scores_json_path}")

    # 5. 生成 mock 异常日志 CSV
    print("5. 生成 mock 异常日志...")
    anomalies = generate_anomaly_logs()
    anomalies_csv_path = os.path.join(runs_dir, "anomaly_log.csv")
    with open(anomalies_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "timestamp", "product", "task_id", "repetition",
            "failure_category", "failure_mode", "severity",
            "impact_on_score", "description", "status",
            "screenshot_path", "resolution_notes",
        ])
        writer.writeheader()
        writer.writerows(anomalies)
    print(f"   -> {anomalies_csv_path}")

    # 6. 生成 HTML 报告
    print("6. 生成 HTML 报告...")
    report_path = generate_report(
        scores_json_path=scores_json_path,
        anomalies_csv_path=anomalies_csv_path,
        runs_dir=runs_dir,
        output_path=os.path.join(reports_dir, "eval_report_demo.html"),
    )

    print(f"\n>>> 端到端集成完成 <<<")
    print(f"   聚合评分: {scores_json_path}")
    print(f"   HTML 报告: {report_path}")
    print(f"\n   总览:")
    for p in sorted(products_output, key=lambda x: x["final_score"], reverse=True):
        print(f"   #{p['product']:20s}  {p['final_score']:5.1f}  [{p['grade']}]  "
              f"稳定处罚={p['stability_penalty']:.1f}  CI=[{p['ci_lower']:.0f}-{p['ci_upper']:.0f}]")


if __name__ == "__main__":
    main()

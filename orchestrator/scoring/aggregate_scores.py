# orchestrator/scoring/aggregate_scores.py
"""分数聚合：加权中位数、稳定性处罚、红线处罚、最终排名分。"""

import json
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from orchestrator.config import (
    DIMENSIONS,
    TASK_WEIGHTS,
    MAIN_TASKS,
    EXTENDED_TASKS,
    PRODUCTS,
    REPETITIONS,
    STABILITY_CAP,
    STABILITY_DIVISOR,
    GRADE_THRESHOLDS,
)


@dataclass
class TaskRunScore:
    """单次运行中某个任务的评分。"""
    product: str
    task_id: str
    repetition: int  # 1-based
    dimension_scores: dict[str, float] = field(default_factory=dict)
    raw_total: float = 0.0
    red_line_flags: list[str] = field(default_factory=list)
    penalties: dict = field(default_factory=dict)
    final_score: float = 0.0
    annotations: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "TaskRunScore":
        return cls(
            product=data["product"],
            task_id=data["task_id"],
            repetition=data.get("repetition", 1),
            dimension_scores=data.get("dimension_scores", {}),
            raw_total=data.get("raw_total", 0.0),
            red_line_flags=data.get("red_line_flags", []),
            penalties=data.get("penalties", {}),
            final_score=data.get("final_score", 0.0),
            annotations=data.get("annotations", {}),
        )


@dataclass
class ProductScore:
    """一个产品在所有任务上的汇总得分。"""
    product: str
    task_scores: dict[str, list[float]] = field(default_factory=dict)  # task_id -> [rep1, rep2, rep3]
    task_medians: dict[str, float] = field(default_factory=dict)
    weighted_score: float = 0.0
    stability_penalty: float = 0.0
    red_line_count: int = 0
    final_score: float = 0.0
    grade: str = "C"
    ci_lower: float = 0.0
    ci_upper: float = 0.0


class ScoreAggregator:
    """分数聚合器。

    计算流程：
    1. 对每个 product × task，取 3 轮重复的中位数
    2. 按任务权重计算加权总分 (BaseScore)
    3. 计算稳定性处罚 (跨轮标准差 / 4, 上限 5)
    4. 扣除红线处罚
    5. 输出 FinalScore = BaseScore - StabilityPenalty - RedLinePenalty
    """

    def __init__(self, task_weights: dict[str, int] = None):
        self.task_weights = task_weights or TASK_WEIGHTS

    def aggregate(
        self,
        all_scores: list[TaskRunScore],
        leaderboard: str = "main",
    ) -> list[ProductScore]:
        """主聚合入口。"""
        task_ids = MAIN_TASKS if leaderboard == "main" else MAIN_TASKS + EXTENDED_TASKS

        # 按 product 和 task 分组
        grouped: dict[str, dict[str, list[TaskRunScore]]] = {}
        for s in all_scores:
            if s.task_id not in task_ids:
                continue
            grouped.setdefault(s.product, {}).setdefault(s.task_id, []).append(s)

        results = []
        for product in sorted(grouped.keys()):
            ps = self._compute_product_score(product, grouped[product], task_ids)
            results.append(ps)

        results.sort(key=lambda x: x.final_score, reverse=True)
        return results

    def _compute_product_score(
        self,
        product: str,
        task_groups: dict[str, list[TaskRunScore]],
        task_ids: list[str],
    ) -> ProductScore:
        ps = ProductScore(product=product)
        total_red_lines = 0

        for tid in task_ids:
            scores = task_groups.get(tid, [])
            if not scores:
                ps.task_scores[tid] = [0.0]
                ps.task_medians[tid] = 0.0
                continue

            vals = [s.final_score for s in scores]
            ps.task_scores[tid] = vals
            ps.task_medians[tid] = statistics.median(vals)
            total_red_lines += sum(len(s.red_line_flags) for s in scores)

        # 加权总分 (BaseScore)
        total_weight = sum(self.task_weights.get(tid, 0) for tid in task_ids)
        if total_weight > 0:
            ps.weighted_score = sum(
                ps.task_medians.get(tid, 0) * self.task_weights.get(tid, 0)
                for tid in task_ids
            ) / total_weight

        # 稳定性处罚
        ps.stability_penalty = self._calc_stability_penalty(ps)

        # 红线计数
        ps.red_line_count = total_red_lines

        # 最终得分
        ps.final_score = max(0, ps.weighted_score - ps.stability_penalty)

        # 等级
        ps.grade = self._assign_grade(ps.final_score)

        return ps

    def _calc_stability_penalty(self, ps: ProductScore) -> float:
        """计算跨任务平均标准差 → 稳定性处罚（上限 5）。"""
        stds = []
        for tid, vals in ps.task_scores.items():
            if len(vals) >= 2:
                try:
                    std = statistics.stdev(vals)
                    stds.append(std if std > 0 else 0.0)
                except statistics.StatisticsError:
                    stds.append(0.0)
        if not stds:
            return 0.0
        avg_std = sum(stds) / len(stds)
        return min(STABILITY_CAP, avg_std / STABILITY_DIVISOR)

    @staticmethod
    def _assign_grade(score: float) -> str:
        for grade, threshold in sorted(
            GRADE_THRESHOLDS.items(), key=lambda x: x[1], reverse=True
        ):
            if score >= threshold:
                return grade
        return "C"

    @staticmethod
    def load_from_json(path: str) -> list[TaskRunScore]:
        """从 JSON 文件加载所有评分记录。"""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [TaskRunScore.from_dict(d) for d in data["scores"]]

    @staticmethod
    def export_to_json(
        product_scores: list[ProductScore],
        path: str,
    ):
        """导出聚合结果到 JSON。"""
        output = {
            "products": [
                {
                    "product": ps.product,
                    "task_medians": ps.task_medians,
                    "weighted_score": round(ps.weighted_score, 2),
                    "stability_penalty": round(ps.stability_penalty, 2),
                    "red_line_count": ps.red_line_count,
                    "final_score": round(ps.final_score, 2),
                    "grade": ps.grade,
                    "ci_lower": round(ps.ci_lower, 2),
                    "ci_upper": round(ps.ci_upper, 2),
                }
                for ps in product_scores
            ],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

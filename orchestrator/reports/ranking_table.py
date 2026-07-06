# orchestrator/reports/ranking_table.py
"""排名计算：产品排序、S/A/B/C 等级、CI 置信区间标注。"""

import json
from dataclasses import dataclass, field

from orchestrator.config import GRADE_THRESHOLDS, MAIN_TASKS, EXTENDED_TASKS


@dataclass
class RankingEntry:
    rank: int
    product: str
    weighted_score: float
    stability_penalty: float
    red_line_count: int
    final_score: float
    grade: str
    ci_lower: float
    ci_upper: float
    task_scores: dict[str, float] = field(default_factory=dict)


def build_rankings(
    products_data: list[dict],
    leaderboard: str = "main",
) -> list[RankingEntry]:
    """根据产品聚合数据构建排名。

    Args:
        products_data: ScoreAggregator 输出的产品得分列表
        leaderboard: 'main' | 'extended'

    Returns:
        排名条目列表（已排序）
    """
    entries = []
    for pd in products_data:
        grade = _assign_grade(pd["final_score"])
        entries.append(RankingEntry(
            rank=0,  # 稍后填写
            product=pd["product"],
            weighted_score=pd["weighted_score"],
            stability_penalty=pd.get("stability_penalty", 0),
            red_line_count=pd.get("red_line_count", 0),
            final_score=pd["final_score"],
            grade=grade,
            ci_lower=pd.get("ci_lower", 0),
            ci_upper=pd.get("ci_upper", 0),
            task_scores=pd.get("task_medians", {}),
        ))

    # 按 final_score 降序
    entries.sort(key=lambda e: e.final_score, reverse=True)
    for i, e in enumerate(entries):
        e.rank = i + 1

    return entries


def _assign_grade(score: float) -> str:
    for grade, threshold in sorted(
        GRADE_THRESHOLDS.items(), key=lambda x: x[1], reverse=True
    ):
        if score >= threshold:
            return grade
    return "C"


def ranking_to_dicts(entries: list[RankingEntry]) -> list[dict]:
    """转换为字典列表（供 JSON 序列化）。"""
    return [
        {
            "rank": e.rank,
            "product": e.product,
            "weighted_score": round(e.weighted_score, 1),
            "stability_penalty": round(e.stability_penalty, 1),
            "red_line_count": e.red_line_count,
            "final_score": round(e.final_score, 1),
            "grade": e.grade,
            "ci_lower": round(e.ci_lower, 1),
            "ci_upper": round(e.ci_upper, 1),
            "task_scores": {
                tid: round(s, 1) for tid, s in e.task_scores.items()
            },
        }
        for e in entries
    ]

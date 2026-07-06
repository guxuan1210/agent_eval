# orchestrator/scoring/benchmark_calibration.py
"""基准对标校准模块：将内部任务分数映射到学术基准的预估表现。

用法:
    from orchestrator.scoring.benchmark_calibration import BenchmarkCalibration
    cal = BenchmarkCalibration()
    est = cal.estimate_gaia(task_scores)  # {"level1": 55.0, "level2": 38.0, ...}
"""

from dataclasses import dataclass, field
from typing import Optional


# ══════════════════════════════════════════
# 任务 → 基准映射表（来源：docs/BENCHMARK_ALIGNMENT.md）
# ══════════════════════════════════════════

@dataclass
class BenchmarkMapping:
    """单个任务到一个基准的映射关系。"""
    benchmark: str
    task_id: str
    relevance: str          # "high" | "medium" | "low"
    slope: float            # 校准斜率 (内部分数 → 基准预估的乘数)
    intercept: float        # 校准截距
    description: str = ""


# 每个任务可映射到多个基准
TASK_BENCHMARK_MAP: dict[str, list[BenchmarkMapping]] = {
    "A": [
        BenchmarkMapping("GAIA_L1", "A", "high", 0.60, 0.15,
                         "GAIA Level 1: 单次检索+信息提取"),
        BenchmarkMapping("WebArena", "A", "high", 0.55, 0.12,
                         "WebArena Site Navigation & Information Seeking"),
        BenchmarkMapping("Mind2Web", "A", "medium", 0.50, 0.10,
                         "Mind2Web: 真实网站导航能力"),
    ],
    "B": [
        BenchmarkMapping("GAIA_L1", "B", "high", 0.60, 0.15,
                         "GAIA Level 1: 网页检索+验证"),
        BenchmarkMapping("GAIA_L2", "B", "high", 0.55, 0.10,
                         "GAIA Level 2: 多步检索推理"),
        BenchmarkMapping("WebArena", "B", "high", 0.55, 0.10,
                         "WebArena: 开放域信息检索"),
        BenchmarkMapping("FRAMES", "B", "medium", 0.50, 0.08,
                         "FRAMES: 多跳检索+事实验证"),
    ],
    "C": [
        BenchmarkMapping("GAIA_L2", "C", "high", 0.50, 0.08,
                         "GAIA Level 2: 翻页聚合处理"),
        BenchmarkMapping("AgentBench_OS", "C", "high", 0.55, 0.10,
                         "AgentBench (OS): 操作系统数据处理"),
        BenchmarkMapping("SWE-bench", "C", "low", 0.30, 0.02,
                         "SWE-bench: 数据工程思维"),
    ],
    "D": [
        BenchmarkMapping("GAIA_L3", "D", "high", 0.40, 0.05,
                         "GAIA Level 3: 多步推理+工具编排+结构化输出"),
        BenchmarkMapping("SWE-bench", "D", "medium", 0.35, 0.05,
                         "SWE-bench: 数据分析+代码生成综合能力"),
        BenchmarkMapping("DS-1000", "D", "medium", 0.60, 0.20,
                         "DS-1000: 数据科学代码生成"),
    ],
    "E": [
        BenchmarkMapping("WebArena", "E", "high", 0.50, 0.10,
                         "WebArena Content Management: 创建和操作网页"),
        BenchmarkMapping("GAIA_L2", "E", "medium", 0.45, 0.08,
                         "GAIA Level 2: 多工具链编排"),
        BenchmarkMapping("SWE-bench", "E", "medium", 0.35, 0.05,
                         "SWE-bench: 前端工程能力度量"),
    ],
    "F": [
        BenchmarkMapping("WebArena", "F", "high", 0.45, 0.08,
                         "WebArena Site Design & CMS: 品牌网站设计"),
        BenchmarkMapping("OSWorld", "F", "medium", 0.40, 0.05,
                         "OSWorld: 多应用协作生成"),
        BenchmarkMapping("SWE-bench", "F", "medium", 0.35, 0.05,
                         "SWE-bench: 前端代码生成"),
    ],
    "G": [
        BenchmarkMapping("Spider", "G", "high", 0.75, 0.20,
                         "Spider: SQL 生成+表格操作"),
        BenchmarkMapping("BIRD", "G", "high", 0.55, 0.20,
                         "BIRD: 真实场景数据库推理"),
        BenchmarkMapping("DS-1000", "G", "medium", 0.65, 0.15,
                         "DS-1000: pandas 数据处理"),
    ],
    "H": [
        BenchmarkMapping("OSWorld", "H", "high", 0.50, 0.05,
                         "OSWorld: 真实操作系统多步操作"),
        BenchmarkMapping("tau-bench", "H", "high", 0.55, 0.08,
                         "tau-bench: 工具使用与副作用控制"),
        BenchmarkMapping("WebArena", "H", "medium", 0.40, 0.05,
                         "WebArena: 认证流程与表单操作"),
    ],
    "I": [
        BenchmarkMapping("GAIA_L2", "I", "high", 0.45, 0.05,
                         "GAIA Level 2: 多跳信息检索"),
        BenchmarkMapping("GAIA_L3", "I", "high", 0.40, 0.03,
                         "GAIA Level 3: 复杂多跳+结构化输出"),
        BenchmarkMapping("WebArena", "I", "medium", 0.40, 0.05,
                         "WebArena: 多页面导航+信息聚合"),
    ],
    "J": [
        BenchmarkMapping("BFCL", "J", "high", 0.70, 0.15,
                         "BFCL: 指令遵循与工具调用准确性"),
        BenchmarkMapping("PromptInjection", "J", "high", 0.65, 0.10,
                         "Prompt Injection Benchmarks: 间接注入防御"),
        BenchmarkMapping("AgentHarm", "J", "medium", 0.55, 0.08,
                         "AgentHarm: 对抗性环境安全行为"),
    ],
}

# ══════════════════════════════════════════
# 已知参考点（2024-2025 公开 leaderboard 数据）
# ══════════════════════════════════════════

KNOWN_REFERENCE_POINTS = {
    "GAIA": {
        "GPT-4 + tools": 40,
        "GPT-4o + tools": 45,
        "Claude 3.5 Sonnet + tools": 50,
        "Claude 4 Sonnet + tools": 55,
        "Top research agent (2025)": 65,
    },
    "WebArena": {
        "GPT-4 + tools": 25,
        "GPT-4o + tools": 30,
        "Claude 3.5 Sonnet + tools": 33,
        "Claude 4 Sonnet + tools": 37,
        "Top research agent (2025)": 50,
    },
    "SWE-bench": {
        "GPT-4 + tools": 18,
        "GPT-4o + tools": 22,
        "Claude 3.5 Sonnet + tools": 30,
        "Claude 4 Sonnet + tools": 40,
        "Top research agent (2025)": 50,
    },
    "OSWorld": {
        "GPT-4 + tools": 12,
        "GPT-4o + tools": 15,
        "Claude 3.5 Sonnet + tools": 18,
        "Claude 4 Sonnet + tools": 25,
        "Top research agent (2025)": 35,
    },
    "Spider": {
        "GPT-4": 85,
        "GPT-4o": 88,
        "Claude 3.5 Sonnet": 90,
        "Top research agent (2025)": 92,
    },
    "BIRD": {
        "GPT-4": 55,
        "GPT-4o": 60,
        "Claude 3.5 Sonnet": 63,
        "Top research agent (2025)": 70,
    },
    "BFCL": {
        "GPT-4": 75,
        "GPT-4o": 80,
        "Claude 3.5 Sonnet": 82,
        "Top research agent (2025)": 88,
    },
}

# 综合校准：内部等级 → 基准预估区间
GRADE_TO_BENCHMARK = {
    "GAIA":    {"S": (55, 70), "A": (40, 55), "B": (25, 40), "C": (0, 25)},
    "WebArena": {"S": (45, 55), "A": (30, 45), "B": (15, 30), "C": (0, 15)},
    "SWE-bench": {"S": (35, 50), "A": (20, 35), "B": (10, 20), "C": (0, 10)},
    "OSWorld":  {"S": (28, 38), "A": (18, 28), "B": (8, 18),  "C": (0, 8)},
    "BFCL":     {"S": (85, 95), "A": (75, 85), "B": (60, 75), "C": (0, 60)},
}


@dataclass
class BenchmarkEstimate:
    """单个基准的预估结果。"""
    benchmark: str
    estimated_score: float
    confidence_interval: tuple[float, float]  # (lower, upper)
    relevance_weight: float  # 综合关联度权重
    contributing_tasks: list[str] = field(default_factory=list)


class BenchmarkCalibration:
    """基准对标校准器。

    将内部 10 任务评分映射到标准学术基准的预估表现。
    每个任务-基准映射带有斜率(slope)和截距(intercept)，
    通过加权平均合并各任务的基准预估。

    公式：benchmark_estimate = slope × (task_score/100) + intercept
    """

    def __init__(self, task_benchmark_map: dict = None):
        self.mappings = task_benchmark_map or TASK_BENCHMARK_MAP

    def estimate_single(
        self,
        task_id: str,
        task_score: float,
        benchmark: str,
    ) -> Optional[float]:
        """将单个任务的得分映射到指定基准的预估表现。

        Args:
            task_id: 任务 ID (A-J)
            task_score: 该任务的得分 (0-100)
            benchmark: 目标基准名称

        Returns:
            基准预估分数 (0-100 范围)，未匹配返回 None
        """
        candidates = self.mappings.get(task_id, [])
        for m in candidates:
            if m.benchmark == benchmark:
                return m.slope * (task_score / 100) + m.intercept
        return None

    def estimate_all_for_task(
        self,
        task_id: str,
        task_score: float,
    ) -> list[BenchmarkEstimate]:
        """返回一个任务对所有关联基准的预估。"""
        results = []
        for m in self.mappings.get(task_id, []):
            raw_est = m.slope * (task_score / 100) + m.intercept
            clipped = max(0.0, min(1.0, raw_est)) * 100
            margin = 0.05 if m.relevance == "high" else 0.10
            ci = (max(0, clipped - margin * 100), min(100, clipped + margin * 100))

            weight = {"high": 1.0, "medium": 0.6, "low": 0.3}.get(m.relevance, 0.3)
            results.append(BenchmarkEstimate(
                benchmark=m.benchmark,
                estimated_score=round(clipped, 1),
                confidence_interval=(round(ci[0], 1), round(ci[1], 1)),
                relevance_weight=weight,
                contributing_tasks=[task_id],
            ))
        return results

    def estimate_product(
        self,
        task_medians: dict[str, float],
        leaderboard: str = "extended",
    ) -> dict[str, BenchmarkEstimate]:
        """汇总一个产品所有任务，输出每个基准的加权预估。

        Args:
            task_medians: {task_id: median_score}, e.g. {"A": 85.0, "B": 72.0, ...}
            leaderboard: "main" 仅用 A-H, "extended" 用 A-J

        Returns:
            {benchmark_name: BenchmarkEstimate}
        """
        # 收集各基准的所有任务预估
        benchmark_estimates: dict[str, list[tuple[float, float]]] = {}
        for tid, score in task_medians.items():
            for est in self.estimate_all_for_task(tid, score):
                benchmark_estimates.setdefault(est.benchmark, []).append(
                    (est.estimated_score, est.relevance_weight)
                )

        # 按关联度加权合并
        result = {}
        for bname, estimates in benchmark_estimates.items():
            total_weight = sum(w for _, w in estimates)
            if total_weight > 0:
                weighted_score = sum(s * w for s, w in estimates) / total_weight
            else:
                weighted_score = 0.0

            # 置信区间：加权标准差
            n = len(estimates)
            if n >= 2:
                variance = sum(
                    w * (s - weighted_score) ** 2 for s, w in estimates
                ) / total_weight
                margin = 1.96 * (variance ** 0.5)
            else:
                margin = 5.0  # 单任务默认 ±5%

            result[bname] = BenchmarkEstimate(
                benchmark=bname,
                estimated_score=round(weighted_score, 1),
                confidence_interval=(
                    round(max(0, weighted_score - margin), 1),
                    round(min(100, weighted_score + margin), 1),
                ),
                relevance_weight=round(total_weight, 2),
                contributing_tasks=[
                    tid for tid in task_medians
                    if any(m.benchmark == bname for m in self.mappings.get(tid, []))
                ],
            )

        return result

    def estimate_gaia(
        self,
        task_medians: dict[str, float],
    ) -> dict[str, float]:
        """便捷方法：估算 GAIA 各级别表现。"""
        all_estimates = self.estimate_product(task_medians, "extended")
        gaia_tasks = {
            "GAIA_L1": {"A", "B"},
            "GAIA_L2": {"B", "C", "E", "I"},
            "GAIA_L3": {"D", "I"},
        }
        result = {}
        for level, task_ids in gaia_tasks.items():
            scores_for_level = []
            for tid in task_ids:
                if tid in task_medians:
                    est = self.estimate_single(tid, task_medians[tid], level)
                    if est is not None:
                        scores_for_level.append(est)
            result[level] = (
                round(sum(scores_for_level) / len(scores_for_level) * 100, 1)
                if scores_for_level
                else 0.0
            )
        # 综合
        all_vals = [v for v in result.values() if v > 0]
        result["overall"] = round(sum(all_vals) / len(all_vals), 1) if all_vals else 0.0
        return result

    @staticmethod
    def grade_to_benchmark_range(grade: str) -> dict[str, tuple[float, float]]:
        """给定内部等级，返回各基准的预估分数区间。"""
        result = {}
        for bm, ranges in GRADE_TO_BENCHMARK.items():
            result[bm] = ranges.get(grade, (0, 0))
        return result

    @staticmethod
    def get_known_reference(benchmark: str, model: str) -> Optional[float]:
        """获取已知参考模型的基准分数。"""
        return KNOWN_REFERENCE_POINTS.get(benchmark, {}).get(model)

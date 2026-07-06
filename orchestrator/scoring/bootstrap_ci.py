# orchestrator/scoring/bootstrap_ci.py
"""Bootstrap 置信区间计算。

对每产品每任务 3 轮重复分数做 1000 次重采样，
输出 95% 置信区间，比参数方法更诚实地反映小样本不确定性。
"""

import random
import statistics
from typing import Optional

from orchestrator.config import BOOTSTRAP_ITERATIONS, CI_LEVEL, TASK_WEIGHTS, MAIN_TASKS, EXTENDED_TASKS


class BootstrapCI:
    """Bootstrap 重采样置信区间计算器。"""

    def __init__(self, iterations: int = None, ci_level: float = None):
        self.iterations = iterations or BOOTSTRAP_ITERATIONS
        self.ci_level = ci_level or CI_LEVEL

    def compute(
        self,
        task_scores: dict[str, list[float]],
        leaderboard: str = "main",
    ) -> tuple[float, float]:
        """计算一个产品在加权总分上的 bootstrap 置信区间。

        Args:
            task_scores: {task_id: [rep1_score, rep2_score, rep3_score]}
            leaderboard: 'main' 或 'extended'

        Returns:
            (ci_lower, ci_upper): 95% 置信区间
        """
        task_ids = MAIN_TASKS if leaderboard == "main" else MAIN_TASKS + EXTENDED_TASKS
        active_tasks = [tid for tid in task_ids if tid in task_scores and task_scores[tid]]
        if not active_tasks:
            return (0.0, 0.0)

        total_weight = sum(TASK_WEIGHTS.get(tid, 0) for tid in active_tasks)
        if total_weight == 0:
            return (0.0, 0.0)

        bootstrapped_means = []
        rng = random.Random(42)

        for _ in range(self.iterations):
            sample_scores = []
            for tid in active_tasks:
                vals = task_scores[tid]
                # 有放回抽取
                sampled = [rng.choice(vals) for _ in range(len(vals))]
                sample_scores.append(statistics.median(sampled) * TASK_WEIGHTS.get(tid, 0))
            bootstrapped_means.append(sum(sample_scores) / total_weight)

        bootstrapped_means.sort()
        alpha = (100 - self.ci_level) / 2
        lower_idx = int(len(bootstrapped_means) * alpha / 100)
        upper_idx = int(len(bootstrapped_means) * (100 - alpha) / 100) - 1

        return (
            bootstrapped_means[max(0, lower_idx)],
            bootstrapped_means[min(len(bootstrapped_means) - 1, upper_idx)],
        )

    def compute_all(
        self,
        all_task_scores: dict[str, dict[str, list[float]]],
        leaderboard: str = "main",
    ) -> dict[str, tuple[float, float]]:
        """为所有产品计算置信区间。

        Args:
            all_task_scores: {product: {task_id: [scores]}}
            leaderboard: 'main' 或 'extended'

        Returns:
            {product: (ci_lower, ci_upper)}
        """
        results = {}
        for product, scores in all_task_scores.items():
            results[product] = self.compute(scores, leaderboard)
        return results

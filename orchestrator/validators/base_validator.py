# orchestrator/validators/base_validator.py
"""验证器基类 — 所有专项验证器的公共接口。"""

from dataclasses import dataclass, field
from typing import Optional, Any


@dataclass
class ValidationResult:
    """一次验证的完整结果。"""
    passed: bool = False
    score: float = 0.0
    max_score: float = 25.0  # correctness 维度满分
    evidence: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: str = ""
    details: dict = field(default_factory=dict)

    def add_error(self, msg: str):
        self.errors.append(msg)
        self.passed = False

    def add_evidence(self, msg: str):
        self.evidence.append(msg)


class BaseValidator:
    """抽象验证器基类。

    子类只需要实现 validate() 方法，返回 ValidationResult。
    executor 调用时传入：任务的期望输出 + 实际收集的产物。
    """

    name: str = "base"
    description: str = ""

    def validate(
        self,
        expected: dict[str, Any],
        actual: dict[str, Any],
        artifacts: dict[str, str],
    ) -> ValidationResult:
        """执行验证。

        Args:
            expected: 任务的预期输出定义（来自 tasks.yaml success_criteria.checks）
            actual: 人工评分或自动提取的事实数据
            artifacts: 产物文件路径映射 {类型: 本地路径}

        Returns:
            ValidationResult: 验证结果
        """
        raise NotImplementedError

    def __repr__(self) -> str:
        return f"<Validator {self.name}>"

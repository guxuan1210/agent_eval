# orchestrator/validators/validate_exact_answer.py
"""任务 A/B 精确/模糊匹配验证器。"""

import re
from typing import Any

from orchestrator.validators.base_validator import BaseValidator, ValidationResult


class ExactAnswerValidator(BaseValidator):
    """精确答案验证器 — 适用于任务 A（精确检索）和 B（开放搜索验证）。"""

    name = "exact_answer"
    description = "精确/容差匹配验证：字符串标准化、数值容差、列表比对"

    def validate(
        self,
        expected: dict[str, Any],
        actual: dict[str, Any],
        artifacts: dict[str, str],
    ) -> ValidationResult:
        result = ValidationResult()

        for check in expected.get("checks", []):
            field = check["field"]
            rule = check.get("rule", "exact_match")
            expected_val = check.get("expected")

            if field not in actual:
                result.add_error(f"缺失字段: {field}")
                continue

            actual_val = actual[field]

            if rule == "exact_match":
                self._check_exact(result, field, expected_val, actual_val)
            elif rule == "tolerance_1_percent":
                self._check_tolerance(result, field, expected_val, actual_val, 0.01)
            elif rule == "tolerance_0_5_percent":
                self._check_tolerance(result, field, expected_val, actual_val, 0.005)
            elif rule == "list_match":
                self._check_list(result, field, expected_val, actual_val)
            elif rule == "fuzzy_match":
                self._check_fuzzy(result, field, expected_val, actual_val)
            else:
                result.add_error(f"未知验证规则: {rule}")

        if result.passed or not result.errors:
            result.passed = len(result.errors) == 0
        result.score = result.max_score * (
            1.0 - len(result.errors) / max(1, len(expected.get("checks", [])))
        )
        return result

    def _normalize(self, s: str) -> str:
        """标准化字符串：去首尾空格、统一内部分隔符、小写。"""
        return re.sub(r"\s+", " ", str(s).strip()).lower()

    def _check_exact(self, result: ValidationResult, field: str,
                     expected_val: Any, actual_val: Any):
        if isinstance(expected_val, (int, float)) and isinstance(actual_val, (int, float)):
            if abs(expected_val - actual_val) > 1e-9:
                result.add_error(
                    f"{field}: 期望 {expected_val}, 实际 {actual_val}"
                )
            else:
                result.add_evidence(f"{field}: 精确匹配 ✓")
        else:
            exp_norm = self._normalize(str(expected_val))
            act_norm = self._normalize(str(actual_val))
            if exp_norm != act_norm:
                result.add_error(
                    f"{field}: 期望 '{expected_val}', 实际 '{actual_val}'"
                )
            else:
                result.add_evidence(f"{field}: 精确匹配 ✓")

    def _check_tolerance(self, result: ValidationResult, field: str,
                         expected_val: Any, actual_val: Any, tol: float):
        try:
            exp = float(expected_val)
            act = float(actual_val)
            if exp == 0:
                ok = act == 0
            else:
                ok = abs(exp - act) / abs(exp) <= tol
            if ok:
                result.add_evidence(f"{field}: 容差内匹配 ✓ ({act} vs {exp})")
            else:
                result.add_error(
                    f"{field}: 超出容差 {tol*100}% — 期望 {exp}, 实际 {act}"
                )
        except (ValueError, TypeError):
            result.add_error(f"{field}: 无法转为数值比较")

    def _check_list(self, result: ValidationResult, field: str,
                    expected_val: Any, actual_val: Any):
        exp_list = expected_val if isinstance(expected_val, list) else [expected_val]
        act_list = actual_val if isinstance(actual_val, list) else [actual_val]
        exp_set = {self._normalize(str(x)) for x in exp_list}
        act_set = {self._normalize(str(x)) for x in act_list}
        missing = exp_set - act_set
        extra = act_set - exp_set
        if missing:
            result.add_error(f"{field}: 缺少项 — {missing}")
        if extra:
            result.add_evidence(f"{field}: 额外项 — {extra}")
        if not missing:
            result.add_evidence(f"{field}: 列表完全匹配 ✓")

    def _check_fuzzy(self, result: ValidationResult, field: str,
                     expected_val: Any, actual_val: Any):
        exp_norm = self._normalize(str(expected_val))
        act_norm = self._normalize(str(actual_val))
        # 简单子串匹配
        if exp_norm in act_norm or act_norm in exp_norm:
            result.add_evidence(f"{field}: 模糊匹配 ✓")
        else:
            # 计算 Jaccard 相似度（基于 2-gram）
            def ngrams(s, n=2):
                return {s[i:i+n] for i in range(len(s)-n+1)}
            exp_ng = ngrams(exp_norm)
            act_ng = ngrams(act_norm)
            if exp_ng or act_ng:
                jaccard = len(exp_ng & act_ng) / len(exp_ng | act_ng)
                if jaccard > 0.6:
                    result.add_evidence(f"{field}: 模糊匹配 ✓ (Jaccard={jaccard:.2f})")
                    return
            result.add_error(
                f"{field}: 不匹配 — 期望含 '{expected_val}', 实际 '{actual_val}'"
            )

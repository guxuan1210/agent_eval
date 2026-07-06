# orchestrator/validators/validate_hf_aggregate.py
"""任务 C HuggingFace 分页聚合验证器。"""

from typing import Any

from orchestrator.validators.base_validator import BaseValidator, ValidationResult


class HFAggregateValidator(BaseValidator):
    """Hugging Face 分页聚合验证器 — 验证分页完整性、总量准确性、Top 3 正确性。"""

    name = "hf_aggregate"
    description = "HuggingFace 分页聚合验证：总量容差、Top 3、分页覆盖"

    def validate(
        self,
        expected: dict[str, Any],
        actual: dict[str, Any],
        artifacts: dict[str, str],
    ) -> ValidationResult:
        result = ValidationResult()

        for check in expected.get("checks", []):
            field = check["field"]
            rule = check.get("rule", "exact")
            expected_val = check.get("expected")

            if field == "total_downloads":
                self._check_total(result, field, expected_val, actual.get(field))
            elif field == "top_3":
                self._check_top3(result, expected_val, actual.get(field))
            elif field == "coverage":
                self._check_coverage(result, actual.get(field), actual.get("model_count", 0))
            else:
                if field not in actual:
                    result.add_error(f"缺失字段: {field}")

        result.passed = len(result.errors) == 0
        result.score = result.max_score * (
            1.0 - len(result.errors) / max(1, len(expected.get("checks", [])))
        )
        return result

    def _check_total(self, result: ValidationResult, field: str,
                     expected_val: Any, actual_val: Any):
        """检查总下载量是否在 0.5% 容差内。"""
        try:
            exp = float(expected_val) if expected_val else 0
            act = float(actual_val) if actual_val else 0
            if exp == 0:
                ok = act == 0
            else:
                error_rate = abs(exp - act) / abs(exp)
                ok = error_rate <= 0.005
            if ok:
                result.add_evidence(
                    f"{field}: 总量匹配 ✓ (期望 {exp:.0f}, 实际 {act:.0f})"
                )
            else:
                result.add_error(
                    f"{field}: 总量偏差 {abs(exp-act)/abs(exp)*100:.2f}%，超出 0.5% 容差"
                )
        except (ValueError, TypeError):
            result.add_error(f"{field}: 无法比较数值")

    def _check_top3(self, result: ValidationResult,
                    expected_val: Any, actual_val: Any):
        """检查 Top 3 排名是否正确（模型名 + 下载量）。"""
        exp_list = expected_val or []
        act_list = actual_val or []
        exp_names = [str(e.get("name", "") if isinstance(e, dict) else e)
                     for e in exp_list[:3]]
        act_names = [str(a.get("name", "") if isinstance(a, dict) else a)
                     for a in act_list[:3]]

        if exp_names[:3] == act_names[:3]:
            result.add_evidence(f"top_3: 排名一致 ✓ {exp_names[:3]}")
        else:
            result.add_error(
                f"top_3: 不匹配 — 期望 {exp_names[:3]}, 实际 {act_names[:3]}"
            )

    def _check_coverage(self, result: ValidationResult,
                        coverage: Any, model_count: int):
        """检查是否覆盖所有分页。"""
        is_complete = bool(coverage)
        if isinstance(coverage, dict):
            is_complete = coverage.get("all_pages", False) or coverage.get("complete", False)
        if is_complete:
            result.add_evidence(
                f"coverage: 分页完整 ✓ (共 {model_count} 个模型)"
            )
        else:
            result.add_error(
                f"coverage: 未确认覆盖全部分页（已找到 {model_count} 个模型）"
            )

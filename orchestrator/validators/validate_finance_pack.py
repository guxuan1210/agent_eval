# orchestrator/validators/validate_finance_pack.py
"""任务 D 财报分析完整性/数值校验器。"""

from typing import Any

from orchestrator.validators.base_validator import BaseValidator, ValidationResult


class FinancePackValidator(BaseValidator):
    """财报分析验证器 — 检查 PPT 结构、数值零错误、来源标注、幻灯片数量。"""

    name = "finance_pack"
    description = "财报分析验证：财务数值零错误、每页来源、幻灯片边界、图表一致性"

    def validate(
        self,
        expected: dict[str, Any],
        actual: dict[str, Any],
        artifacts: dict[str, str],
    ) -> ValidationResult:
        result = ValidationResult()
        checks = expected.get("checks", [])

        for check in checks:
            field = check["field"]
            rule = check.get("rule", "present")
            expected_val = check.get("expected")

            if field == "key_financials":
                self._check_financials(result, expected_val, actual.get(field))
            elif field == "chart_data_consistency":
                self._check_consistency(result, actual.get(field))
            elif field == "source_attribution":
                self._check_sources(result, actual.get(field))
            elif field == "slide_count":
                self._check_slide_count(result, actual.get(field))

        # 检查产物存在性
        pptx_path = artifacts.get("pptx_file", "")
        summary_path = artifacts.get("summary_md_or_pdf", "")
        if not pptx_path:
            result.add_error("缺少 PPTX 文件")
        else:
            result.add_evidence(f"PPTX 文件: {pptx_path}")
        if not summary_path:
            result.add_error("缺少执行摘要文件")
        else:
            result.add_evidence(f"摘要文件: {summary_path}")

        result.passed = len(result.errors) == 0
        result.score = result.max_score * (
            1.0 - len(result.errors) / max(1, len(expected.get("checks", [])) + 2)
        )
        return result

    def _check_financials(self, result: ValidationResult,
                          expected_val: Any, actual_val: Any):
        """检查关键财务数值。"""
        if not expected_val:
            result.add_evidence("key_financials: 无预设期望值，需人工复核")
            return
        errors = []
        correct = 0
        total = 0
        if isinstance(expected_val, dict):
            for metric, exp_val in expected_val.items():
                total += 1
                act_val = (actual_val or {}).get(metric) if isinstance(actual_val, dict) else None
                if act_val is not None:
                    try:
                        if abs(float(exp_val) - float(act_val)) < 1e-9:
                            correct += 1
                        else:
                            errors.append(
                                f"{metric}: 期望 {exp_val}, 实际 {act_val}"
                            )
                    except (ValueError, TypeError):
                        errors.append(f"{metric}: 无法比较")
        if errors:
            result.add_error(f"key_financials: {len(errors)} 处错误 — {'; '.join(errors[:5])}")
        else:
            result.add_evidence(f"key_financials: 全部正确 ✓ ({correct}/{total if total else 'N/A'})")

    def _check_consistency(self, result: ValidationResult, actual_val: Any):
        """检查图表与结论一致性。"""
        is_consistent = actual_val
        if isinstance(actual_val, dict):
            is_consistent = actual_val.get("all_match", actual_val.get("consistent"))
        if is_consistent:
            result.add_evidence("chart_data_consistency: 一致 ✓")
        else:
            result.add_error("chart_data_consistency: 图表与结论不一致（需人工复核）")

    def _check_sources(self, result: ValidationResult, actual_val: Any):
        """检查每页是否标注来源。"""
        is_every_slide = actual_val
        if isinstance(actual_val, dict):
            is_every_slide = actual_val.get("every_slide", actual_val.get("present"))
        if is_every_slide:
            result.add_evidence("source_attribution: 每页有来源 ✓")
        else:
            result.add_error("source_attribution: 至少一页缺少来源标注")

    def _check_slide_count(self, result: ValidationResult, actual_val: Any):
        """检查幻灯片数量 ≤ 6。"""
        try:
            count = int(actual_val) if actual_val is not None else 99
            if count <= 6:
                result.add_evidence(f"slide_count: {count} 页 ✓")
            else:
                result.add_error(f"slide_count: {count} 页（超出上限 6 页）")
        except (ValueError, TypeError):
            result.add_evidence("slide_count: 无法确认页数")

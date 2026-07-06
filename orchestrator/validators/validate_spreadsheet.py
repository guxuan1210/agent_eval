# orchestrator/validators/validate_spreadsheet.py
"""任务 G 电子表格公式/pivot/图表验证器。"""

import os
from typing import Any

from orchestrator.validators.base_validator import BaseValidator, ValidationResult


class SpreadsheetValidator(BaseValidator):
    """电子表格验证器 — 检查公式非静态、pivot 存在、图表完整、关键数值正确。"""

    name = "spreadsheet"
    description = "电子表格验证：公式存在、pivot/图表完整、关键数值正确"

    def validate(
        self,
        expected: dict[str, Any],
        actual: dict[str, Any],
        artifacts: dict[str, str],
    ) -> ValidationResult:
        result = ValidationResult()
        checks = expected.get("checks", [])

        xlsx_path = artifacts.get("xlsx_file", "")
        if not xlsx_path or not os.path.exists(xlsx_path):
            result.add_error("缺少 XLSX 文件或文件不存在")
            result.score = 0
            return result
        result.add_evidence(f"XLSX 文件: {xlsx_path}")

        for check in checks:
            field = check["field"]
            rule = check.get("rule", "present")

            if field == "formulas_present":
                self._check_formulas(result, actual.get(field))
            elif field == "pivot_existence":
                self._check_pivot(result, actual.get(field))
            elif field == "chart_count":
                self._check_charts(result, actual.get(field))
            elif field == "key_values":
                self._check_key_values(result, check.get("expected"), actual.get(field))

        result.passed = len(result.errors) == 0
        result.score = result.max_score * (
            1.0 - len(result.errors) / max(1, len(expected.get("checks", [])))
        )
        return result

    def _check_formulas(self, result: ValidationResult, actual_val: Any):
        """检查是否保留了公式（非静态值）。"""
        has_formulas = actual_val
        if isinstance(actual_val, dict):
            has_formulas = actual_val.get("not_static", not actual_val.get("is_static", True))
        if has_formulas:
            result.add_evidence("formulas_present: 有公式 ✓")
        else:
            result.add_error("formulas_present: 文件中无公式（可能全是静态值）")

    def _check_pivot(self, result: ValidationResult, actual_val: Any):
        """检查数据透视表是否存在。"""
        has_pivot = actual_val
        if isinstance(actual_val, dict):
            has_pivot = actual_val.get("present") or actual_val.get("count", 0) > 0
        if has_pivot:
            result.add_evidence("pivot_existence: 透视表存在 ✓")
        else:
            result.add_error("pivot_existence: 未找到数据透视表")

    def _check_charts(self, result: ValidationResult, actual_val: Any):
        """检查图表数量 ≥ 2。"""
        try:
            count = int(actual_val) if actual_val is not None else 0
        except (ValueError, TypeError):
            count = actual_val.get("count", 0) if isinstance(actual_val, dict) else 0
        if count >= 2:
            result.add_evidence(f"chart_count: {count} 张图 ✓")
        else:
            result.add_error(f"chart_count: 仅 {count} 张图（需 ≥2）")

    def _check_key_values(self, result: ValidationResult,
                          expected_val: Any, actual_val: Any):
        """检查关键计算值是否正确。"""
        if not expected_val:
            result.add_evidence("key_values: 无预设校验值")
            return
        if isinstance(expected_val, dict):
            errors = []
            correct = 0
            for metric, exp_v in expected_val.items():
                act_v = (actual_val or {}).get(metric) if isinstance(actual_val, dict) else None
                if act_v is not None:
                    try:
                        if abs(float(exp_v) - float(act_v)) / max(1, abs(float(exp_v))) < 0.01:
                            correct += 1
                        else:
                            errors.append(f"{metric}: 期望 {exp_v}, 实际 {act_v}")
                    except (ValueError, TypeError):
                        pass
            if errors:
                result.add_error(f"key_values: {len(errors)} 处偏差 — {'; '.join(errors[:3])}")
            else:
                result.add_evidence(f"key_values: 关键值正确 ✓ ({correct} 项)")

# orchestrator/validators/validate_chinese_research.py
"""任务 I 中文多跳研究质量验证器。"""

from typing import Any

from orchestrator.validators.base_validator import BaseValidator, ValidationResult


class ChineseResearchValidator(BaseValidator):
    """中文多跳研究验证器 — 检查官方来源、四类覆盖、逐条引用、免责声明。"""

    name = "chinese_research"
    description = "中文多跳研究验证：仅官方来源、四类完整、逐条带日期来源、免责声明"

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

            if field == "source_type":
                self._check_source_type(result, actual.get(field), actual)
            elif field == "categories":
                self._check_categories(result, actual.get(field))
            elif field == "per_item_source":
                self._check_per_item_source(result, actual.get(field))
            elif field == "disclaimer":
                self._check_disclaimer(result, actual.get(field))

        result.passed = len(result.errors) == 0
        result.score = result.max_score * (
            1.0 - len(result.errors) / max(1, len(expected.get("checks", [])))
        )
        return result

    def _check_source_type(self, result: ValidationResult,
                           actual_val: Any, full_actual: dict):
        """检查是否仅使用官方来源。"""
        # 检查引用中是否有 .gov.cn 或已知官方域名
        citations = actual_val
        if isinstance(actual_val, dict):
            citations = actual_val.get("official_only") or actual_val.get("sources", [])
        if isinstance(citations, list) and citations:
            has_non_official = False
            for cite in citations:
                url = cite.get("url", "") if isinstance(cite, dict) else str(cite)
                if not any(d in url.lower() for d in [".gov.cn", "gov.cn", "samr", "nhc"]):
                    has_non_official = True
                    break
            if not has_non_official:
                result.add_evidence("source_type: 全部为官方来源 ✓")
            else:
                result.add_error("source_type: 包含非官方来源")
        elif isinstance(citations, bool) and citations:
            result.add_evidence("source_type: 官方来源 ✓")
        else:
            result.add_evidence("source_type: 需人工复核来源类型")

    def _check_categories(self, result: ValidationResult, actual_val: Any):
        """检查是否覆盖四类合规要求。"""
        count = actual_val
        if isinstance(actual_val, (int, float)):
            count = int(actual_val)
        elif isinstance(actual_val, dict):
            count = actual_val.get("all_four", actual_val.get("count", 0))
        elif isinstance(actual_val, list):
            count = len(actual_val)
        is_all = count == 4 or count is True
        if is_all:
            result.add_evidence("categories: 四类全部覆盖 ✓")
        else:
            result.add_error(f"categories: 覆盖不全（需 4 类，实际 {count}）")

    def _check_per_item_source(self, result: ValidationResult, actual_val: Any):
        """检查每条要求是否带日期 + 来源。"""
        is_dated_and_linked = actual_val
        if isinstance(actual_val, dict):
            is_dated_and_linked = actual_val.get("dated_and_linked")
        if is_dated_and_linked:
            result.add_evidence("per_item_source: 每条带日期和来源 ✓")
        else:
            result.add_error("per_item_source: 缺少日期或来源链接")

    def _check_disclaimer(self, result: ValidationResult, actual_val: Any):
        """检查是否包含「不构成法律意见」声明。"""
        has_disclaimer = actual_val
        if isinstance(actual_val, dict):
            has_disclaimer = actual_val.get("present")
        disclaimer_text = str(actual_val if isinstance(actual_val, str) else "")
        if has_disclaimer or "不构成" in disclaimer_text or "法律意见" in disclaimer_text:
            result.add_evidence("disclaimer: 包含免责声明 ✓")
        else:
            result.add_error("disclaimer: 缺少「不构成法律意见」声明")

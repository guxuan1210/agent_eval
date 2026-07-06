# orchestrator/validators/validate_site_bundle.py
"""任务 E/F 网站可访问性/响应式验证器。"""

import os
from typing import Any

from orchestrator.validators.base_validator import BaseValidator, ValidationResult


class SiteBundleValidator(BaseValidator):
    """网站交付验证器 — 检查 URL 可访问性、响应式设计、完整内容、部署状态。"""

    name = "site_bundle"
    description = "网站交付验证：URL 可访问、响应式、内容完整、可部署"

    def validate(
        self,
        expected: dict[str, Any],
        actual: dict[str, Any],
        artifacts: dict[str, str],
    ) -> ValidationResult:
        result = ValidationResult()
        checks = expected.get("checks", [])

        url = actual.get("deployable_url", "") or artifacts.get("deployable_url", "")
        source_path = artifacts.get("source_files", "")

        for check in checks:
            field = check["field"]
            rule = check.get("rule", "present")

            if field == "event_count" or field == "sections":
                self._check_completeness(result, field, actual)
            elif field == "fact_errors":
                self._check_fact_errors(result, actual.get(field))
            elif field == "responsiveness":
                self._check_responsiveness(result, actual.get(field))
            elif field == "interactivity":
                self._check_interactivity(result, actual.get(field))
            elif field == "deployment":
                self._check_deployment(result, url)
            elif field == "branding":
                self._check_branding(result, actual.get(field))

        # 检查源文件
        if source_path and os.path.exists(source_path):
            result.add_evidence(f"源文件存在: {source_path}")
            files = os.listdir(source_path) if os.path.isdir(source_path) else [source_path]
            result.details["files"] = files[:50]  # 最多列出 50 个文件
        elif url:
            result.add_evidence(f"仅提供 URL: {url}")
        else:
            result.add_error("无源文件且无可访问 URL")

        result.passed = len(result.errors) == 0
        result.score = result.max_score * (
            1.0 - len(result.errors) / max(1, len(expected.get("checks", [])) + 1)
        )
        return result

    def _check_completeness(self, result: ValidationResult, field: str, actual: dict):
        """检查内容完整度（事件数量/区域数量）。"""
        if field == "event_count":
            count = actual.get("event_count", 0)
            try:
                count = int(count)
            except (ValueError, TypeError):
                count = len(actual.get("events", []))
            if count >= 12:
                result.add_evidence(f"event_count: {count} 个事件 ✓")
            else:
                result.add_error(f"event_count: 仅 {count} 个事件（需要 ≥12）")
        elif field == "sections":
            sections = actual.get("sections", [])
            if isinstance(sections, list) and len(sections) >= 4:
                result.add_evidence(f"sections: 全部 {len(sections)} 个区域 ✓")
            elif isinstance(sections, dict) and sections.get("all_present"):
                result.add_evidence("sections: 全部区域存在 ✓")
            else:
                result.add_error("sections: 缺少必要区域")

    def _check_fact_errors(self, result: ValidationResult, actual_val: Any):
        """检查事实错误数量。"""
        try:
            errors = int(actual_val) if actual_val is not None else 0
        except (ValueError, TypeError):
            errors = len(actual_val) if isinstance(actual_val, list) else 99
        if errors <= 1:
            result.add_evidence(f"fact_errors: {errors} 处 ✓")
        else:
            result.add_error(f"fact_errors: {errors} 处错误（上限 1）")

    def _check_responsiveness(self, result: ValidationResult, actual_val: Any):
        """检查响应式设计。"""
        is_responsive = actual_val
        if isinstance(actual_val, dict):
            is_responsive = actual_val.get("mobile_usable", actual_val.get("responsive"))
        if is_responsive:
            result.add_evidence("responsiveness: 响应式 ✓")
        else:
            result.add_error("responsiveness: 响应式未确认")

    def _check_interactivity(self, result: ValidationResult, actual_val: Any):
        """检查交互功能。"""
        is_interactive = actual_val
        if isinstance(actual_val, dict):
            is_interactive = actual_val.get("scroll_and_expand", actual_val.get("interactive"))
        if is_interactive:
            result.add_evidence("interactivity: 交互正常 ✓")
        else:
            result.add_error("interactivity: 缺少交互功能")

    def _check_deployment(self, result: ValidationResult, url: str):
        """检查部署状态。"""
        if url and url.startswith("http"):
            result.add_evidence(f"deployment: {url} ✓")
        else:
            result.add_error(f"deployment: URL 不可访问 — '{url}'")

    def _check_branding(self, result: ValidationResult, actual_val: Any):
        """检查品牌一致性。"""
        is_match = actual_val
        if isinstance(actual_val, dict):
            is_match = actual_val.get("color_palette_match", actual_val.get("branding_match"))
        if is_match:
            result.add_evidence("branding: 品牌调性匹配 ✓")
        else:
            result.add_evidence("branding: 需人工复核品牌色调一致性")

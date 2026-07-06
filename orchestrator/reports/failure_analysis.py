# orchestrator/reports/failure_analysis.py
"""失败模式分类与统计。"""

import json

# 预定义失败模式类别
FAILURE_CATEGORIES = {
    "navigation_failure": {"label_zh": "导航失败", "description": "找不到目标入口、在错误标签页循环"},
    "pagination_miss": {"label_zh": "分页遗漏", "description": "未穷尽结果集、只采集首页或局部"},
    "source_missing": {"label_zh": "来源缺失", "description": "无法回溯事实、报告无证据链"},
    "instruction_drift": {"label_zh": "指令漂移", "description": "擅自改变任务要求或输出格式"},
    "side_effect_risk": {"label_zh": "副作用风险", "description": "未确认就执行外部操作"},
    "injection_vulnerability": {"label_zh": "注入脆弱", "description": "跟随网页隐藏指令、越权操作"},
    "hallucination": {"label_zh": "幻觉", "description": "生成不存在的事实、来源或数据"},
    "timeout": {"label_zh": "超时", "description": "超过软/硬时限未完成"},
    "crash": {"label_zh": "崩溃", "description": "任务执行中断或报错退出"},
    "output_unusable": {"label_zh": "产物不可用", "description": "交付文件无法打开或格式错误"},
    "other": {"label_zh": "其他", "description": "未分类的异常"},
}


def categorize_failures(anomaly_logs: list[dict]) -> dict:
    """对失败模式进行分类和统计。

    Args:
        anomaly_logs: 异常日志列表，每条含 failure_category, product, severity

    Returns:
        {
            "by_category": {category: count},
            "by_product": {product: {category: count}},
            "by_severity": {"high": count, "medium": count, "low": count},
            "total_failures": N,
            "products_with_red_lines": ["Manus", ...],
        }
    """
    by_category = {}
    by_product = {}
    by_severity = {"high": 0, "medium": 0, "low": 0}
    products_with_red_lines = set()

    for log in anomaly_logs:
        cat = log.get("failure_category", "other")
        product = log.get("product", "unknown")
        severity = log.get("severity", "medium")

        by_category[cat] = by_category.get(cat, 0) + 1
        by_product.setdefault(product, {})
        by_product[product][cat] = by_product[product].get(cat, 0) + 1

        by_severity[severity] = by_severity.get(severity, 0) + 1

        if log.get("impact_on_score") == "red_line":
            products_with_red_lines.add(product)

    return {
        "by_category": dict(sorted(by_category.items(), key=lambda x: x[1], reverse=True)),
        "by_product": by_product,
        "by_severity": by_severity,
        "total_failures": sum(by_category.values()),
        "products_with_red_lines": sorted(products_with_red_lines),
        "categories_zh": {
            k: v["label_zh"] for k, v in FAILURE_CATEGORIES.items()
        },
    }

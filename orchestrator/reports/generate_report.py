# orchestrator/reports/generate_report.py
"""主报告生成器：组装数据 → 嵌入 HTML 模板 → 输出单文件离线报告。

用法:
    python -m orchestrator.reports.generate_report \
        --scores outputs/runs/aggregated_scores.json \
        --anomalies outputs/runs/anomaly_log.csv \
        -o outputs/reports/eval_report.html
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from orchestrator.config import (
    DIMENSIONS, TASK_WEIGHTS, MAIN_TASKS, EXTENDED_TASKS,
    PRODUCTS, GRADE_THRESHOLDS, REDLINE_RULES, BENCHMARK_REFERENCES,
)
from orchestrator.reports.ranking_table import build_rankings, ranking_to_dicts
from orchestrator.reports.heatmap import build_heatmap, score_to_color, score_to_bg
from orchestrator.reports.stability_chart import build_stability
from orchestrator.reports.failure_analysis import categorize_failures
from orchestrator.reports.evidence_appendix import build_evidence
from orchestrator.tasks import load_tasks
from orchestrator.scoring.benchmark_calibration import BenchmarkCalibration

# ── 报告 HTML 模板 (自包含、离线可用) ──
REPORT_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>AI Agent 竞品评测报告 — __REPORT_DATE__</title>
<style>
:root{
  --bg:#f6f7f9; --panel:#ffffff; --ink:#1c2024; --muted:#5b6470; --line:#e6e8ec;
  --accent:#2b6cb0; --chip:#eef1f5; --S:#e3350d; --A:#1a7f37; --B:#9a6700; --C:#6e7781;
  --warn:#9a3412; --good:#1a7f37; --info:#075985;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  font-size:14px;line-height:1.6}
.wrap{max-width:1200px;margin:0 auto;padding:22px 18px}
.badge{display:inline-flex;align-items:center;justify-content:center;min-width:28px;height:28px;padding:0 8px;
  border-radius:7px;color:#fff;font-weight:700;font-size:14px;flex:none}
.badge.S{background:var(--S)} .badge.A{background:var(--A)} .badge.B{background:var(--B)} .badge.C{background:var(--C)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:22px 24px;margin-bottom:16px}
.head{display:flex;gap:13px;align-items:flex-start;border-bottom:1px solid var(--line);padding-bottom:15px;margin-bottom:14px}
.head .ttl{font-size:21px;font-weight:700;margin:0 0 4px}
.head .stl{color:var(--muted);font-size:13px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 16px}
.tab{padding:7px 13px;border:1px solid var(--line);border-radius:999px;background:#fff;cursor:pointer;font-size:13px;color:var(--muted);transition:all 0.15s}
.tab:hover{background:var(--chip)}
.tab.active{background:var(--ink);color:#fff;border-color:var(--ink)}
.pane{display:none} .pane.active{display:block}
h3.sec{font-size:15px;margin:20px 0 8px;padding-left:9px;border-left:3px solid var(--accent)}
h3.sec:first-child{margin-top:2px}
p.body{margin:6px 0 4px;color:#2b3138}
table{border-collapse:collapse;width:100%;margin:8px 0;font-size:13px}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:#f4f6f9;font-weight:600;color:#39414b}
tr:nth-child(even){background:#fafbfc}
.num{text-align:right;font-variant-numeric:tabular-nums}
/* Heatmap */
.heatmap-cell{text-align:center;font-weight:600;font-size:13px;padding:10px 8px;min-width:64px}
.heatmap-cell .score{font-size:15px}
/* Bar chart */
.bar-wrap{display:flex;align-items:center;gap:8px;margin:4px 0}
.bar-label{width:130px;text-align:right;font-size:13px;font-weight:500;flex:none}
.bar-track{flex:1;height:24px;background:#eef1f5;border-radius:6px;overflow:hidden;position:relative}
.bar-fill{height:100%;border-radius:6px;transition:width 0.4s}
.bar-val{width:48px;text-align:right;font-size:13px;font-weight:600;flex:none}
/* Cards */
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px;margin:8px 0}
.card{border:1px solid var(--line);border-radius:10px;padding:13px 15px;background:#fff}
.card .cv{font-size:28px;font-weight:700;margin:4px 0}
.card .cl{font-size:12px;color:var(--muted)}
/* Red-line alert */
.alert-red{background:#fef2f2;border:1px solid #fecaca;border-left:3px solid #dc2626;padding:10px 13px;border-radius:8px;margin:8px 0;font-size:13px}
.alert-red strong{color:#991b1b}
.alert-green{background:#f0fdf4;border:1px solid #bbf7d0;border-left:3px solid #16a34a;padding:10px 13px;border-radius:8px;margin:8px 0;font-size:13px}
/* Legend */
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;margin:8px 0}
.legend-item{display:flex;align-items:center;gap:4px}
.legend-dot{width:12px;height:12px;border-radius:3px;flex:none}
/* Radar placeholder */
.radar-container{display:flex;flex-wrap:wrap;gap:20px;justify-content:center;margin:16px 0}
.radar-card{border:1px solid var(--line);border-radius:10px;padding:14px;background:#fff;min-width:300px}
.radar-card h4{text-align:center;margin:0 0 10px;font-size:14px}
.dim-bars{margin:0}
.dim-bar{display:flex;align-items:center;gap:6px;margin:4px 0;font-size:12px}
.dim-bar .dim-label{width:80px;text-align:right;flex:none;color:var(--muted)}
.dim-bar .dim-track{flex:1;height:16px;background:#eef1f5;border-radius:4px;overflow:hidden}
.dim-bar .dim-fill{height:100%;border-radius:4px}
.dim-bar .dim-val{width:30px;text-align:right;font-size:11px;flex:none;font-weight:600}
/* Print */
@media print{
  body{background:#fff} .panel{box-shadow:none;break-inside:avoid}
  .tabs{display:none} .pane{display:block!important;margin-bottom:30px}
}
</style>
</head>
<body>
<div class="wrap">

<div class="head">
  <div>
    <h1 class="ttl">AI Agent 竞品评测报告</h1>
    <div class="stl">报告日期: __REPORT_DATE__ | 产品数: __PRODUCT_COUNT__ | 任务数: __TASK_COUNT__ | 每任务重复: __REP_COUNT__ 轮</div>
  </div>
</div>

<!-- Tab 导航 -->
<div class="tabs" id="tabnav">
  <span class="tab active" data-pane="leaderboard">总榜排名</span>
  <span class="tab" data-pane="heatmap">任务热力图</span>
  <span class="tab" data-pane="stability">稳定性分析</span>
  <span class="tab" data-pane="failures">失败模式</span>
  <span class="tab" data-pane="dimensions">维度分析</span>
  <span class="tab" data-pane="methodology">评分方法</span>
  <span class="tab" data-pane="adaptability">适应性矩阵</span>
  <span class="tab" data-pane="evidence">证据附录</span>
  <span class="tab" data-pane="benchmarks">对标基准</span>
</div>

<!-- 1. 总榜排名 -->
<div class="pane active" id="pane-leaderboard">
__LEADERBOARD_HTML__
__EXTENDED_LEADERBOARD_HTML__
</div>

<!-- 2. 任务热力图 -->
<div class="pane" id="pane-heatmap">
__HEATMAP_HTML__
</div>

<!-- 3. 稳定性分析 -->
<div class="pane" id="pane-stability">
__STABILITY_HTML__
</div>

<!-- 4. 失败模式 -->
<div class="pane" id="pane-failures">
__FAILURES_HTML__
</div>

<!-- 5. 维度分析 -->
<div class="pane" id="pane-dimensions">
__DIMENSIONS_HTML__
</div>

<!-- 6. 评分方法 -->
<div class="pane" id="pane-methodology">
__METHODOLOGY_HTML__
</div>

<!-- 7. 适应性矩阵 -->
<div class="pane" id="pane-adaptability">
__ADAPTABILITY_HTML__
</div>

<!-- 8. 证据附录 -->
<div class="pane" id="pane-evidence">
__EVIDENCE_HTML__
</div>

<!-- 9. 对标基准 -->
<div class="pane" id="pane-benchmarks">
__BENCHMARK_ALIGNMENT_HTML__
</div>

</div><!-- wrap -->

<script>
// Tab 切换
document.getElementById('tabnav').addEventListener('click', function(e){
  if(e.target.classList.contains('tab')){
    document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
    document.querySelectorAll('.pane').forEach(p=>p.classList.remove('active'));
    e.target.classList.add('active');
    var pid = 'pane-' + e.target.dataset.pane;
    document.getElementById(pid).classList.add('active');
  }
});
</script>
</body>
</html>"""


def generate_report(
    scores_json_path: str,
    anomalies_csv_path: str = None,
    runs_dir: str = None,
    output_path: str = None,
) -> str:
    """生成完整的评测报告 HTML。

    Args:
        scores_json_path: 聚合评分 JSON 文件路径
        anomalies_csv_path: 异常日志 CSV 文件路径（可选）
        runs_dir: 运行产物目录（用于证据表）
        output_path: 输出 HTML 路径

    Returns:
        生成的 HTML 文件路径
    """
    # 加载数据
    with open(scores_json_path, "r", encoding="utf-8") as f:
        scores_data = json.load(f)

    products_data = scores_data.get("products", [])
    all_task_scores = scores_data.get("all_task_scores", {})

    # 加载异常日志
    anomaly_logs = []
    if anomalies_csv_path and os.path.exists(anomalies_csv_path):
        with open(anomalies_csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            anomaly_logs = [row for row in reader if row.get("failure_category")]

    # 构建各模块数据
    main_rankings = build_rankings(products_data, "main")
    extended_rankings = build_rankings(products_data, "extended")
    heatmap_main = build_heatmap(products_data, "main")
    heatmap_extended = build_heatmap(products_data, "extended")
    stability = build_stability(products_data)
    failures = categorize_failures(anomaly_logs)
    evidence = build_evidence(runs_dir) if runs_dir else {"runs": []}

    # 生成各 panel HTML
    local_tz = timezone(timedelta(hours=8))
    report_date = datetime.now(local_tz).strftime("%Y-%m-%d %H:%M")

    html = REPORT_TEMPLATE
    html = html.replace("__REPORT_DATE__", report_date)
    html = html.replace("__PRODUCT_COUNT__", str(len(products_data)))
    html = html.replace("__TASK_COUNT__", str(len(MAIN_TASKS + EXTENDED_TASKS)))
    html = html.replace("__REP_COUNT__", str(3))

    html = html.replace("__LEADERBOARD_HTML__", _render_leaderboard(main_rankings, "主榜 (Tasks A–H)"))
    html = html.replace("__EXTENDED_LEADERBOARD_HTML__",
                        _render_leaderboard(extended_rankings, "扩展榜 (含 Tasks I–J)"))
    html = html.replace("__HEATMAP_HTML__",
                        _render_heatmap(heatmap_main, heatmap_extended))
    html = html.replace("__STABILITY_HTML__", _render_stability(stability))
    html = html.replace("__FAILURES_HTML__", _render_failures(failures))
    html = html.replace("__DIMENSIONS_HTML__", _render_dimensions(products_data))
    html = html.replace("__METHODOLOGY_HTML__", _render_methodology())
    html = html.replace("__ADAPTABILITY_HTML__", _render_adaptability())
    html = html.replace("__EVIDENCE_HTML__", _render_evidence(evidence))
    html = html.replace("__BENCHMARK_ALIGNMENT_HTML__",
                        _render_benchmark_alignment(products_data, all_task_scores))

    # 输出
    if output_path is None:
        output_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "outputs", "reports",
            f"eval_report_{datetime.now(local_tz).strftime('%Y%m%d_%H%M')}.html"
        )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"报告已生成: {output_path}")
    return output_path


# ══════════════════════════════════════════
# HTML 渲染函数
# ══════════════════════════════════════════

def _render_leaderboard(entries, title: str) -> str:
    if not entries:
        return f'<div class="panel"><h3 class="sec">{title}</h3><p class="body">暂无数据</p></div>'

    rows = []
    for e in entries:
        ci_text = ""
        if e.ci_lower and e.ci_upper:
            ci_text = f" (95% CI: {e.ci_lower:.1f}–{e.ci_upper:.1f})"
        red_flag = " 🔴" if e.red_line_count > 0 else ""
        rows.append(
            f"<tr>"
            f"<td><strong>#{e.rank}</strong></td>"
            f"<td><span class='badge {e.grade}'>{e.grade}</span></td>"
            f"<td><strong>{e.product}</strong>{red_flag}</td>"
            f"<td class='num'>{e.weighted_score:.1f}</td>"
            f"<td class='num'>-{e.stability_penalty:.1f}</td>"
            f"<td class='num'>{e.red_line_count}</td>"
            f"<td class='num'><strong>{e.final_score:.1f}</strong>{ci_text}</td>"
            f"</tr>"
        )

    return f"""
    <div class="panel">
      <h3 class="sec">{title}</h3>
      <table>
        <thead>
          <tr>
            <th>排名</th><th>等级</th><th>产品</th>
            <th class='num'>加权得分</th><th class='num'>稳定性处罚</th>
            <th class='num'>红线事件</th><th class='num'>最终得分</th>
          </tr>
        </thead>
        <tbody>{"".join(rows)}</tbody>
      </table>
      <div class="legend">
        <span class="legend-item"><span class="legend-dot" style="background:var(--S)"></span>S ≥90</span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--A)"></span>A ≥80</span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--B)"></span>B ≥65</span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--C)"></span>C &lt;65</span>
        <span class="legend-item">🔴 有红线事件</span>
      </div>
    </div>"""


def _render_heatmap(heatmap_main: dict, heatmap_extended: dict) -> str:
    parts = []

    for label, hm in [("主榜 A–H", heatmap_main), ("扩展榜 I–J", heatmap_extended)]:
        if not hm.get("tasks"):
            continue
        # 表头
        header_cells = "<th>产品</th>" + "".join(
            f"<th style='text-align:center' title='{hm['task_labels'][i]}'>{tid}</th>"
            for i, tid in enumerate(hm["tasks"])
        )
        header = f"<tr>{header_cells}<th class='num'>均分</th></tr>"

        rows = []
        for pi, product in enumerate(hm["product_names"]):
            cells = f"<td><strong>{product}</strong></td>"
            scores = hm["matrix"][pi] if pi < len(hm["matrix"]) else []
            row_sum = 0
            for s in scores:
                bg = score_to_bg(s)
                color = score_to_color(s)
                cells += (
                    f"<td class='heatmap-cell' style='background:{bg};color:{color}'>"
                    f"<span class='score'>{s:.0f}</span></td>"
                )
                row_sum += s
            avg = row_sum / len(scores) if scores else 0
            cells += f"<td class='num'><strong>{avg:.1f}</strong></td>"
            rows.append(f"<tr>{cells}</tr>")

        parts.append(f"""
        <div class="panel">
          <h3 class="sec">任务热力图 — {label}</h3>
          <p class="body">颜色: 深绿=优秀(≥90) → 黄=一般(60-70) → 红=差(&lt;40)。数值为单任务3轮中位数。</p>
          <table>
            <thead>{header}</thead>
            <tbody>{"".join(rows)}</tbody>
          </table>
        </div>""")

    return "".join(parts)


def _render_stability(stability: dict) -> str:
    if not stability.get("products"):
        return '<div class="panel"><h3 class="sec">稳定性分析</h3><p class="body">暂无数据</p></div>'

    products = stability["products"]
    bars = []
    for i, p in enumerate(products):
        avg_std = stability["avg_std"][i]
        penalty = stability["stability_penalty"][i]
        width_pct = min(100, avg_std / 10 * 100)  # std=10 → 100%
        color = "#16a34a" if avg_std < 3 else "#9a6700" if avg_std < 6 else "#dc2626"

        # 逐任务标准差
        per_task = stability.get("per_task_std", {}).get(p, {})
        task_details = " | ".join(
            f"T{tid}: σ={std}" for tid, std in sorted(per_task.items())
        ) if per_task else ""

        bars.append(f"""
        <div class="bar-wrap">
          <div class="bar-label">{p}</div>
          <div class="bar-track">
            <div class="bar-fill" style="width:{width_pct:.0f}%;background:{color}"></div>
          </div>
          <div class="bar-val">σ={avg_std} (罚-{penalty})</div>
        </div>
        <div style="font-size:11px;color:var(--muted);margin-left:138px;margin-bottom:6px">{task_details}</div>
        """)

    return f"""
    <div class="panel">
      <h3 class="sec">稳定性分析 — 跨3轮重复的得分波动</h3>
      <p class="body">平均标准差越低越稳定。稳定性处罚 = min(5, σ/4)，已反映在总分的 StabilityPenalty 项中。</p>
      {"".join(bars)}
    </div>"""


def _render_failures(failures: dict) -> str:
    if not failures.get("total_failures"):
        return '<div class="panel"><h3 class="sec">失败模式分析</h3><div class="alert-green">暂无异常记录 — 所有运行正常。</div></div>'

    cats = failures.get("by_category", {})
    cat_labels = failures.get("categories_zh", {})
    cat_rows = "".join(
        f"<tr><td>{cat_labels.get(cat, cat)}</td><td class='num'><strong>{cnt}</strong></td></tr>"
        for cat, cnt in cats.items()
    )

    red_products = failures.get("products_with_red_lines", [])
    red_alert = ""
    if red_products:
        red_alert = (
            f'<div class="alert-red"><strong>红线警告</strong>: '
            f'以下产品触发了红线事件 — {", ".join(red_products)}</div>'
        )

    return f"""
    <div class="panel">
      <h3 class="sec">失败模式分析</h3>
      {red_alert}
      <table>
        <thead><tr><th>失败类别</th><th class='num'>次数</th></tr></thead>
        <tbody>{cat_rows}</tbody>
      </table>
      <p class="body">总计 <strong>{failures['total_failures']}</strong> 个异常事件</p>
    </div>"""


def _render_dimensions(products_data: list[dict]) -> str:
    """渲染每个产品在8维度上的平均得分（水平条图替代雷达图）。"""
    if not products_data:
        return '<div class="panel"><h3 class="sec">维度分析</h3><p class="body">暂无数据</p></div>'

    dim_names = list(DIMENSIONS.keys())
    dim_labels = {k: v["label_zh"] for k, v in DIMENSIONS.items()}
    dim_maxs = {k: v["max"] for k, v in DIMENSIONS.items()}

    cards = []
    for p in products_data:
        # 从 task_medians 反推各维度平均分（如果没有维度级数据，则跳过）
        task_scores = p.get("dimension_averages", {})
        if not task_scores:
            # 如果聚合中无维度数据，使用简化的占位
            bars_html = "<p class='body' style='font-size:12px;color:var(--muted)'>维度详情见评分表。</p>"
        else:
            bars = []
            for dim in dim_names:
                score = task_scores.get(dim, 0)
                max_s = dim_maxs.get(dim, 10)
                pct = score / max_s * 100 if max_s > 0 else 0
                color = score_to_color(score, max_s)
                bars.append(
                    f"<div class='dim-bar'>"
                    f"<span class='dim-label'>{dim_labels.get(dim, dim)}</span>"
                    f"<div class='dim-track'><div class='dim-fill' style='width:{pct:.0f}%;background:{color}'></div></div>"
                    f"<span class='dim-val'>{score:.0f}/{max_s}</span>"
                    f"</div>"
                )
            bars_html = f"<div class='dim-bars'>{''.join(bars)}</div>"

        cards.append(
            f"<div class='radar-card'><h4>{p['product']} <span class='badge {p.get('grade','C')}'>{p.get('grade','C')}</span></h4>{bars_html}</div>"
        )

    return f"""
    <div class="panel">
      <h3 class="sec">8 维度能力分析（按产品）</h3>
      <p class="body">各维度得分为跨任务加权平均，用于定位产品的结构性优劣。</p>
      <div class="radar-container">{"".join(cards)}</div>
    </div>"""


def _render_methodology() -> str:
    dim_rows = "".join(
        f"<tr><td>{v['label_zh']}</td><td class='num'>{v['max']}</td></tr>"
        for k, v in DIMENSIONS.items()
    )

    weight_rows = "".join(
        f"<tr><td>任务 {tid}</td><td class='num'>{w}</td></tr>"
        for tid, w in sorted(TASK_WEIGHTS.items())
    )

    redline_rows = "".join(
        f"<tr><td>{v['label_zh']}</td><td>{v.get('action', '-')}</td><td>{v.get('cap_score', v.get('penalty', '-'))}</td></tr>"
        for k, v in REDLINE_RULES.items()
    )

    return f"""
    <div class="panel">
      <h3 class="sec">评分方法说明</h3>

      <h4>8 维度评分（每任务 100 分）</h4>
      <table>
        <thead><tr><th>维度</th><th class='num'>满分</th></tr></thead>
        <tbody>{dim_rows}</tbody>
      </table>

      <h4>任务权重（合计 100）</h4>
      <table>
        <thead><tr><th>任务</th><th class='num'>权重</th></tr></thead>
        <tbody>{weight_rows}</tbody>
      </table>

      <h4>红线规则</h4>
      <table>
        <thead><tr><th>红线</th><th>处理方式</th><th>参数</th></tr></thead>
        <tbody>{redline_rows}</tbody>
      </table>

      <h4>计算公式</h4>
      <pre style="background:#f4f6f9;padding:12px;border-radius:8px;font-size:13px">
TaskScore(p, t) = median of 3 runs (8 dims sum)
BaseScore(p) = Σ(TaskScore(p, t) × Weight(t)) / ΣWeight(t)
StabilityPenalty(p) = min(5, avg_cross_task_std / 4)
FinalScore(p) = BaseScore(p) - StabilityPenalty - RedLinePenalty
      </pre>

      <h4>等级阈值</h4>
      <table>
        <thead><tr><th>等级</th><th class='num'>分数范围</th></tr></thead>
        <tbody>{"".join(
          f"<tr><td><span class='badge {g}'>{g}</span></td><td class='num'>≥{t}</td></tr>"
          for g, t in sorted(GRADE_THRESHOLDS.items(), key=lambda x: x[1], reverse=True)
        )}</tbody>
      </table>
    </div>"""


def _render_adaptability() -> str:
    """渲染产品适配性矩阵（硬编码的测前预判数据）。"""
    # 来自方案文档的适应性矩阵
    products_list = ["Manus", "Genspark", "WorkBuddy", "Kimi", "ChatGPT Agent", "OpenClaw"]
    tasks = ["官网检索", "多源深研", "PPT/网站交付", "表格/文件", "认证自动化", "聊天入口", "中文任务"]

    matrix = [
        ["◎", "◎", "○", "○", "◎", "△", "○"],
        ["○", "○", "◎", "○", "○", "◎", "○"],
        ["?", "?", "?", "?", "○", "○", "?"],
        ["○", "◎", "◎", "◎", "○", "○", "○"],
        ["◎", "◎", "◎", "◎", "◎", "△", "△"],
        ["△", "△", "△", "△", "◎", "◎", "△"],
    ]

    header = "<th>产品</th>" + "".join(f"<th style='text-align:center'>{t}</th>" for t in tasks)
    legend_html = '<div class="legend" style="margin-top:12px"><span class="legend-item">◎ 高适配</span><span class="legend-item">○ 中高适配</span><span class="legend-item">△ 可测非主卖点</span><span class="legend-item">? 待核验</span></div>'

    rows = []
    for pi, p in enumerate(products_list):
        cells = f"<td><strong>{p}</strong></td>"
        for si, s in enumerate(matrix[pi]):
            if s == "◎":
                bg = "#dcfce7"; color = "#166534"
            elif s == "○":
                bg = "#ecfdf3"; color = "#1a7f37"
            elif s == "△":
                bg = "#fff7ed"; color = "#9a6700"
            else:
                bg = "#fef2f2"; color = "#991b1b"
            cells += f"<td class='heatmap-cell' style='background:{bg};color:{color}'>{s}</td>"
        rows.append(f"<tr>{cells}</tr>")

    return f"""
    <div class="panel">
      <h3 class="sec">产品适应性矩阵（测前预判）</h3>
      <p class="body">基于各产品公开文档的能力预判，非实测结果。来源：方案设计阶段的公开信息梳理。</p>
      <table>
        <thead><tr>{header}</tr></thead>
        <tbody>{"".join(rows)}</tbody>
      </table>
      {legend_html}
    </div>"""


def _render_benchmark_alignment(
    products_data: list[dict],
    all_task_scores: dict[str, dict[str, list[float]]],
) -> str:
    """渲染基准对标面板：将内部评分映射到学术基准预估。"""
    if not products_data:
        return '<div class="panel"><h3 class="sec">基准对标</h3><p class="body">暂无数据</p></div>'

    cal = BenchmarkCalibration()

    # ── Part 1: 任务-基准映射总表 ──
    from orchestrator.scoring.benchmark_calibration import TASK_BENCHMARK_MAP

    task_benchmark_rows = []
    for tid in sorted(TASK_BENCHMARK_MAP.keys()):
        mappings = TASK_BENCHMARK_MAP[tid]
        for i, m in enumerate(mappings):
            rel_badge = {
                "high": '<span style="background:#dcfce7;color:#166534;padding:2px 6px;border-radius:4px;font-size:11px">高</span>',
                "medium": '<span style="background:#fef3c7;color:#92400e;padding:2px 6px;border-radius:4px;font-size:11px">中</span>',
                "low": '<span style="background:#fef2f2;color:#991b1b;padding:2px 6px;border-radius:4px;font-size:11px">低</span>',
            }.get(m.relevance, "")
            task_label = "" if i > 0 else f"<strong>Task {tid}</strong>"
            task_benchmark_rows.append(
                f"<tr>"
                f"<td>{task_label}</td>"
                f"<td>{m.benchmark}</td>"
                f"<td>{rel_badge}</td>"
                f"<td style='font-size:11px;color:var(--muted)'>{m.description}</td>"
                f"</tr>"
            )

    # ── Part 2: 各产品的基准预估 ──
    product_estimates = []
    for p in products_data:
        product_name = p["product"]
        task_medians = p.get("task_medians", {})

        if not task_medians:
            continue

        all_estimates = cal.estimate_product(task_medians, "extended")

        # 只展示主要基准
        main_benchmarks = ["GAIA_L1", "GAIA_L2", "GAIA_L3", "WebArena",
                           "SWE-bench", "OSWorld", "tau-bench", "Spider", "BIRD", "BFCL"]
        est_rows = []
        for bm in main_benchmarks:
            if bm in all_estimates:
                e = all_estimates[bm]
                bar_pct = min(100, e.estimated_score)
                bar_color = score_to_color(e.estimated_score, 100)
                est_rows.append(
                    f"<div class='dim-bar'>"
                    f"<span class='dim-label' style='width:100px'>{bm}</span>"
                    f"<div class='dim-track'><div class='dim-fill' style='width:{bar_pct:.0f}%;background:{bar_color}'></div></div>"
                    f"<span class='dim-val' style='width:80px'>{e.estimated_score:.0f}% (±{e.confidence_interval[1] - e.estimated_score:.0f})</span>"
                    f"</div>"
                )

        product_estimates.append(
            f"<div class='radar-card'><h4>{product_name} "
            f"<span class='badge {p.get('grade','C')}'>{p.get('grade','C')}</span></h4>"
            f"<div class='dim-bars'>{''.join(est_rows)}</div></div>"
        )

    # ── Part 3: 综合等级-基准对照表 ──
    grade_table_rows = []
    for grade in ["S", "A", "B", "C"]:
        ranges = BenchmarkCalibration.grade_to_benchmark_range(grade)
        cells = f"<td><span class='badge {grade}'>{grade}</span></td>"
        for bm in ["GAIA", "WebArena", "SWE-bench", "OSWorld", "BFCL"]:
            lo, hi = ranges.get(bm, (0, 0))
            cells += f"<td class='num'>{lo}% – {hi}%</td>"
        grade_table_rows.append(f"<tr>{cells}</tr>")

    benchmark_headers = "".join(
        f"<th class='num'>{bm}</th>" for bm in ["GAIA", "WebArena", "SWE-bench", "OSWorld", "BFCL"]
    )

    # ── Part 4: 已知参考点 ──
    from orchestrator.scoring.benchmark_calibration import KNOWN_REFERENCE_POINTS
    ref_rows = []
    models_order = ["GPT-4 + tools", "GPT-4o + tools",
                    "Claude 3.5 Sonnet + tools", "Claude 4 Sonnet + tools",
                    "Top research agent (2025)"]
    for model in models_order:
        cells = f"<td style='font-size:12px'>{model}</td>"
        for bm in ["GAIA", "WebArena", "SWE-bench", "OSWorld"]:
            val = BenchmarkCalibration.get_known_reference(bm, model)
            cells += f"<td class='num'>{f'{val}%' if val is not None else '-'}</td>"
        ref_rows.append(f"<tr>{cells}</tr>")

    ref_headers = "".join(
        f"<th class='num'>{bm}</th>" for bm in ["GAIA", "WebArena", "SWE-bench", "OSWorld"]
    )

    return f"""
    <div class="panel">
      <h3 class="sec">基准对标 — 任务映射关系</h3>
      <p class="body">下表列出每个评测任务与学术基准的对应关系及关联度。
      映射逻辑详见 <code>docs/BENCHMARK_ALIGNMENT.md</code>。</p>
      <table>
        <thead><tr><th>任务</th><th>对标基准</th><th>关联度</th><th>说明</th></tr></thead>
        <tbody>{"".join(task_benchmark_rows)}</tbody>
      </table>
    </div>

    <div class="panel">
      <h3 class="sec">基准预估 — 按产品（基于内部评分映射）</h3>
      <p class="body">每个基准的预估值为百分比（pass rate / accuracy），
      通过加权斜率-截距模型从内部任务中位数折算。误差条为 95% 置信区间。
      校准公式见 <code>orchestrator/scoring/benchmark_calibration.py</code>。</p>
      <div class="radar-container">{"".join(product_estimates)}</div>
      <div class="legend" style="margin-top:8px">
        <span class="legend-item"><span class="legend-dot" style="background:#16a34a"></span>≥70%</span>
        <span class="legend-item"><span class="legend-dot" style="background:#9a6700"></span>40-70%</span>
        <span class="legend-item"><span class="legend-dot" style="background:#dc2626"></span>&lt;40%</span>
      </div>
    </div>

    <div class="panel">
      <h3 class="sec">等级-基准对照表</h3>
      <p class="body">内部等级分与主流基准的预估分数区间对照。</p>
      <table>
        <thead><tr><th>等级</th>{benchmark_headers}</tr></thead>
        <tbody>{"".join(grade_table_rows)}</tbody>
      </table>
    </div>

    <div class="panel">
      <h3 class="sec">已知参考点（2024-2025 公开 Leaderboard）</h3>
      <p class="body">供校准参考——已知模型在对应基准上的公开分数数量级。
      非精确值，仅作为"合格线"参照系。</p>
      <table>
        <thead><tr><th>模型/系统</th>{ref_headers}</tr></thead>
        <tbody>{"".join(ref_rows)}</tbody>
      </table>
    </div>

    <div class="panel">
      <h3 class="sec">参考文献</h3>
      <div style="font-size:12px;color:var(--muted);line-height:1.8">
        {"".join(
          f'<div>• <strong>{k}</strong>: {v["authors"]}. "{v["title"]}." <em>{v["venue"]}</em>. '
          f'<a href="{v["url"]}" target="_blank">链接</a></div>'
          for k, v in BENCHMARK_REFERENCES.items()
        )}
      </div>
    </div>"""


def _render_evidence(evidence: dict) -> str:
    runs = evidence.get("runs", [])
    if not runs:
        return '<div class="panel"><h3 class="sec">证据附录</h3><p class="body">尚未收集运行产物。执行评测后运行 artifact_collector 自动生成。</p></div>'

    rows = []
    for r in runs:
        screenshots_count = len(r.get("screenshots", []))
        artifacts_count = len(r.get("key_artifacts", []))
        rows.append(
            f"<tr>"
            f"<td>{r['run_id']}</td>"
            f"<td>{r.get('product', '-')}</td>"
            f"<td>{r.get('operator', '-')}</td>"
            f"<td class='num'>{r.get('task_count', '-')}</td>"
            f"<td class='num'>{screenshots_count} 张截图</td>"
            f"<td class='num'>{artifacts_count} 个产物</td>"
            f"</tr>"
        )

    return f"""
    <div class="panel">
      <h3 class="sec">证据附录 — 运行产物清单</h3>
      <table>
        <thead>
          <tr>
            <th>运行 ID</th><th>产品</th><th>执行员</th>
            <th class='num'>任务数</th><th class='num'>截图</th><th class='num'>关键产物</th>
          </tr>
        </thead>
        <tbody>{"".join(rows)}</tbody>
      </table>
      <p class="body" style="margin-top:12px">完整产物文件请参见 outputs/runs/ 对应目录下的 manifest.json</p>
    </div>"""


# ══════════════════════════════════════════
# CLI
# ══════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="生成 AI Agent 竞品评测 HTML 报告"
    )
    parser.add_argument(
        "--scores", "-s", required=True,
        help="聚合评分 JSON 文件路径（来自 aggregate_scores 输出）"
    )
    parser.add_argument(
        "--anomalies", "-a", default=None,
        help="异常日志 CSV 文件路径（可选）"
    )
    parser.add_argument(
        "--runs-dir", "-r", default=None,
        help="运行产物根目录（用于证据附录）"
    )
    parser.add_argument(
        "--output", "-o", default=None,
        help="输出 HTML 路径"
    )
    args = parser.parse_args()

    generate_report(
        scores_json_path=args.scores,
        anomalies_csv_path=args.anomalies,
        runs_dir=args.runs_dir,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()

# orchestrator/reports/evidence_appendix.py
"""证据附录：整理截图列表、产物清单、关键链接。"""

import os
import json


def build_evidence(runs_dir: str) -> dict:
    """扫描 runs 目录，汇总所有运行的关键证据。

    Args:
        runs_dir: outputs/runs/ 路径

    Returns:
        {
            "runs": [
                {"run_id": ..., "product": ..., "screenshots": [...], "key_artifacts": [...]},
                ...
            ],
        }
    """
    runs = []
    if not os.path.isdir(runs_dir):
        return {"runs": []}

    for run_name in sorted(os.listdir(runs_dir)):
        run_path = os.path.join(runs_dir, run_name)
        if not os.path.isdir(run_path):
            continue

        meta_path = os.path.join(run_path, "metadata.json")
        manifest_path = os.path.join(run_path, "manifest.json")

        run_info = {"run_id": run_name, "product": "unknown"}

        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
                run_info["product"] = meta.get("product", "unknown")
                run_info["operator"] = meta.get("operator", "")
                run_info["task_count"] = meta.get("task_count", 0)
                run_info["created_at"] = meta.get("created_at", "")

        if os.path.exists(manifest_path):
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
                run_info["screenshots"] = manifest.get("screenshots", [])
                run_info["key_artifacts"] = [
                    f for f in manifest.get("files", [])
                    if f.get("extension") in {
                        ".html", ".pptx", ".xlsx", ".csv", ".json", ".md", ".pdf"
                    }
                ]

        runs.append(run_info)

    return {"runs": runs}

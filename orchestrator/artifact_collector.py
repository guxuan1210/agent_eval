# orchestrator/artifact_collector.py
"""产物收集器：扫描运行目录，归档截图/日志/HTML/产物到结构化子目录，生成 manifest。

用法:
    python -m orchestrator.artifact_collector --run-dir outputs/runs/20260715_run1_Manus/
"""

import argparse
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone, timedelta


def collect_artifacts(run_dir: str) -> str:
    """扫描运行目录，收集并归档所有产物。

    Args:
        run_dir: 某次运行的根目录

    Returns:
        manifest 文件路径
    """
    if not os.path.isdir(run_dir):
        raise FileNotFoundError(f"运行目录不存在: {run_dir}")

    artifacts_dir = os.path.join(run_dir, "artifacts")
    screenshots_dir = os.path.join(run_dir, "screenshots")
    logs_dir = os.path.join(run_dir, "logs")
    os.makedirs(artifacts_dir, exist_ok=True)
    os.makedirs(screenshots_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)

    manifest = {
        "run_dir": run_dir,
        "collected_at": datetime.now(timezone(timedelta(hours=8))).isoformat(),
        "files": [],
        "screenshots": [],
        "logs": [],
        "total_size_bytes": 0,
    }

    # 扫描产物目录
    for dir_path, dir_name, key in [
        (artifacts_dir, "artifacts", "files"),
        (screenshots_dir, "screenshots", "screenshots"),
        (logs_dir, "logs", "logs"),
    ]:
        for root, _, files in os.walk(dir_path):
            for fname in sorted(files):
                fpath = os.path.join(root, fname)
                fsize = os.path.getsize(fpath)
                relpath = os.path.relpath(fpath, run_dir)
                file_entry = {
                    "path": relpath,
                    "size_bytes": fsize,
                    "sha256": _hash_file(fpath),
                    "extension": os.path.splitext(fname)[1].lower(),
                }
                manifest[key].append(file_entry)
                manifest["total_size_bytes"] += fsize

    manifest["file_count"] = len(manifest["files"])
    manifest["screenshot_count"] = len(manifest["screenshots"])
    manifest["log_count"] = len(manifest["logs"])

    # 写入 manifest
    manifest_path = os.path.join(run_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"产物收集完成: {manifest_path}")
    print(f"  文件: {manifest['file_count']} | 截图: {manifest['screenshot_count']} | 日志: {manifest['log_count']}")
    print(f"  总大小: {_format_size(manifest['total_size_bytes'])}")
    return manifest_path


def _hash_file(filepath: str, algorithm: str = "sha256") -> str:
    """计算文件哈希。"""
    h = hashlib.new(algorithm)
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _format_size(size_bytes: int) -> str:
    """格式化文件大小。"""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def main():
    parser = argparse.ArgumentParser(
        description="收集并归档某次评测运行的所有产物"
    )
    parser.add_argument(
        "--run-dir", "-r", required=True,
        help="运行目录路径"
    )
    args = parser.parse_args()
    collect_artifacts(args.run_dir)


if __name__ == "__main__":
    main()

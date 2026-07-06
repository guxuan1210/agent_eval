# orchestrator/launch_runner.py
"""CLI：启动一轮评测运行，创建目录、复制任务提示词、记录元数据。

用法:
    python -m orchestrator.launch_runner --product Manus --run-id 20260715_run1
    python -m orchestrator.launch_runner --product Genspark --operator alice
"""

import argparse
import json
import os
import shutil
import uuid
from datetime import datetime, timezone, timedelta

from orchestrator.tasks import load_tasks, get_main_tasks, get_extended_tasks
from orchestrator.config import PRODUCTS, MAIN_TASKS, EXTENDED_TASKS


def launch_run(
    product: str,
    run_id: str = None,
    operator: str = "",
    output_dir: str = None,
    tasks_filter: str = "all",
) -> str:
    """创建一个新的评测运行。

    Args:
        product: 产品名称（如 Manus, Genspark）
        run_id: 运行 ID（不指定则自动生成）
        operator: 执行员姓名
        output_dir: 输出根目录（默认为项目 outputs/runs/）
        tasks_filter: 'main' | 'extended' | 'all'

    Returns:
        运行目录路径
    """
    if product not in PRODUCTS:
        raise ValueError(f"未识别的产品: {product}。可选: {PRODUCTS}")

    # 生成 run_id
    local_tz = timezone(timedelta(hours=8))
    date_str = datetime.now(local_tz).strftime("%Y%m%d_%H%M")
    if run_id is None:
        run_id = f"{product[:3].upper()}_{date_str}_{uuid.uuid4().hex[:6]}"

    # 输出目录
    if output_dir is None:
        output_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "outputs", "runs"
        )
    run_dir = os.path.join(output_dir, f"{run_id}_{product}")
    os.makedirs(run_dir, exist_ok=True)

    # 加载任务
    all_tasks = load_tasks()
    if tasks_filter == "main":
        tasks = get_main_tasks(all_tasks)
    elif tasks_filter == "extended":
        tasks = get_extended_tasks(all_tasks)
    else:
        tasks = all_tasks

    # 生成任务提示词文件
    prompts_dir = os.path.join(run_dir, "prompts")
    os.makedirs(prompts_dir, exist_ok=True)
    for t in tasks:
        prompt_file = os.path.join(prompts_dir, f"task_{t.id}.txt")
        with open(prompt_file, "w", encoding="utf-8") as f:
            f.write(f"任务 {t.id}: {t.title_zh}\n")
            f.write(f"类型: {t.type} | 难度: {t.difficulty} | 软时限: {t.time_limit_soft}{t.time_unit} | 硬时限: {t.time_limit_hard}{t.time_unit}\n")
            f.write(f"允许网站: {', '.join(t.allowed_websites) if t.allowed_websites else '无限制'}\n")
            f.write(f"期望输出: {', '.join(t.required_outputs)}\n")
            f.write("=" * 60 + "\n\n")
            f.write(t.input_prompt.strip() + "\n")

    # 写入运行元数据
    metadata = {
        "run_id": run_id,
        "product": product,
        "operator": operator,
        "tasks_filter": tasks_filter,
        "task_ids": [t.id for t in tasks],
        "task_count": len(tasks),
        "created_at": datetime.now(local_tz).isoformat(),
        "status": "created",
    }
    meta_file = os.path.join(run_dir, "metadata.json")
    with open(meta_file, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    # 创建子目录
    for subdir in ["artifacts", "screenshots", "logs", "scores"]:
        os.makedirs(os.path.join(run_dir, subdir), exist_ok=True)

    print(f"运行已创建: {run_dir}")
    print(f"  产品: {product} | 任务数: {len(tasks)} | 操作员: {operator or '(未指定)'}")
    print(f"  提示词目录: {prompts_dir}")
    print(f"\n下一步:")
    print(f"  1. 按提示词文件逐个执行任务")
    print(f"  2. 将产物放入: {run_dir}/artifacts/")
    print(f"  3. 截图放入: {run_dir}/screenshots/")
    print(f"  4. 完成后运行 artifact_collector 归档")
    return run_dir


def main():
    parser = argparse.ArgumentParser(
        description="启动一轮 AI Agent 评测运行"
    )
    parser.add_argument(
        "--product", "-p", required=True,
        choices=PRODUCTS, help="被测产品名称"
    )
    parser.add_argument(
        "--run-id", "-r", default=None,
        help="运行 ID（自动生成如果不指定）"
    )
    parser.add_argument(
        "--operator", "-o", default="",
        help="执行员姓名"
    )
    parser.add_argument(
        "--output-dir", "-d", default=None,
        help="输出根目录"
    )
    parser.add_argument(
        "--tasks", "-t", default="all",
        choices=["main", "extended", "all"],
        help="任务范围: main(主榜8题), extended(含扩展榜10题), all(全部10题)"
    )
    args = parser.parse_args()
    launch_run(
        product=args.product,
        run_id=args.run_id,
        operator=args.operator,
        output_dir=args.output_dir,
        tasks_filter=args.tasks,
    )


if __name__ == "__main__":
    main()

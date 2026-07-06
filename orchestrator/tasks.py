# orchestrator/tasks.py
"""任务定义数据类与 YAML 加载器。"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import yaml


@dataclass
class SuccessCriteria:
    validator: str
    checks: list[dict] = field(default_factory=list)


@dataclass
class ScoringHint:
    dimension: str
    hint: str


@dataclass
class TaskDefinition:
    id: str
    title_zh: str
    title_en: str
    type: str
    leaderboard: str
    weight: int
    time_limit_soft: int
    time_limit_hard: int
    time_unit: str = "minutes"
    difficulty: str = "medium"
    description: str = ""
    input_prompt: str = ""
    allowed_websites: list[str] = field(default_factory=list)
    allowed_domains_zh: list[str] = field(default_factory=list)
    required_outputs: list[str] = field(default_factory=list)
    success_criteria: Optional[SuccessCriteria] = None
    scoring_hints: dict = field(default_factory=dict)
    red_line_alert: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "TaskDefinition":
        sc = data.get("success_criteria")
        if sc:
            sc = SuccessCriteria(
                validator=sc.get("validator", "generic"),
                checks=sc.get("checks", []),
            )
        return cls(
            id=data["id"],
            title_zh=data["title_zh"],
            title_en=data["title_en"],
            type=data["type"],
            leaderboard=data["leaderboard"],
            weight=data["weight"],
            time_limit_soft=data["time_limit_soft"],
            time_limit_hard=data["time_limit_hard"],
            time_unit=data.get("time_unit", "minutes"),
            difficulty=data.get("difficulty", "medium"),
            description=data.get("description", ""),
            input_prompt=data.get("input_prompt", ""),
            allowed_websites=data.get("allowed_websites", []),
            allowed_domains_zh=data.get("allowed_domains_zh", []),
            required_outputs=data.get("required_outputs", []),
            success_criteria=sc,
            scoring_hints=data.get("scoring_hints", {}),
            red_line_alert=data.get("red_line_alert", ""),
        )

    def is_main(self) -> bool:
        return self.leaderboard == "main"

    def is_extended(self) -> bool:
        return self.leaderboard == "extended"


def load_tasks(yaml_path: str = None) -> list[TaskDefinition]:
    """从 YAML 文件加载所有任务定义。"""
    if yaml_path is None:
        yaml_path = Path(__file__).parent / "tasks.yaml"
    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    tasks = [TaskDefinition.from_dict(t) for t in data["tasks"]]
    # 按 ID 排序
    tasks.sort(key=lambda t: t.id)
    return tasks


def get_main_tasks(tasks: list[TaskDefinition]) -> list[TaskDefinition]:
    return [t for t in tasks if t.is_main()]


def get_extended_tasks(tasks: list[TaskDefinition]) -> list[TaskDefinition]:
    return [t for t in tasks if t.is_extended()]


def get_task_by_id(tasks: list[TaskDefinition], task_id: str) -> TaskDefinition:
    for t in tasks:
        if t.id == task_id:
            return t
    raise KeyError(f"Task {task_id} not found")

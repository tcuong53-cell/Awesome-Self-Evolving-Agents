"""
SkillRegistry — Lưu trữ và quản lý các skill dưới dạng file YAML.

Skill là kết quả chưng cất (distill) từ các trace thành công: một quy trình
có thể tái sử dụng gồm intent, preconditions, steps và acceptance checks.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml  # pyyaml

from src.agent.critic import Scorecard
from src.traces.trace_store import Trace


# ---------------------------------------------------------------------------
# Skill dataclass
# ---------------------------------------------------------------------------

@dataclass
class Skill:
    """Một skill tái sử dụng được chưng cất từ trace."""

    name: str
    version: str = "1.0.0"
    intent: str = ""
    preconditions: list[str] = field(default_factory=list)
    steps: list[dict[str, Any]] = field(default_factory=list)
    acceptance_checks: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# SkillRegistry
# ---------------------------------------------------------------------------

class SkillRegistry:
    """Quản lý skill dưới dạng file YAML trong thư mục ``skills/``."""

    def __init__(self, base_dir: str | Path = "skills") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    # -- helpers ----------------------------------------------------------

    def _skill_path(self, name: str) -> Path:
        """Trả về đường dẫn file YAML cho một skill."""
        safe_name = re.sub(r"[^\w\-]", "_", name)
        return self.base_dir / f"{safe_name}.yaml"

    # -- CRUD -------------------------------------------------------------

    def save_skill(self, skill: Skill) -> Path:
        """Lưu skill ra file YAML. Trả về đường dẫn đã ghi."""
        path = self._skill_path(skill.name)
        with open(path, "w", encoding="utf-8") as fh:
            yaml.dump(
                asdict(skill),
                fh,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False,
            )
        return path

    def load_skill(self, name: str) -> Skill:
        """Đọc skill từ đĩa. Raise ``FileNotFoundError`` nếu không tìm thấy."""
        path = self._skill_path(name)
        if not path.exists():
            raise FileNotFoundError(f"Skill '{name}' không tồn tại tại {path}")
        with open(path, "r", encoding="utf-8") as fh:
            data: dict[str, Any] = yaml.safe_load(fh)
        return Skill(**data)

    def list_skills(self) -> list[Skill]:
        """Liệt kê tất cả skill đã lưu trong thư mục."""
        skills: list[Skill] = []
        for path in sorted(self.base_dir.glob("*.yaml")):
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    data = yaml.safe_load(fh)
                if data:
                    skills.append(Skill(**data))
            except Exception:  # noqa: BLE001 — bỏ qua file YAML lỗi
                continue
        return skills

    # -- search -----------------------------------------------------------

    def search(self, intent: str, top_k: int = 3) -> list[Skill]:
        """Tìm skill phù hợp với ``intent`` bằng keyword matching.

        So khớp các từ trong ``intent`` với ``name`` + ``intent`` của skill.
        """
        keywords = intent.lower().split()
        if not keywords:
            return self.list_skills()[:top_k]

        scored: list[tuple[int, Skill]] = []
        for skill in self.list_skills():
            haystack = f"{skill.name} {skill.intent}".lower()
            score = sum(1 for kw in keywords if kw in haystack)
            if score > 0:
                scored.append((score, skill))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [skill for _, skill in scored[:top_k]]

    # -- promote from trace -----------------------------------------------

    def promote_from_trace(self, trace: Trace, scorecard: Scorecard) -> Skill:
        """Tự động tạo skill từ một trace thành công.

        Chỉ promote khi trace có ``status == "success"`` và
        ``scorecard.overall >= 0.5``. Raise ``ValueError`` nếu không đủ điều kiện.
        """
        if trace.status != "success":
            raise ValueError(
                f"Chỉ promote trace thành công (hiện tại: {trace.status})."
            )
        if scorecard.overall < 0.5:
            raise ValueError(
                f"Scorecard overall quá thấp để promote ({scorecard.overall:.2f} < 0.5)."
            )

        # Tạo steps từ plan của trace
        steps: list[dict[str, Any]] = []
        for step in trace.plan:
            step_entry: dict[str, Any] = {
                "action": step.description,
                "tool": (
                    step.tool_calls[0].tool_name if step.tool_calls else "none"
                ),
                "params": (
                    step.tool_calls[0].arguments if step.tool_calls else {}
                ),
            }
            steps.append(step_entry)

        skill = Skill(
            name=f"skill_from_{trace.run_id[:8]}",
            version="1.0.0",
            intent=trace.final_answer[:120] if trace.final_answer else "auto-generated",
            preconditions=[],
            steps=steps,
            acceptance_checks=[
                f"overall_score >= {scorecard.overall:.2f}",
                f"status == success",
            ],
            examples=[trace.run_id],
        )

        self.save_skill(skill)
        return skill

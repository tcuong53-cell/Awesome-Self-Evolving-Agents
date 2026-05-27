"""
TraceStore — Lưu trữ và truy vấn execution traces dưới dạng JSONL.

Mỗi trace ghi lại toàn bộ quá trình thực thi của agent: kế hoạch, tool calls,
observations, kết quả cuối cùng, chi phí, độ trễ và trạng thái.
"""
from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal


# ---------------------------------------------------------------------------
# Dataclasses cho cấu trúc trace
# ---------------------------------------------------------------------------

@dataclass
class ToolCall:
    """Một lời gọi tool đơn lẻ trong quá trình thực thi."""

    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    result: str = ""
    duration_ms: float = 0.0
    error: str | None = None


@dataclass
class Observation:
    """Quan sát / phản hồi mà agent nhận được sau mỗi bước."""

    step_index: int
    content: str
    source: str = "tool"  # tool | environment | user


@dataclass
class Step:
    """Một bước trong kế hoạch thực thi."""

    index: int
    description: str
    status: Literal["pending", "completed", "failed", "skipped"] = "pending"
    tool_calls: list[ToolCall] = field(default_factory=list)
    observations: list[Observation] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@dataclass
class Trace:
    """Toàn bộ trace của một lần chạy agent."""

    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    plan: list[Step] = field(default_factory=list)
    tool_calls: list[ToolCall] = field(default_factory=list)
    observations: list[Observation] = field(default_factory=list)
    final_answer: str = ""
    score: float = 0.0
    cost: float = 0.0
    latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)
    status: Literal["success", "failed", "timeout"] = "success"


# ---------------------------------------------------------------------------
# TraceStore — quản lý đọc / ghi traces trên đĩa
# ---------------------------------------------------------------------------

class TraceStore:
    """Lưu trữ traces dưới dạng file JSONL trong thư mục ``traces/``."""

    def __init__(self, base_dir: str | Path = "traces") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    # -- helpers ----------------------------------------------------------

    def _trace_path(self, run_id: str) -> Path:
        """Trả về đường dẫn file JSONL cho một run_id cụ thể."""
        return self.base_dir / f"{run_id}.jsonl"

    @staticmethod
    def _serialize(trace: Trace) -> str:
        """Chuyển Trace thành chuỗi JSON (1 dòng)."""
        return json.dumps(asdict(trace), ensure_ascii=False)

    @staticmethod
    def _deserialize(line: str) -> Trace:
        """Khôi phục Trace từ một dòng JSON."""
        data: dict[str, Any] = json.loads(line)

        # Tái tạo nested dataclasses
        plan_steps: list[Step] = []
        for s in data.get("plan", []):
            step_tool_calls = [ToolCall(**tc) for tc in s.pop("tool_calls", [])]
            step_obs = [Observation(**ob) for ob in s.pop("observations", [])]
            plan_steps.append(
                Step(**s, tool_calls=step_tool_calls, observations=step_obs)
            )

        top_tool_calls = [ToolCall(**tc) for tc in data.get("tool_calls", [])]
        top_obs = [Observation(**ob) for ob in data.get("observations", [])]

        return Trace(
            run_id=data["run_id"],
            timestamp=data["timestamp"],
            plan=plan_steps,
            tool_calls=top_tool_calls,
            observations=top_obs,
            final_answer=data.get("final_answer", ""),
            score=data.get("score", 0.0),
            cost=data.get("cost", 0.0),
            latency_ms=data.get("latency_ms", 0.0),
            errors=data.get("errors", []),
            status=data.get("status", "success"),
        )

    # -- public API -------------------------------------------------------

    def save(self, trace: Trace) -> Path:
        """Lưu một trace ra file JSONL. Trả về đường dẫn file đã ghi."""
        path = self._trace_path(trace.run_id)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self._serialize(trace) + "\n")
        return path

    def load(self, run_id: str) -> Trace:
        """Đọc trace từ đĩa theo ``run_id``. Raise ``FileNotFoundError`` nếu không tồn tại."""
        path = self._trace_path(run_id)
        if not path.exists():
            raise FileNotFoundError(f"Trace {run_id} không tồn tại tại {path}")
        with open(path, "r", encoding="utf-8") as fh:
            first_line = fh.readline().strip()
        return self._deserialize(first_line)

    def list_runs(
        self,
        limit: int = 50,
        status_filter: str | None = None,
    ) -> list[Trace]:
        """Liệt kê các trace đã lưu, có thể lọc theo ``status_filter``.

        Parameters
        ----------
        limit:
            Số lượng trace tối đa trả về.
        status_filter:
            Nếu chỉ định (``"success"`` / ``"failed"`` / ``"timeout"``),
            chỉ trả về trace có status tương ứng.
        """
        traces: list[Trace] = []
        for filename in sorted(self.base_dir.iterdir(), reverse=True):
            if not filename.suffix == ".jsonl":
                continue
            try:
                with open(filename, "r", encoding="utf-8") as fh:
                    trace = self._deserialize(fh.readline().strip())
            except (json.JSONDecodeError, KeyError):
                continue

            if status_filter and trace.status != status_filter:
                continue

            traces.append(trace)
            if len(traces) >= limit:
                break
        return traces

    def replay(self, run_id: str) -> None:
        """In ra từng bước của trace để review lại quá trình thực thi."""
        trace = self.load(run_id)
        print(f"=== Replay trace {trace.run_id} ===")
        print(f"Timestamp : {trace.timestamp}")
        print(f"Status    : {trace.status}")
        print(f"Score     : {trace.score:.2f}")
        print(f"Cost      : ${trace.cost:.4f}")
        print(f"Latency   : {trace.latency_ms:.0f} ms")
        print()

        for step in trace.plan:
            marker = "✅" if step.status == "completed" else "❌"
            print(f"  {marker} Step {step.index}: {step.description}  [{step.status}]")
            for tc in step.tool_calls:
                err_tag = f" ⚠ {tc.error}" if tc.error else ""
                print(f"      🔧 {tc.tool_name}({tc.arguments}) → {tc.result}{err_tag}")
            for obs in step.observations:
                print(f"      👁 [{obs.source}] {obs.content}")
            for err in step.errors:
                print(f"      ❗ {err}")
            print()

        if trace.errors:
            print("  Top-level errors:")
            for err in trace.errors:
                print(f"    ❗ {err}")
            print()

        print(f"  Final answer: {trace.final_answer}")
        print("=== End replay ===")

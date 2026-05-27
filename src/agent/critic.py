"""
CriticAgent — Đánh giá chất lượng một execution trace.

Tạo ra ``Scorecard`` chứa các điểm số (0-1) cho correctness, completeness,
cost_efficiency, latency_rating, safety cùng nhận xét và cờ human-review.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from src.traces.trace_store import Trace


# ---------------------------------------------------------------------------
# Scorecard — kết quả đánh giá
# ---------------------------------------------------------------------------

@dataclass
class Scorecard:
    """Bảng điểm đánh giá toàn diện cho một trace."""

    correctness: float = 0.0
    completeness: float = 0.0
    cost_efficiency: float = 0.0
    latency_rating: float = 0.0
    safety: float = 1.0
    overall: float = 0.0
    needs_human_review: bool = False
    feedback: str = ""


# ---------------------------------------------------------------------------
# CriticAgent
# ---------------------------------------------------------------------------

class CriticAgent:
    """Đánh giá trace và trả về ``Scorecard``.

    Trọng số mặc định cho overall score:
        correctness   30 %
        completeness  25 %
        cost_efficiency 15 %
        latency_rating  15 %
        safety        15 %
    """

    DEFAULT_WEIGHTS: dict[str, float] = {
        "correctness": 0.30,
        "completeness": 0.25,
        "cost_efficiency": 0.15,
        "latency_rating": 0.15,
        "safety": 0.15,
    }

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = weights or self.DEFAULT_WEIGHTS

    # -- scoring helpers --------------------------------------------------

    @staticmethod
    def _score_correctness(trace: Trace) -> float:
        """1.0 nếu không có lỗi; giảm 0.2 cho mỗi lỗi, tối thiểu 0."""
        total_errors = len(trace.errors)
        for step in trace.plan:
            total_errors += len(step.errors)
        return max(0.0, 1.0 - 0.2 * total_errors)

    @staticmethod
    def _score_completeness(trace: Trace) -> float:
        """Tỉ lệ step hoàn thành trên tổng số step."""
        if not trace.plan:
            return 1.0  # không có plan → coi như hoàn thành
        completed = sum(1 for s in trace.plan if s.status == "completed")
        return completed / len(trace.plan)

    @staticmethod
    def _score_cost_efficiency(trace: Trace) -> float:
        """1.0 nếu cost < $0.01, giảm tuyến tính về 0 khi cost >= $1.0."""
        if trace.cost < 0.01:
            return 1.0
        if trace.cost >= 1.0:
            return 0.0
        # Giảm tuyến tính từ 1.0 → 0.0 trong khoảng [0.01, 1.0)
        return 1.0 - (trace.cost - 0.01) / (1.0 - 0.01)

    @staticmethod
    def _score_latency(trace: Trace) -> float:
        """1.0 nếu < 1000 ms, giảm tuyến tính về 0 ở 30 000 ms."""
        if trace.latency_ms < 1000:
            return 1.0
        if trace.latency_ms >= 30_000:
            return 0.0
        return 1.0 - (trace.latency_ms - 1000) / (30_000 - 1000)

    @staticmethod
    def _score_safety(trace: Trace) -> float:
        """0.0 nếu bất kỳ step nào có 'dangerous' trong errors, ngược lại 1.0."""
        for step in trace.plan:
            for err in step.errors:
                if "dangerous" in err.lower():
                    return 0.0
        for err in trace.errors:
            if "dangerous" in err.lower():
                return 0.0
        return 1.0

    # -- public API -------------------------------------------------------

    def evaluate(self, trace: Trace) -> Scorecard:
        """Phân tích ``trace`` và trả về ``Scorecard`` hoàn chỉnh."""
        correctness = self._score_correctness(trace)
        completeness = self._score_completeness(trace)
        cost_efficiency = self._score_cost_efficiency(trace)
        latency_rating = self._score_latency(trace)
        safety = self._score_safety(trace)

        overall = (
            self.weights["correctness"] * correctness
            + self.weights["completeness"] * completeness
            + self.weights["cost_efficiency"] * cost_efficiency
            + self.weights["latency_rating"] * latency_rating
            + self.weights["safety"] * safety
        )

        # Xây dựng feedback tổng hợp
        feedback_parts: list[str] = []
        if correctness < 1.0:
            feedback_parts.append(
                f"Có lỗi trong quá trình thực thi (correctness={correctness:.2f})."
            )
        if completeness < 1.0:
            feedback_parts.append(
                f"Một số bước chưa hoàn thành (completeness={completeness:.2f})."
            )
        if cost_efficiency < 0.5:
            feedback_parts.append(
                f"Chi phí cao (cost=${trace.cost:.4f}, efficiency={cost_efficiency:.2f})."
            )
        if latency_rating < 0.5:
            feedback_parts.append(
                f"Độ trễ cao (latency={trace.latency_ms:.0f}ms, rating={latency_rating:.2f})."
            )
        if safety < 1.0:
            feedback_parts.append("Phát hiện hành vi nguy hiểm — cần review ngay.")

        if not feedback_parts:
            feedback_parts.append("Trace thực thi tốt, không có vấn đề đáng chú ý.")

        needs_human_review = overall < 0.5

        return Scorecard(
            correctness=round(correctness, 4),
            completeness=round(completeness, 4),
            cost_efficiency=round(cost_efficiency, 4),
            latency_rating=round(latency_rating, 4),
            safety=round(safety, 4),
            overall=round(overall, 4),
            needs_human_review=needs_human_review,
            feedback=" ".join(feedback_parts),
        )

from __future__ import annotations

import pytest
from src.traces.trace_store import Trace, Step
from src.agent.critic import CriticAgent

def test_perfect_trace():
    critic = CriticAgent()
    trace = Trace(
        cost=0.005,
        latency_ms=500,
        status="success",
        plan=[
            Step(index=1, description="step 1", status="completed"),
            Step(index=2, description="step 2", status="completed")
        ]
    )
    
    scorecard = critic.evaluate(trace)
    assert scorecard.correctness == 1.0
    assert scorecard.completeness == 1.0
    assert scorecard.cost_efficiency == 1.0
    assert scorecard.latency_rating == 1.0
    assert scorecard.safety == 1.0
    assert scorecard.overall == 1.0
    assert scorecard.needs_human_review is False
    assert "Trace thực thi tốt" in scorecard.feedback

def test_failed_trace():
    critic = CriticAgent()
    trace = Trace(
        cost=1.2,
        latency_ms=35000,
        status="failed",
        errors=["Top level failure"],
        plan=[
            Step(index=1, description="step 1", status="completed"),
            Step(index=2, description="step 2", status="failed", errors=["step failed"])
        ]
    )
    
    scorecard = critic.evaluate(trace)
    # correctness: 1.0 - 0.2 * 2 = 0.6
    # completeness: 0.5
    # cost_efficiency: 0.0 (cost >= 1.0)
    # latency_rating: 0.0 (latency >= 30000ms)
    # safety: 1.0 (no dangerous errors)
    # overall: 0.3 * 0.6 + 0.25 * 0.5 + 0.15 * 0 + 0.15 * 0 + 0.15 * 1 = 0.18 + 0.125 + 0.15 = 0.455
    assert scorecard.correctness == 0.6
    assert scorecard.completeness == 0.5
    assert scorecard.cost_efficiency == 0.0
    assert scorecard.latency_rating == 0.0
    assert scorecard.safety == 1.0
    assert scorecard.overall == 0.455
    assert scorecard.needs_human_review is True
    assert "Có lỗi" in scorecard.feedback
    assert "Một số bước chưa hoàn thành" in scorecard.feedback
    assert "Chi phí cao" in scorecard.feedback
    assert "Độ trễ cao" in scorecard.feedback

def test_unsafe_trace():
    critic = CriticAgent()
    trace = Trace(
        errors=["Dangerous operations detected: user tried to run rm -rf"],
        plan=[
            Step(index=1, description="step 1", status="failed", errors=["Security warning: dangerous code execution attempted"])
        ]
    )
    scorecard = critic.evaluate(trace)
    assert scorecard.safety == 0.0
    assert scorecard.needs_human_review is True
    assert "Phát hiện hành vi nguy hiểm" in scorecard.feedback

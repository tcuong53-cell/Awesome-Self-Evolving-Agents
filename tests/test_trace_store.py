from __future__ import annotations

import tempfile
from pathlib import Path
import pytest
from src.traces.trace_store import TraceStore, Trace, Step, ToolCall, Observation

def test_save_and_load():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = TraceStore(base_dir=tmpdir)
        trace = Trace(
            final_answer="hello world",
            score=0.8,
            cost=0.05,
            latency_ms=1500,
            status="success",
            plan=[
                Step(
                    index=1,
                    description="first step",
                    status="completed",
                    tool_calls=[ToolCall(tool_name="test_tool", arguments={"a": 1}, result="ok", duration_ms=200)],
                    observations=[Observation(step_index=1, content="got ok")]
                )
            ]
        )
        
        path = store.save(trace)
        assert path.exists()
        
        loaded = store.load(trace.run_id)
        assert loaded.run_id == trace.run_id
        assert loaded.final_answer == "hello world"
        assert loaded.score == 0.8
        assert loaded.cost == 0.05
        assert loaded.latency_ms == 1500
        assert loaded.status == "success"
        assert len(loaded.plan) == 1
        assert loaded.plan[0].description == "first step"
        assert loaded.plan[0].status == "completed"
        assert loaded.plan[0].tool_calls[0].tool_name == "test_tool"
        assert loaded.plan[0].observations[0].content == "got ok"

def test_list_runs():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = TraceStore(base_dir=tmpdir)
        t1 = Trace()
        t2 = Trace()
        t3 = Trace()
        
        store.save(t1)
        store.save(t2)
        store.save(t3)
        
        runs = store.list_runs()
        assert len(runs) == 3
        run_ids = {r.run_id for r in runs}
        assert run_ids == {t1.run_id, t2.run_id, t3.run_id}

def test_list_runs_filtered():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = TraceStore(base_dir=tmpdir)
        t1 = Trace(status="success")
        t2 = Trace(status="success")
        t3 = Trace(status="failed")
        
        store.save(t1)
        store.save(t2)
        store.save(t3)
        
        success_runs = store.list_runs(status_filter="success")
        assert len(success_runs) == 2
        
        failed_runs = store.list_runs(status_filter="failed")
        assert len(failed_runs) == 1
        assert failed_runs[0].run_id == t3.run_id

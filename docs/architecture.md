# Architecture

## Components

- `Planner`: turns a user goal into a structured plan.
- `Executor`: executes plan steps and calls tools.
- `ToolRegistry`: stores tool metadata, schemas, permissions, cost hints, and retrieval signals.
- `TraceStore`: persists plans, tool calls, observations, errors, final answers, and scores.
- `CriticAgent`: reviews each trace and produces scorecard feedback.
- `SkillRegistry`: stores verified reusable workflows distilled from successful traces.
- `ArtifactStore`: keeps large outputs outside the prompt and exposes object references.

## Flow

```mermaid
flowchart LR
  A["User goal"] --> B["Planner"]
  B --> C["Executor"]
  C --> D["ToolRegistry"]
  C --> E["TraceStore"]
  E --> F["CriticAgent"]
  F --> G["Skill discovery"]
  G --> H["SkillRegistry"]
  H --> B
  C --> I["ArtifactStore"]
  I --> E
```

## Engineering rules

- Every run must be replayable.
- Every tool call must have schema validation and permission checks.
- Every promoted skill must pass benchmark regression checks.
- Large outputs should be stored as artifacts, not pasted into prompt context.
- Cost and latency should be first-class metrics, not afterthoughts.

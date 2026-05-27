# Kế hoạch nâng cấp code theo hướng AI self-evolving agent

> Ghi chú: video gốc trong thư mục Edge Temp không còn truy cập được sau khi bắt đầu xử lý, nên bản tóm lược này được lập từ tên file video và các nguồn công khai về nhóm chủ đề self-evolving agent / tool orchestration. Nếu cần transcript chính xác từng câu, hãy gửi lại file video vào workspace.

## Tóm lược nội dung

Video có khả năng nói về xu hướng mới của AI agent: không chỉ gọi tool theo workflow tĩnh, mà tự ghi nhận trải nghiệm thực thi, tự đánh giá kết quả, rồi biến các luồng xử lý tốt thành skill có thể tái sử dụng.

Những ý chính cần đưa vào code:

- Tách agent thành nhiều vòng lặp rõ ràng: planner lập kế hoạch tổng, executor thực thi từng bước, critic đánh giá trace sau khi chạy.
- Dùng tool orchestration động: tool không nên được nhận cứng vào prompt, mà cần registry, metadata, retrieval và chọn tool theo ngữ cảnh.
- Lưu trace thực thi gồm input, tool call, output, lỗi, chi phí, latency và kết quả cuối.
- Thêm evaluator/critic để chấm điểm workflow, phát hiện lỗi, và rút ra mẫu xử lý tốt.
- Biến trajectory thành reusable skill: prompt template, code action, tool chain, guardrail, acceptance check.
- Giảm context bằng object references: kết quả lớn lưu vào artifact store, prompt chỉ giữ id/tóm tắt/metadata.
- Hỗ trợ MCP hoặc chuẩn tool schema tương đương để dễ mở rộng tool mới.
- Đo chất lượng bằng benchmark nội bộ: success rate, cost, latency, tool-call accuracy, regression rate.

## Github milestones

### M1 - Nền tảng agent có trace

- [ ] Tạo module `agent/planner` để chuyển user goal thành plan có step rõ ràng.
- [ ] Tạo module `agent/executor` để chạy từng bước và ghi lại tool call.
- [ ] Tạo `TraceStore` lưu execution trace theo `run_id`.
- [ ] Chuẩn hóa schema cho `Plan`, `Step`, `ToolCall`, `Observation`, `FinalAnswer`.
- [ ] Thêm CLI/API endpoint để replay một run cũ.
- [ ] Thêm unit test cho plan parsing, trace saving và replay.

### M2 - Tool registry và orchestration động

- [ ] Tạo `ToolRegistry` gồm name, description, input schema, output schema, permission, cost, latency hint.
- [ ] Thêm retrieval layer để chọn top-k tool theo task thay vì đưa toàn bộ tool vào context.
- [ ] Thêm validation trước khi gọi tool: schema, permission, rate limit, sandbox policy.
- [ ] Thêm fallback khi tool lỗi: retry có giới hạn, alternate tool, hoặc yêu cầu human approval.
- [ ] Log chi tiết tool decision: vì sao chọn tool, vì sao bỏ qua tool.

### M3 - Critic và evaluator

- [ ] Tạo `CriticAgent` để chấm điểm trace sau mỗi run.
- [ ] Định nghĩa scorecard: correctness, completeness, cost, latency, safety, reproducibility.
- [ ] Thêm evaluator tự động cho task có golden answer/test case.
- [ ] Thêm human review queue cho trace điểm thấp hoặc kết quả không chắc chắn.
- [ ] Lưu critic feedback vào trace để dùng cho skill discovery.

### M4 - Skill discovery và self-improvement

- [ ] Tạo pipeline chọn trace thành công để đề xuất reusable skill.
- [ ] Định nghĩa format `skills/*.yaml`: intent, preconditions, steps, tools, checks, examples.
- [ ] Thêm skill registry và retrieval theo intent/task.
- [ ] Cho planner ưu tiên skill phù hợp trước khi lập plan từ đầu.
- [ ] Thêm versioning cho skill và có rollback khi skill làm giảm benchmark.
- [ ] Thêm test benchmark trước/sau khi promote skill mới.

### M5 - Context và artifact management

- [ ] Tạo `ArtifactStore` lưu file, long output, screenshots, logs, dataset snapshots.
- [ ] Thay output lớn trong prompt bằng object reference: `artifact_id`, summary, mime type, size.
- [ ] Thêm compressor/summarizer cho observation dài.
- [ ] Thêm policy xóa/retention cho artifact theo workspace/run.
- [ ] Đảm bảo replay run vẫn đọc lại đúng artifact version.

### M6 - Production hardening

- [ ] Thêm auth/permission cho tool nguy hiểm: shell, network, file write, GitHub write.
- [ ] Thêm config sandbox theo environment: local, CI, production.
- [ ] Thêm OpenTelemetry/log structured cho plan, step, tool, critic.
- [ ] Thêm dashboard run history: status, cost, latency, score, failed step.
- [ ] Thêm CI: lint, typecheck, unit test, integration benchmark.
- [ ] Viết docs kiến trúc: planner-executor-critic-skill loop.

## Github issues để tạo

### Epic: Self-evolving agent loop

**Goal:** Agent có thể lập kế hoạch, thực thi, đánh giá, và rút skill từ trace thành công.

**Acceptance criteria:**

- Mỗi run có trace đầy đủ.
- Có critic score sau run.
- Có ít nhất 1 skill được đề xuất từ trace và dùng lại trong run sau.
- Có benchmark cho thấy skill reuse không làm giảm correctness.

### Issue: Implement TraceStore

**Labels:** `backend`, `agent`, `infra`

**Tasks:**

- Tạo schema run/step/tool/observation.
- Lưu trace dạng JSONL hoặc SQLite.
- Hỗ trợ query theo run_id, status, score.
- Thêm replay command.

### Issue: Build ToolRegistry with dynamic retrieval

**Labels:** `agent`, `tools`, `mcp`

**Tasks:**

- Chuẩn hóa tool metadata.
- Viết retrieval top-k theo intent.
- Validate input schema trước khi call.
- Log tool selection rationale.

### Issue: Add CriticAgent scorecard

**Labels:** `agent`, `eval`

**Tasks:**

- Định nghĩa scorecard.
- Chấm điểm trace sau run.
- Lưu feedback vào TraceStore.
- Flag run cần human review.

### Issue: Skill distillation pipeline

**Labels:** `agent`, `skills`, `eval`

**Tasks:**

- Lọc trace thành công.
- Sinh skill draft theo format YAML.
- Chạy benchmark trước khi promote.
- Version skill và cho rollback.

### Issue: Artifact references for long context

**Labels:** `context`, `infra`

**Tasks:**

- Tạo ArtifactStore.
- Lưu output lớn ngoài prompt.
- Đưa summary + artifact_id vào context.
- Đảm bảo replay đọc đúng artifact.

## Đề xuất cấu trúc repo

```text
.
├── README.md
├── docs/
│   ├── architecture.md
│   ├── tool-registry.md
│   └── self-evolution-loop.md
├── src/
│   ├── agent/
│   │   ├── planner.*
│   │   ├── executor.*
│   │   ├── critic.*
│   │   └── skill_registry.*
│   ├── tools/
│   │   ├── registry.*
│   │   └── adapters/
│   ├── traces/
│   │   └── trace_store.*
│   ├── artifacts/
│   │   └── artifact_store.*
│   └── evals/
│       ├── scorecard.*
│       └── benchmarks/
├── skills/
│   └── examples/
├── tests/
└── .github/
    ├── workflows/ci.yml
    └── ISSUE_TEMPLATE/
```

## README mở đầu để đưa lên GitHub (Đã được hợp nhất vào README.md)

```md
# Self-Evolving Agent Framework

Agent framework that moves beyond static tool orchestration by recording execution traces, evaluating outcomes, and distilling successful workflows into reusable skills.

## Core loop

1. Plan the task.
2. Execute tool-backed steps.
3. Store full execution trace.
4. Critique result quality, cost, latency, and safety.
5. Promote successful traces into reusable skills.
6. Reuse skills in future planning.

## Roadmap

- Trace-first agent runtime
- Dynamic tool registry and retrieval
- Critic/evaluator scorecard
- Skill discovery and versioning
- Artifact references for long-context control
- CI benchmarks for regression control
```

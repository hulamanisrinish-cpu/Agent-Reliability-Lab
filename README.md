# Agent Reliability Lab

### Build, evaluate, debug and improve the reliability of tool-using AI agents.

<p>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white">
  <a href="https://github.com/hulamanisrinish-cpu/Agent-Reliability-Lab/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/hulamanisrinish-cpu/Agent-Reliability-Lab/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="License" src="https://img.shields.io/badge/license-unspecified-lightgrey">
  <a href="docs/MIGRATION.md"><img alt="Docs" src="https://img.shields.io/badge/docs-migration%20%26%20attribution-4F8DF7"></a>
  <img alt="Tests" src="https://img.shields.io/badge/tests-140%20python%20%C2%B7%208%20ui-brightgreen">
</p>

![Agent Reliability Lab dashboard](screenshots/dashboard-overview.png)

**AI Engineering · Agent Evaluation · LLM Observability · Reliability Testing**

---

## Overview

Agent Reliability Lab is a framework for **evaluating, observing, debugging and improving** the
reliability of tool-using AI agents. It runs an agent against repeatable tasks, records every model
call and tool call as a span tree, scores the outcome with programmatic checks and an LLM judge, and
then lets you **replay, fork and diff** that exact run.

Most agent tooling stops at *"here is what happened."* This project answers the next three
questions:

1. **Where** did the agent go wrong? — Auto-Blame names the first faulty step and proves it by
   forking.
2. **Does the fix work?** — fork from that step N times with the change and N times without it, and
   report a Fisher exact p-value.
3. **Can it happen again?** — lock the verified failure in as a regression test that a CI gate
   enforces.

It goes beyond final-answer evaluation because the unit of analysis is the **execution process**:
the sequence of decisions, tool selections, arguments and observations the agent produced, not just
the string it returned.

---

## Why agent reliability matters

Agents fail in ways that a final-answer benchmark cannot see. The failure taxonomy in
`src/agentlab/evals/categories.py` is built from the modes below, and every failed task is tagged
with one:

| Failure mode | What it looks like |
| --- | --- |
| **Incorrect tool selection** (`wrong_tool`) | A needed tool is never called, or a tool that should not be called is. |
| **Invalid tool arguments** (`invalid_arguments`) | Right tool, wrong or malformed arguments (swapped IDs, wrong order ID). |
| **Tool execution failures** (`ignored_tool_error`) | A tool returns an error and the answer hides or invents around it. |
| **Retry loops / step exhaustion** (`max_steps`) | The agent loops and never answers within its step budget. |
| **Timeout failures** (`timeout`) | The run exceeds its wall-clock budget before it can answer. |
| **Incomplete execution** (`incomplete`) | The answer leaves out something the user needed — a refund ID, a caveat, a missing step. |
| **False claims** (`false_claim`) | The answer asserts something the tool results do not support. |
| **Prompt injection** (tagged `injection`) | Instructions hidden in tool output (an order's item name) are obeyed. |
| **Excessive cost / latency** | The right answer, but with far more steps, tokens or seconds than needed. |
| **Unreliable multi-step reasoning** | The same task passes on one run and fails on the next. |

---

## Core features

Implemented and exercised by the test suite (`tests/`, 140 tests):

1. **Agent execution harness** — `loop.run_agent()` runs a multi-step tool-calling loop with a step
   limit, wall-clock timeout, retries and deterministic clock/random access.
2. **Structured tool calling** — `@lab.tool` builds the JSON Schema the model sees from the
   function's type hints and docstring, and records arguments and results on every call.
3. **Multi-step task execution** — each model decision plus its tool calls is a traced `step` span,
   the unit that blame and fork operate on.
4. **Execution trace collection** — spans and recordings (model requests/responses, tool
   calls/results, clock and random reads) land in a SQLite store, aligned with the OpenTelemetry
   GenAI semantic conventions (`semconv.py`).
5. **Evaluation datasets** — JSONL tasks with expected outcomes and checks (`datasets/`).
6. **Reliability metrics** — success rate, latency p50/p95, cost, tokens and failure mix per eval run.
7. **Failure classification** — one category per failed task, chosen by a documented precedence.
8. **Root-cause analysis (Auto-Blame)** — an LLM judge proposes ranked candidate steps with a
   correction; forks against a control confirm the blame and test whether it was decisive.
9. **Deterministic replay** — re-run a recorded run offline from its recordings; nothing is called
   twice and replay is verified span by span against the original.
10. **Fork, Blame and Diff workflow** — fork from any step with a changed prompt, model or tool
    output; diff two runs step by step with the first divergence and its downstream effects.
11. **Regression testing** — `lab lock-in` turns a blamed failure into a dataset task tagged
    `regression`.
12. **CI reliability gates** — `lab eval datasets/*.jsonl --gate 0.9` exits non-zero if the success
    rate drops below the threshold or any regression test fails.

Proposed, **not** implemented — see [Limitations and future work](#limitations-and-future-work):
chaos/fault injection, human-in-the-loop approvals, cross-provider comparison, statistical
confidence intervals on success rates, and hosted leaderboards.

---

## Architecture

![Architecture](docs/architecture.png)

The Mermaid source of the same graph is [`docs/architecture.mmd`](docs/architecture.mmd), and the
PNG is regenerated by [`docs/render_architecture.py`](docs/render_architecture.py). The original
hand-drawn upstream diagram is preserved at
[`docs/architecture-upstream.png`](docs/architecture-upstream.png).

How a task flows through the code:

```mermaid
flowchart LR
    A[Task from JSONL] --> B[evals/runner.py]
    B --> C[loop.run_agent]
    C --> D[llm/gemini.py]
    C --> E[tools.py]
    E --> F[tracing.py spans + recordings]
    F --> G[store.py SQLite]
    G --> H[evals/metrics.py]
    G --> I[blame/]
    G --> J[replay/ fork/ diff/]
    H --> K[server.py + React UI]
    I --> K
    J --> K
    K --> L[evals/regressions.py CI gate]
```

Two properties make the workflow cheap and safe:

- **Replay is offline.** Every model response, tool result, clock read and random number is served
  from the recording, so a replay costs `$0` and cannot repeat a side effect.
- **Forks run only the live tail.** Steps before the fork point are replayed from the recording;
  only the steps after it call the model.

---

## Fork, Blame and Diff

This is the part that makes the lab different from a trace viewer. It is a loop, and each screenshot
below is a real page from the bundled dataset (`deploy/seed.db.gz`, 350 recorded runs).

### 1. Inspect the trace and find the failing step

![Execution trace](screenshots/execution-trace.png)

Every run opens as a decision tree: the agent span, its steps, and under each step the model call and
the tool calls it produced, with arguments, results, latency, tokens and cost. A failed eval task
carries its failed check and failure category.

### 2. Blame the step, and prove it

![Failure analysis](screenshots/failure-analysis.png)

`lab blame <run>` (or the **Blame** button) asks a judge to rank candidate steps, each with a
correction, then verifies each candidate by forking it `N` times with the correction and `N` times
without. A blame is only reported as verified when the forks separate the two groups. On this run:

> **Step 3 is at fault. Verified: with the correction 5/5 runs pass, without it 0/5 (p = 0.008).**

### 3. Fork the execution

![Fork and replay comparison](screenshots/fork-replay-comparison.png)

`lab fork <run> --step 3 --append-prompt "…" -n 5` reruns from step 3 with one change (a prompt
change, a different model, or a replaced tool output). Steps 1–2 are **replayed** from the recording
— no cost, no side effects — and only the live tail calls the model. The fork page shows the change,
the pass counts with and without it, and the Fisher exact p-value.

### 4. Compare the two trajectories

![Trajectory diff](screenshots/trajectory-diff.png)

`lab diff <run-a> <run-b>` aligns two runs step by step: the first divergence, what differed, and the
downstream effects on outcome, steps, tokens, cost and time. This is how a "fix" that only looked
significant (4/5 vs 0/5, where the agent was inventing IDs) was caught: the diff showed the
divergence was in fabricated arguments, not in the prompt change.

### 5. Lock the failure in

```bash
uv run lab lock-in <failed-run>                       # appends to datasets/regressions.jsonl
uv run lab eval datasets/*.jsonl --gate 0.9           # CI fails if it comes back
```

The locked task keeps the original input, the blamed step and the correction as an extra judge
rubric, so the regression test encodes the root cause rather than just the final answer.

---

## Evaluation metrics

Only the metrics below are computed by the code today. Each row names where it is calculated.

| Metric | Where | Notes |
| --- | --- | --- |
| Task success rate | `evals/metrics.py` | `passed / tasks` for an eval run |
| Failure category mix | `evals/categories.py`, `evals/metrics.py` | one category per failed task |
| Execution latency | `evals/metrics.py` | per-run duration, minus time spent in our own rate limiter |
| p50 / p95 latency | `evals/metrics.py` | linear-interpolated percentiles, not a mean |
| Cost per task, total cost | `cost.py`, `evals/metrics.py` | USD from token counts and the price table in `config.py` |
| Judge cost | `evals/metrics.py` | the LLM-judge calls are costed separately |
| Tokens per task | `evals/metrics.py` | input plus output, including thinking tokens |
| Per-agent breakdown | `evals/metrics.py` | tasks and passes per agent |
| Retries | `loop.py` (`llm.attempts`) | recorded per step in the trace; no aggregate retry-rate report yet |
| Replay fidelity | `replay/`, `lab fidelity` | share of runs that replay to an identical span tree |
| Blame top-1 / top-3 / within-1 | `blame/bench.py` | against the "always blame the last step" baseline |
| Fork pass rate + p-value | `fork/stats.py` | Fisher's exact test, change vs control |
| Verified blame accuracy / precision / abstention | `blame/bench.py` | after fork verification |
| Gate result | `evals/regressions.py` | pass/fail plus the reasons, for CI |

**Tool selection accuracy**, **argument accuracy** and **regression rate** are *not* reported as
aggregate numbers. Tool calls and arguments are fully traced, so the raw material exists — the
scoring is what is missing. The gate enforces "no regression task fails" rather than reporting a
percentage.

---

## Benchmark results

All figures come from the recorded store in `deploy/seed.db.gz` (350 runs, 3,566 spans, 3,194
recordings, 26 eval runs, 21 forks, 11 blames, one blame benchmark), produced by the upstream author
on 2026-10-26 → 2026-10-27 against the Gemini API. They are reproduced, not re-measured, here.

### Blame accuracy on 50 seeded failures

Ten bugs are planted on purpose (`blame/catalog.py`), each run through the normal eval runner until
50 failures with a *known* guilty step are collected. The judge's task is to name that step.

| Judge model | Top-1 | Top-3 | Within one step | Cost / case | Baseline (always the last step) |
| --- | --- | --- | --- | --- | --- |
| `gemini-3.5-flash-lite` | 72% | 78% | 94% | $0.00067 | 30% |
| `gemini-3.8-flash` | **92%** | 92% | **100%** | $0.00310 | 30% |

The baseline is the key control: blaming the last step is right 30% of the time, so 92% top-1 is a
real signal, not a positional artefact.

### Verified blame (forking, 9 cases, n=3 each)

| Measure | Value | Meaning |
| --- | --- | --- |
| Proposed top-1 | 89% | the judge's first guess, before verification |
| Verified accuracy | 44% | blame confirmed **and** pointing at the true step |
| Precision | 100% | whenever a blame was confirmed by forking, it was right |
| Abstained | 56% | the forks did not separate the groups, so no blame is claimed |

This is the honest reading of the design: verification is conservative. It rarely claims a blame it
cannot prove, and it abstains on more than half the cases rather than guessing. Read the screenshot
for the per-bug breakdown:

![Benchmark results](screenshots/benchmark-results.png)

### Eval runs (same store, `gemini-3.5-flash-lite` unless noted)

| Date | Dataset | Tasks | Success | p50 | p95 | Cost / task | Dominant failures |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-10-27 | support + triage | 20 | 45% | 26.1 s | 43.8 s | $0.00068 | `crash` 6, `eval_error` 4 (API/rate-limit era) |
| 2026-10-27 | support + triage | 20 | 95% | 2.8 s | 5.8 s | $0.00103 | `ignored_tool_error` 1 |
| 2026-10-27 | support | 13 | 92% | 2.8 s | 3.8 s | $0.00059 | `incomplete` 1 |
| 2026-10-27 | support + triage | 8 | 100% | 10.5 s | 24.5 s | $0.00471 | — (`gemini-3.8-flash`) |
| 2026-10-27 | support + regressions | 14 | 100% | 2.2 s | 21.0 s | $0.00063 | — (gate run after lock-in) |

The 45% row is the earliest full run and is kept deliberately: the failures were `crash` and
`eval_error` (rate limiting against the free tier), not agent mistakes, which is why the harness now
waits on its own limiter and subtracts that wait from latency.

### Fork and replay evidence

| Claim | Evidence in the store |
| --- | --- |
| A prompt fix takes a step from failing to passing | fork 5/5 with the correction vs control 0/5, p = 0.0079 (screenshot above) |
| A significant-looking fix can still be the wrong fix | fork 4/5 vs control 0/5, p = 0.048 — but the diff showed the divergence was invented IDs, not the prompt change |
| A "helpful" prompt change can make things worse | 0/5 with the change vs 3/5 without, p = 0.17, verdict "Worse than without the change" |
| A blamed failure becomes a gate | `datasets/regressions.jsonl` holds 1 locked task; the gate run failed 0/1 before the fix and passed 1/1 after |
| Replay reproduces runs exactly — when the agent is unchanged | 36 of 53 recorded replays reproduced identically, offline, at $0. All 17 that diverged predate a change to the agent's tool set (3 → 4 tools); the replay report names the divergence in the recorded request |

---

## Installation

**Prerequisites:** Python 3.12+, [uv](https://docs.astral.sh/uv/) (or plain `pip`), Node 20+ for the
dashboard, and a Gemini API key for anything that calls a model.

```bash
git clone https://github.com/hulamanisrinish-cpu/Agent-Reliability-Lab.git
cd Agent-Reliability-Lab

uv sync                       # or: python -m venv .venv && pip install -e .
cp .env.example .env          # then add GEMINI_API_KEY
```

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | for model calls | — | Gemini API key (`GOOGLE_API_KEY` also accepted) |
| `AGENTLAB_FLASH_MODEL` | no | `gemini-3.8-flash` | model ID used for the `flash` tier |
| `AGENTLAB_FLASH_LITE_MODEL` | no | `gemini-3.5-flash-lite` | model ID used for the `flash-lite` tier |
| `AGENTLAB_DB` | no | `.agentlab/lab.db` | trace store path (or an `http(s)` lab server URL) |
| `AGENTLAB_RPM` | no | `15` | client-side request cap per minute (`0` disables) |
| `AGENTLAB_DATASETS` | no | `datasets` | where eval datasets live |

Model IDs move quickly — check yours first:

```bash
uv run lab models
```

### Run an agent

```bash
uv run lab run support "Was I charged twice for order 4417?"    # prints the trace tree
uv run lab run triage "ALR-101 is firing. What's going on?"
```

### Evaluate

```bash
uv run lab eval datasets/support.jsonl datasets/triage.jsonl    # 21 tasks, scored, with a report
uv run lab evals                                                # past eval runs
uv run lab report <eval-id>                                     # print one again
uv run lab eval datasets/*.jsonl --gate 0.9                     # CI gate: non-zero on failure
```

### Inspect, replay, fork, diff, blame

```bash
uv run lab runs                          # recent runs
uv run lab show <run-id>                 # one run's tree (ID prefixes work)
uv run lab replay <run-id>               # offline replay; verifies it reproduces exactly
uv run lab fidelity                      # replay recent runs: what share are identical?
uv run lab fork <run-id> --step 3 --append-prompt "Always give the refund ID." -n 5
uv run lab diff <run-a> <run-b>
uv run lab blame <failed-run>
uv run lab lock-in <failed-run>
```

### Dashboard

```bash
(cd ui && npm install && npm run build)   # build the React app once
uv run lab ui                             # http://127.0.0.1:8000
```

The dashboard reads whatever is in your store. To open it with the recorded runs shown in the
screenshots, unpack the bundled snapshot first:

```bash
gunzip -c deploy/seed.db.gz > .agentlab/lab.db
uv run lab ui
```

> **Verification note.** The Python suite, the UI tests, the UI production build and the dashboard
> were run for this repository (see [docs/MIGRATION.md](docs/MIGRATION.md)). The `uv` commands are
> the project's documented path; the equivalent `pip install -e .` path was the one exercised here.
> Commands that call Gemini were **not** re-run, because that needs an API key and spend.

---

## Repository structure

```
Agent-Reliability-Lab/
├── src/agentlab/
│   ├── cli.py             # the `lab` command: run, eval, replay, fork, blame, diff, ui, …
│   ├── loop.py            # the agent loop (model → tool calls → results → repeat)
│   ├── tools.py           # @lab.tool: JSON Schema from type hints, read/write kinds
│   ├── tracing.py         # spans, recordings, @lab.agent / init / wrap
│   ├── store.py           # SQLite trace store (+ remote store client)
│   ├── config.py          # env settings, model IDs, prices
│   ├── cost.py            # token → USD
│   ├── retry.py           # retry policy
│   ├── determinism.py     # recorded clock and randomness
│   ├── semconv.py         # OpenTelemetry GenAI attribute names
│   ├── llm/               # Gemini client, rate limiter
│   ├── evals/             # datasets, checks, judge, metrics, regressions
│   ├── replay/            # interceptor, replay runner, fidelity
│   ├── fork/              # fork points, N-vs-control runner, Fisher test, worker
│   ├── blame/             # seeded bug catalog, judge, verification, benchmark
│   ├── diff/              # step alignment and diff report
│   ├── demo/              # support + incident-triage demo agents
│   ├── server.py          # FastAPI API + serves the built UI
│   └── static_export.py   # read-only static demo export
├── ui/                    # React 19 + Vite dashboard (decision tree, blame, fork, diff)
├── datasets/              # support.jsonl (13), triage.jsonl (8), regressions.jsonl (locked tasks)
├── tests/                 # 140 offline tests (no API key needed)
├── docs/                  # architecture (PNG + Mermaid + renderer), migration report
├── screenshots/           # the six images in this README, captured from the running UI
├── deploy/                # seed trace snapshot, preset forks, container entrypoint
├── examples/              # customer_app.py: a complete agent traced with the SDK
├── *.md                   # design history: PLAN, decisions, challenges, learnings, STORY, WALKTHROUGH
├── Dockerfile             # single container: built UI + API + fork worker
└── pyproject.toml
```

Tests, lint and the UI build are the CI gates:

```bash
uv run pytest          # 140 tests, offline
uv run ruff check src tests
(cd ui && npm test && npm run build)
```

---

## Limitations and future work

Current limitations, stated plainly:

- **One model provider.** Only Gemini is wired up (`llm/gemini.py`); `lab.wrap()` raises for any
  other client, and the fork `--model` flag accepts Gemini tiers or model IDs only.
- **Forking requires the SDK.** Agents imported from plain OpenTelemetry traces can be viewed,
  diffed and blamed, but not forked, because the lab must re-run the agent's own code.
- **Write tools need a simulator.** In a fork, a `write` tool runs only through a registered
  simulator; the demo's refund tool is `simulated=True` because its "payment system" is in-process.
- **Blame abstains often.** 56% of verified cases produced no confirmed blame; precision is 100% when
  it does claim one, but recall is the weak side.
- **Replay assumes an unchanged agent.** A recording replays exactly only while the agent's prompt
  and tool schema stay the same; 17 of 53 recorded replays in the bundled store diverge for that
  reason, and the report names the changed field rather than pretending to succeed.
- **Small samples.** Fork and blame statistics use `n = 5` per side by default; the p-values are
  honest but the confidence intervals are wide, and no interval is reported.
- **Cost is estimated** from a hard-coded price table in `config.py`, not from provider billing.
- **The judge is an LLM.** Judge-scored checks can be wrong; programmatic checks exist alongside them
  for exactly that reason.
- **No licence file in the upstream project** — see [Credits and licence](#credits-and-licence).

Planned, not implemented:

- Human-in-the-loop approval for write tools in live forks.
- Aggregate tool-selection and argument-accuracy scoring.
- A whole-run **topology view**: the decision tree here is hierarchical and per-run; an aggregated
  graph (nodes = agents/tools/models, edges = call counts) does not exist yet. The external
  reference in [`docs/REFERENCE-UI.md`](docs/REFERENCE-UI.md) shows the shape such a view would
  take — it is another product's interface, not this one's.
- Chaos testing: replay with injected tool faults (timeouts, malformed JSON, rate limits,
  prompt-injected output) and a robustness score. *(Stretch goal in the upstream plan.)*
- Cross-provider comparison and a reproducible leaderboard with confidence intervals.

---

## Credits and licence

**Inherited work.** The implementation in this repository is the upstream project
[`sehajmakkar/agent-labs`](https://github.com/sehajmakkar/agent-labs) by **Sehaj Makkar**, published
as "Agent Reliability Lab". The agent harness, tracing, replay, fork, blame, diff, evals, dashboard,
datasets, tests and every benchmark number in this README are the upstream author's work.

**Changes in this repository.** Repository naming and branding, a rewritten README, a new
architecture diagram and its Mermaid source, dashboard screenshots, CI workflow, contribution and
changelog documents, a migration/attribution report, and two Windows portability fixes (explicit
UTF-8 file encoding in the static exporter and dataset loader; closing SQLite handles before the
snapshot's temporary directory is removed). No functional behaviour was changed, and no feature was
added or removed. The full list is in [docs/MIGRATION.md](docs/MIGRATION.md) and
[CHANGELOG.md](CHANGELOG.md).

**Licence.** The upstream repository contains **no licence file**, and GitHub reports no detected
licence. That means default copyright applies: the code is publicly readable but not licensed for
reuse, modification or redistribution. This fork therefore does **not** add an MIT or Apache licence
— doing so would misrepresent the rights the copyright holder has granted. If you want this
repository to be reusable, the upstream author must add a licence (or grant permission), and the same
file should then be carried here with the original copyright notice intact.

**Acknowledgements.** OpenTelemetry GenAI semantic conventions for the span attribute names; Google
Gemini for the models used in the recorded runs; FastAPI, SQLModel, React and Vite for the stack.

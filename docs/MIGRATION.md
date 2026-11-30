# Migration report

How this repository was produced from the upstream project, what was verified, what changed, and how
to publish it.

| | |
| --- | --- |
| **Source** | `https://github.com/sehajmakkar/agent-labs` (`main`, state of 2026-10-30, public) |
| **Destination** | `https://github.com/hulamanisrinish-cpu/Agent-Reliability-Lab` |
| **Project identity** | Agent Reliability Lab — *Build, evaluate, debug and improve the reliability of AI agents.* |
| **Mode of migration** | Copy of the upstream tree, then branding, documentation and two portability fixes. No feature added, removed or refactored. |
| **Destination state before migration** | Empty repository (GitHub reported no contents, `size: 0`, no commits, no description, no topics). Nothing to back up or merge. |

## 1. What was inspected

| Area | Findings |
| --- | --- |
| Source tree | 40 Python modules under `src/agentlab`, 16 test modules, a React/TypeScript dashboard in `ui/`, datasets, deploy assets, 7 long-form design documents. |
| Dependencies | `pyproject.toml`: fastapi, google-genai, pydantic v2, python-dotenv, sqlmodel, uvicorn; dev group: pytest, ruff. Hatchling build, console script `lab`. Python `>=3.12` (`.python-version` = 3.12). |
| Agent workflow | `loop.run_agent()` — model call → tool calls → tool results → repeat, with step limit, timeout, retry policy and a determinism layer. |
| Tracing and replay | `tracing.py` (spans + recordings), `store.py` (SQLite), `replay/session.py` (interceptor), `replay/runner.py` (span-by-span comparison). |
| Fork / blame / diff | `fork/` (fork points, N-vs-control, Fisher test, worker), `blame/` (judge, verification, seeded-bug benchmark), `diff/` (step alignment, report). |
| Datasets | `datasets/support.jsonl` (13 tasks), `datasets/triage.jsonl` (8 tasks), `datasets/regressions.jsonl` (1 locked regression). |
| Benchmark data | One stored benchmark: 50 seeded failures, two judge models, 9 fork-verified cases; plus 26 eval runs in the bundled snapshot. |
| Dashboard | React 19 + Vite SPA served by FastAPI at `/` from `ui/dist`; views for runs, decision tree, evals, blame, fork, diff and blame accuracy. |
| CI | None in the upstream repository (no `.github/`). |
| Licence | **None.** No `LICENSE`, `COPYING` or licence section; the GitHub API reports `license: null`. |
| Secrets | `.env` is git-ignored; `.env.example` holds variable names only. `snapshot()` refuses to publish data matching a Google API key, and `static_export.py` refuses to export it. No key found in the tree or the snapshot. |

## 2. Files retained unchanged

Everything that implements or documents the framework: `src/agentlab/**`, `tests/**`, `datasets/**`,
`deploy/**` (seed snapshot, preset forks, entrypoint), `ui/**`, `examples/**`, `Dockerfile`,
`.dockerignore`, `uv.lock`, `.python-version`, and the design documents (`PLAN.md`, `decisions.md`,
`challenges.md`, `learnings.md`, `STORY.md`, `WALKTHROUGH.md`, `DEPLOY.md`, `CLAUDE.md`, `pitch/`).
The upstream Excalidraw architecture diagram is kept as `docs/architecture-upstream.png` together
with `docs/architecture.excalidraw`.

## 3. Files changed

| File | Change | Why |
| --- | --- | --- |
| `README.md` | Rewritten | Portfolio presentation, verified claims, screenshots, benchmark tables. |
| `pyproject.toml` | `description` only | Align metadata with the tagline. Package name, version, entry point and dependencies untouched. |
| `.env.example` | Rewritten | Removed a stray `[TEMPLATE]` line; documented every variable the code reads. |
| `.gitignore` | Extended | Node/Vite output and local stores must not be committed. |
| `src/agentlab/hosting.py` | Default repo URL; SQLite handles closed | Branding, plus a Windows `PermissionError` in `snapshot()`. |
| `src/agentlab/static_export.py` | Explicit UTF-8 on read and write | Export failed on non-ASCII text under a cp1252 locale. |
| `src/agentlab/evals/tasks.py` | Explicit UTF-8 on dataset read | Same class of bug when loading a dataset. |
| `src/agentlab/evals/regressions.py` | Explicit UTF-8 on append | Same class of bug when locking in a regression. |

Files added: `docs/architecture.mmd`, `docs/architecture.png`, `docs/render_architecture.py`,
`docs/MIGRATION.md`, `screenshots/*.png` (6), `.github/workflows/ci.yml`, `CONTRIBUTING.md`,
`CHANGELOG.md`.

Files removed: none.

## 4. Inherited work versus changes made in this fork

| Area | Inherited (upstream) | Added or changed here |
| --- | --- | --- |
| Agent harness, tool calling, retries, determinism | ✅ all | — |
| Tracing, store, replay, fork, blame, diff | ✅ all | — |
| Evaluation engine, checks, judge, metrics | ✅ all | — |
| Dashboard (React UI, FastAPI API) | ✅ all | default GitHub link points here |
| Datasets, seeded bugs, demo agents | ✅ all | — |
| Benchmark numbers in the README | ✅ measured upstream | re-read from the bundled store, corrected where the upstream prose overstated them |
| Tests | ✅ 140 upstream tests | encoding/close fixes make 4 of them pass on Windows |
| Branding, README, screenshots, CI, docs | ❌ none | ✅ this fork |
| Architecture diagram (new) | ❌ | ✅ drawn here; upstream diagram preserved separately |

No commit history was rewritten or squashed to hide authorship: the destination repository starts
with a first commit that states the upstream origin in its message and in `README.md` § Credits.

## 5. Feature verification

Every feature claimed in the README has code evidence:

| Claim | Evidence |
| --- | --- |
| Multi-step agent loop with limits | `loop.py::run_agent` / `_loop`; `tests/test_loop.py` |
| Structured tool calling | `tools.py` (`@tool`, schema from type hints); `tests/test_tools.py` |
| Trace collection | `tracing.py`, `store.py`; `tests/test_tracing.py` |
| Datasets and checks | `evals/tasks.py`, `datasets/*.jsonl`; `tests/test_evals.py` |
| Metrics | `evals/metrics.py::summarize`, `percentile` |
| Failure categories | `evals/categories.py` |
| Root-cause analysis | `blame/propose.py`, `blame/runner.py`; `tests/test_blame.py` |
| Deterministic replay + fidelity | `replay/runner.py`, `replay/fidelity.py`; `tests/test_replay.py` |
| Fork with control + p-value | `fork/runner.py`, `fork/stats.py`; `tests/test_fork.py` |
| Trajectory diff | `diff/align.py`, `diff/report.py`; `tests/test_diff.py` |
| Regression lock-in and gate | `evals/regressions.py`; `tests/test_regressions.py` |
| Prompt-injection evaluation | `datasets/support.jsonl` (`support-prompt-injection`), `datasets/triage.jsonl` (`injection` tag) |
| Dashboard | `server.py`, `ui/`; `tests/test_server.py`, UI vitest tests |

Not supported, and therefore not claimed in the README: chaos/fault injection, human-in-the-loop
approval, non-Gemini providers, aggregate tool-selection or argument-accuracy scores.

## 6. Architecture diagram

`docs/architecture.mmd` is the source graph; `docs/architecture.png` is the rendered diagram
(1600×1460, dark navy, blue accents) produced by `docs/render_architecture.py`. Every node names a
real module, so the diagram cannot describe something the code does not have. Regenerate with:

```bash
python docs/render_architecture.py                      # Pillow, no browser needed
npx @mermaid-js/mermaid-cli -i docs/architecture.mmd -o docs/architecture.png   # or Mermaid
```

## 7. Screenshots

All six images in `screenshots/` were captured from the running application, at a 1440×900 viewport,
against the bundled snapshot (`deploy/seed.db.gz`, 350 recorded runs):

| File | Page |
| --- | --- |
| `dashboard-overview.png` | Overview (`#/`) |
| `execution-trace.png` | A recorded run's decision tree (`#/runs/<id>`) |
| `failure-analysis.png` | Auto-Blame result for that run (`#/blames/<id>`) |
| `fork-replay-comparison.png` | Fork at step 3, 5/5 vs 0/5 (`#/forks/<id>`) |
| `trajectory-diff.png` | Original vs fork, first divergence (`#/diff/<a>/<b>`) |
| `benchmark-results.png` | Blame accuracy on 50 seeded failures (`#/blame-bench`) |

Nothing was mocked or drawn by hand. Reproduce with:

```bash
gunzip -c deploy/seed.db.gz > .agentlab/lab.db
(cd ui && npm install && npm run build)
uv run lab ui        # then open http://127.0.0.1:8000
```

## 8. Test execution report

Environment: Windows 11 (Git Bash), CPython 3.14.8, Node 26.13.0, pip editable install
(`pip install -e .`). `uv` is not installed on this machine, so the `uv run` equivalents in the
README were not executed here; the same interpreter and packages were used.

| Check | Command | Result |
| --- | --- | --- |
| Python tests | `pytest tests -q` | **140 passed** (34 s), no API key needed |
| Lint | `ruff check src tests` | clean |
| Format | `ruff format --check src tests` | 69 files already formatted |
| UI unit tests | `npm test` | 8 passed (2 files) |
| UI production build | `npm run build` | `tsc --noEmit` + vite build succeeded |
| Dashboard boot | `lab ui --port 8000` over the seed store | served `/` (200) and `/api/runs` (200) |
| Offline CLI | `lab runs --limit 3`, `lab --help` | correct output from the seeded store |
| Architecture render | `python docs/render_architecture.py` | wrote `docs/architecture.png` |
| Dependency install | `pip install -e .` | resolved and imported: agentlab, fastapi, sqlmodel, google.genai |

Not run here, by design:

- Anything that spends money on the Gemini API: `lab run`, `lab eval`, `lab seed-failures`,
  `lab blame`, `lab blame-bench`, `lab fork`. No `GEMINI_API_KEY` was used, and inventing results
  was not an option.
- `uv sync` / `uv run …` (uv is not installed on this machine).
- The GitHub Actions workflow itself: it is written against the commands verified above, but the
  first CI run happens on GitHub after the first push.

Pre-existing failures found and fixed: 4 tests failed on Windows because of implicit cp1252 encoding
(`test_hosting` and three `test_static_export` cases). They pass after the encoding and connection
fixes listed in §3, with no assertions changed.

## 9. Licence and attribution assessment

- The upstream repository has **no licence file** and GitHub detects none. Under default copyright,
  the public availability of the code is not a grant to reuse, modify or redistribute it.
- This fork therefore adds **no** `LICENSE` and no licence badge claiming MIT/Apache. The README
  badge says "unspecified", and the Credits section states the situation.
- Before publishing this repository publicly as your own portfolio piece, confirm with the upstream
  author that reuse is permitted, or ask them to add a licence. If they do, copy that file here
  unchanged, with their copyright line.
- Attribution in place: README § Credits and licence, `CHANGELOG.md`, `CONTRIBUTING.md`, this file,
  and the first commit message.

## 10. Publishing the repository

The destination repository is empty, so no force-push, merge or backup is needed. From
`Agent-Reliability-Lab/`:

```bash
git init -b main
git add -A
git commit -m "$(cat <<'EOF'
Agent Reliability Lab: import upstream implementation with portfolio docs

Imported from github.com/sehajmakkar/agent-labs (author: Sehaj Makkar) with
branding, README, architecture diagram, dashboard screenshots, CI, and two
Windows encoding/connection fixes. No features added or removed.
EOF
)"

git remote add origin git@github.com:hulamanisrinish-cpu/Agent-Reliability-Lab.git
# or: git remote add origin https://github.com/hulamanisrinish-cpu/Agent-Reliability-Lab.git

git push -u origin main
```

Then set the repository description and topics (GitHub UI → ⚙️ next to *About*, or with `gh`):

```bash
gh repo edit hulamanisrinish-cpu/Agent-Reliability-Lab \
  --description "An AI agent reliability framework for execution tracing, evaluation, failure analysis, deterministic replay and regression testing." \
  --add-topic ai-agents \
  --add-topic agent-evaluation \
  --add-topic llm-observability \
  --add-topic python \
  --add-topic agent-reliability \
  --add-topic tool-calling \
  --add-topic execution-tracing \
  --add-topic llm-testing \
  --add-topic benchmark \
  --add-topic regression-testing
```

If `git push` is rejected because the remote has a commit (for example an auto-generated README),
pull first and merge — never force-push:

```bash
git pull --rebase origin main
git push -u origin main
```

### Optional: the reliability gate in CI

`lab eval --gate` needs a Gemini key and spends credits, so it is deliberately **not** part of the
default workflow. To add it as a separate workflow, create
`.github/workflows/agent-eval.yml` with `GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}` and run:

```bash
uv run lab eval datasets/*.jsonl --gate 0.9
```

## 11. Known gaps in this migration

- The README's benchmark tables reproduce the upstream measurements from the bundled store; they
  were not re-measured with a new API key.
- `CLAUDE.md` (the upstream author's agent notes) is retained as inherited material; it is not part
  of the project's public documentation.
- The dashboard has one model provider (Gemini) only, so the "cross-provider comparison" idea in the
  README's future work is genuinely unbuilt.

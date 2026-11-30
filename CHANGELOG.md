# Changelog

All notable changes to this repository. The project follows a phase-based history: the upstream
author built the lab in stages and documented each one in `PLAN.md`, `decisions.md` and
`learnings.md`.

## 0.2.0 — Repository migration and documentation (this fork)

Branding, documentation and portability only. No feature was added, removed or changed.

### Added

- `README.md` rewritten as a portfolio document: overview, failure taxonomy, verified feature list,
  architecture, Fork/Blame/Diff walkthrough, metric definitions, benchmark tables, installation,
  repository structure, limitations and licence/attribution.
- `docs/architecture.mmd` (Mermaid source) and `docs/architecture.png` (rendered diagram), plus
  `docs/render_architecture.py` to regenerate the PNG offline.
- `screenshots/` with six captures from the running dashboard (`lab ui`) over the bundled trace
  snapshot: overview, execution trace, blame, fork comparison, trajectory diff, blame accuracy.
- `.github/workflows/ci.yml`: ruff, the offline pytest suite on Python 3.12 and 3.13, and the UI
  tests and production build.
- `docs/MIGRATION.md`: migration report, inherited-vs-modified inventory, licence assessment, test
  report and publishing commands.
- `docs/REFERENCE-UI.md`: a labelled external reference (a third-party topology view) for a planned
  whole-run graph view, with what implementing it would involve. Clearly marked as not this
  project's interface.
- `CONTRIBUTING.md` and this `CHANGELOG.md`.

### Changed

- Repository identity standardised as **Agent Reliability Lab**; the dashboard's default "GitHub"
  link now points at this repository (`AGENTLAB_REPO_URL` still overrides it).
- `pyproject.toml` description aligned with the project tagline (package name, imports and public
  API unchanged).
- `.env.example` cleaned up and expanded with the optional variables the code actually reads.
- `.gitignore` extended for Node/Vite build output and local trace stores.
- The upstream Excalidraw diagram is preserved as `docs/architecture-upstream.png`.

### Fixed (Windows portability)

- `static_export.py`, `evals/tasks.py`, `evals/regressions.py`: file reads and writes now specify
  UTF-8 explicitly, so exporting or loading a dataset with non-ASCII text no longer fails on a
  cp1252 default locale.
- `hosting.py`: the SQLite connections used by `snapshot()` are closed before the temporary
  directory is removed, fixing `PermissionError` on Windows.

### Verification

`pytest` 140/140 passing, `ruff check` clean, `ruff format --check` clean, `npm test` 8/8 and
`npm run build` succeeding. Details in [docs/MIGRATION.md](docs/MIGRATION.md).

---

## 0.1.0 — Upstream snapshot

Imported from [`sehajmakkar/agent-labs`](https://github.com/sehajmakkar/agent-labs) at commit state
of 2026-10-30. Upstream features, as measured by its own run store:

- Agent harness with tool calling, step limits, timeouts and retries (`src/agentlab/loop.py`).
- Structured tools with JSON Schema from type hints and read/write kinds (`tools.py`).
- Execution tracing into a SQLite store, aligned with OpenTelemetry GenAI conventions.
- Evaluation datasets, programmatic checks, an LLM judge and failure categories (`evals/`).
- Deterministic replay from recordings, verified span by span (`replay/`).
- Fork from any step with a change, N runs against a control, Fisher's exact test (`fork/`).
- Auto-Blame with fork verification, and a seeded-bug benchmark (`blame/`).
- Trajectory diff with first divergence and downstream effects (`diff/`).
- Regression lock-in and a CI reliability gate (`evals/regressions.py`).
- React dashboard: decision tree, evals, blame, fork and diff views (`ui/`).
- Seeded trace snapshot, preset forks and a container entrypoint (`deploy/`).

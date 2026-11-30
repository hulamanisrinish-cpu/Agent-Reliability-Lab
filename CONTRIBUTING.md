# Contributing

Thanks for looking at Agent Reliability Lab. This repository is derived from
[`sehajmakkar/agent-labs`](https://github.com/sehajmakkar/agent-labs); the implementation and its
design notes are the upstream author's work. See [docs/MIGRATION.md](docs/MIGRATION.md) for what was
changed here.

## Local setup

```bash
uv sync                       # or: python -m venv .venv && pip install -e .
cp .env.example .env          # optional: GEMINI_API_KEY, for anything that calls a model
```

The whole test suite is offline and needs no API key:

```bash
uv run pytest                 # 140 tests
uv run ruff check src tests
uv run ruff format --check src tests
```

For the dashboard:

```bash
cd ui
npm install
npm test                      # vitest: layout and static-url helpers
npm run build                 # tsc --noEmit && vite build
```

## What a good change looks like

- **Keep the offline path offline.** Tests must not call a model. Use `tests/fakes.py` and the
  recorded fixtures; a new behaviour usually needs a new fake response rather than a live call.
- **A feature is not done without a trace.** Anything that touches the agent loop should produce
  spans through `agentlab.tracing`, so it stays replayable.
- **Blame and fork claims must be verifiable.** If you change scoring, blame or the fork statistics,
  say in the pull request which run IDs or benchmark you re-ran, and include the numbers.
- **Do not change recorded-run semantics casually.** `docs/decisions.md` explains why the trace
  format, span attributes and determinism boundary look the way they do; a change there breaks
  existing recordings. If you must change an agent's prompt or tool schema, note that older
  recordings will no longer replay exactly (the replay report names the divergence).
- **Windows matters.** Open files with an explicit `encoding="utf-8"` and close SQLite connections
  explicitly — both were real bugs here.

## Style

- Python 3.12+, `ruff` with the repository configuration (`line-length = 100`, rules `E,F,I,B,UP`).
- Type hints on public functions; docstrings explain *why*, not just *what*.
- Comments are prose, in the same voice as the surrounding code — the codebase is written to be read.
- UI: React 19 + TypeScript, no new runtime dependencies without a reason.

## Commits and pull requests

- One logical change per commit; the subject line says what changed, the body says why.
- Run the CI checks locally before pushing (`pytest`, `ruff`, `npm test`, `npm run build`).
- Reference the run IDs, dataset tasks or benchmark IDs that demonstrate the change where relevant.

## Licence and attribution

The upstream project has **no licence file**, so default copyright applies: please do not add files
that relicense the project, and keep existing notices and attribution intact. If you are the
copyright holder and want a licence added, that decision belongs in an issue first.

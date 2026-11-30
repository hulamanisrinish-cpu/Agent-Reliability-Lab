# External UI reference: whole-run topology view

![Reference topology view](reference-topology-ui.png)

## What this image is

This is a screenshot of **tracesage**, a third-party agent-observability interface. It is **not** a
screenshot of Agent Reliability Lab, it is not produced by this repository, and nothing in this
project renders this view today. It is kept here only as a design reference for a feature that does
not exist yet, so the README cannot be read as claiming it.

The reference is included at the request of the repository owner. If the rights holder objects,
delete this file and the image; no code depends on either.

## What it shows

| Element | In the reference | In Agent Reliability Lab today |
| --- | --- | --- |
| Run list with status dots and step counts | left rail | `#/runs`, run status and step count in the table |
| Timeline of spans with inputs/outputs, latency and open buttons | right rail | the run page's Decision tree, Conversation and Replays & forks tabs, plus the span inspector |
| Aggregated **topology graph**: nodes grouped by layer (chain, agent, MCP server, tool, LLM, retriever), edges weighted by call count | centre | **missing** — the tree is hierarchical and per-run, not aggregated across a run |
| Tools grouped by source, with call counts and failures | floating panel | tool calls are visible per step in the tree, not aggregated by source |
| Live counters (running / dropped / connected) | top bar | **missing** — this is a single-user local lab, not a live fleet view |

## What building it would take

Not a redesign — an aggregation view over data the lab already records:

1. **API.** A `GET /api/runs/{run_id}/topology` endpoint in `server.py` that groups spans by
   `kind` (`invoke_agent`, `step`, `llm`, `tool`) and by tool name, counts edges from
   `parent_span_id`, and sums tokens, cost and failures per node. The spans are already in the
   store; `store.spans(run_id)` returns everything needed.
2. **UI.** A new page using `@xyflow/react` (already a dependency, used by `TraceTree.tsx`),
   laid out by layer instead of by hierarchy.
3. **Honesty constraint.** A topology view must not imply live streaming or multi-tenant tracing:
   the lab reads a recorded SQLite store, so counts are per-run or per-store, not "connected
   sessions".
4. **Tests.** A store-level test for the aggregation (counts and edges) and a UI test for the layout
   helper, in the style of `tests/test_server.py` and `ui/src/lib/layout.test.ts`.

Until that exists, the per-run decision tree is the supported way to inspect an execution, and
Auto-Blame is the supported way to find the faulty step.

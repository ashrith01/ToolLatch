# ToolLatch evaluation

The benchmark searched 44,453 tool definitions on a source-held-out split of
the [pinned ToolRetrieval dataset](https://huggingface.co/datasets/mteb/ToolRetrieval/tree/76d45e560059754e289ea202462865a585679619).
The 603 Validation requests came from five sources. The 4,861 Test requests
came from 26 other sources. The development sources were APIGen, ToolBench,
and ReverseChain. The sealed runs used raw query text and positive reference
labels. The duplicate audit found zero raw or normalized exact cross-split
duplicates, one shared template group and 80 near-template pairs. All rows
were retained.

## Read the results

- [results.json](results.json) contains the final configuration’s metrics, the historical BM25 reference aggregates, and SHA-256 provenance for the original run.
- [grades.csv](grades.csv) contains one numerical row per held-out request for the final configuration. It contains the source, target count, hit counts and recorded timing.
- [Replay the published results](#replay-the-published-results) from the public grade export.

Pooled Completeness@10 weights each request equally. Equal-source Completeness@10
averages the completion rates of sources in the split. Union coverage counts a
request if the full candidate set contains every reference tool. Complete@30
extends the same greedy selection to 30 for measurement. Warm p95 uses
nearest-rank timing after excluding the first three requests in each split.
The original run used PyTorch MPS on an Apple M4 with FP16 embeddings. CPU mode
uses FP32 and can produce different rankings and timings.

## Replay the published results

From the repository root, run:

```bash
python3 evaluation/verify.py
```

This command checks `public_grade_export_sha256` in [results.json](results.json)
and recomputes the sealed Validation and Test metrics for Clause-Coverage
Greedy from [grades.csv](grades.csv). It uses saved hits and timings and runs
offline with Python 3.12’s standard library. The original protocol, prediction
seal and grade hashes are provenance references to the experiment archive.
The full ToolRet comparison and mock workflow checks below are historical
summaries. The public replay covers the sealed retrieval export.

## Execution checks

The **host reliability gate** supplied known-good tools for all four mock
workflows. Passes increased from **0/4 to 3/4**, and the preservation and
history checks found **zero unintended writes**. The refund workflow stopped
on read retries before attempting a write.

The **live discovery check** searched a separate 1,598-tool mock MCP catalog.
A fixed shortlist (A), prerequisite lookup (B), and server-scoped search (C)
each passed **0/4** workflows. Pre-turn routing (D) matched **3/15** reference
tools on the primary route and **2/15** on its pivot. Both were below the
**10/15** gate, so Arm D stopped before workflow execution.

## Full ToolRet comparison

The follow-up used the ToolRet authors’ pinned [query release](https://huggingface.co/datasets/mangopy/ToolRet-Queries/tree/b8c76ad3349ff17497b6bdb28bb5b8f61a0f6445)
and [tool catalog](https://huggingface.co/datasets/mangopy/ToolRet-Tools).
The 7,961 queries, 44,453 tools, and mean of 1.77 reference tools per query
match Arcade’s description of the released data. Every catalog ID and parsed
definition matched ToolLatch’s frozen index. We kept all 35 sources and all
rows, including one blank request and the 197 ToolBench-SAM queries previously
set aside from the sealed evaluation. The frozen Clause-Coverage Greedy
configuration ran on each raw query. All 5,464 top-ten rankings on the
original Validation and Test splits matched the sealed predictions exactly.

| System and evaluation set | Queries | Completeness@10 | Recall@10 |
| --- | ---: | ---: | ---: |
| **ToolLatch, full ToolRet** | **7,961** | **39.15% (3,117/7,961)** | **48.56%** |
| **ToolLatch, held out from development** | **5,661** | **35.14% (1,989/5,661)** | **42.56%** |
| ToolLatch BM25 reference, full ToolRet | 7,961 | 30.59% (2,435/7,961) | 39.13% |
| Arcade BM25 reference, published full ToolRet | 7,961 | 28.82% | 37.0% |
| Arcade Tool Recommendation, published full ToolRet | 7,961 | 45.23% | 55.2% |

The 5,661-query row is a recalculation from saved grades that excludes all
2,300 development query IDs. It combines the 5,464 original Validation and
Test queries with 197 ToolBench-SAM queries, which share an origin with a
development source and were excluded from the stricter source-held-out
evaluation. The original 5,464-query slice scored 36.16% Completeness@10.

| Category | Queries | ToolLatch C@10 | Arcade C@10 | ToolLatch R@10 | Arcade R@10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Web | 5,230 | 43.96% | 45.60% | 54.24% | 56.81% |
| Code | 1,749 | 33.39% | 54.26% | 37.90% | 57.25% |
| Customized applications | 982 | 23.83% | 27.19% | 37.26% | 42.65% |

ToolLatch gained **8.57 percentage points** over its own BM25 run. Arcade
reported a **16.41-point** gain over its BM25 run. ToolLatch uses BM25, a
zero-shot local 0.6B encoder, and deterministic clause coverage (no reranker,
**$0 paid API cost**), while Arcade uses a fine-tuned dense retriever and a
fine-tuned cross-encoder. ToolLatch used raw requests, and Arcade included its
fixed production search instruction. Arcade’s published figures are aggregate
scores, which support comparisons over the full release. [Arcade architecture, methodology, and scores](https://arxiv.org/html/2610.23707v1#S2.SS3)

## Apple ToolBench replication status

Apple’s *Plan or Retrieve First?* (arXiv:2610.19068) inspired the **Abstract
Tool Stubs (S1)** control. S1 used a local 3B model (`qwen2.5:3b`) to generate
hypothetical tool names and short explanations, then merged stub searches with
the original-query results. We tested whether planning with stubs would
reproduce a retrieval gain on ToolRet at **$0 paid API cost**.
[Apple’s architecture](https://arxiv.org/html/2610.19068v1#S2.SS1)

Apple reports a 500-query ToolBench evaluation with 200 G1, 200 G2, and 100
G3 queries against a deduplicated 46,984-API registry. Its Recall@5 and
Precision@5 use labels from reference trajectories. The paper and its public
source archive provide the prompts and index settings. The exact query IDs,
trajectory-based labels, and registry manifest still need to be verified
before scoring ToolLatch on that evaluation. [Apple data and metrics](https://arxiv.org/html/2610.19068v1#S2.SS2) · [Official ToolBench release](https://github.com/OpenBMB/ToolBench#data-release)

## Build a local index

Once the [quickstart](../README.md#quickstart) works, you can save an index and
reuse it for later searches. Use a new output directory.

```bash
python -m toollatch build indexes/example --catalog toollatch/example-tools.json
python -m toollatch search --index indexes/example "Find the latest order for a customer and retrieve the payment receipt"
```

For your own catalog, save a JSON array with a unique `id` and a tool
`definition` on each row. For example:

```json
[
  {
    "id": "issues.search",
    "definition": {
      "name": "Search issues",
      "description": "Find issues by label or status.",
      "parameters": ["label", "status"]
    }
  }
]
```

Use `python -m toollatch build indexes/benchmark --benchmark` to download and
verify the pinned benchmark catalog and embed the full catalog locally. The
original M4 indexing run took about 11 minutes. Use `--device cpu` on both
commands if MPS is unavailable. Saved indexes contain full tool definitions
and vectors. ToolLatch creates the index directory with owner-only permissions
on macOS and Linux. Use indexes you built or obtained from a source you trust.

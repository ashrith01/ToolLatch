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

- [results.json](results.json) contains the final configuration’s metrics, the historical BM25 reference aggregates, and SHA-256 references to the original run.
- [grades.csv](grades.csv) contains one numerical row per held-out request for the final configuration. It contains the source, target count, hit counts and recorded timing.
- `python evaluation/verify.py` checks the grade export hash and recomputes the reported final metrics.

Pooled Completeness@10 weights each request equally. Equal-source Completeness@10
averages the completion rates of sources in the split. Union coverage counts a
request if the full candidate set contains every reference tool. Complete@30
extends the same greedy selection to 30 for measurement. Warm p95 uses
nearest-rank timing after excluding the first three requests in each split.
The original run used PyTorch MPS on an Apple M4 with FP16 embeddings. CPU mode
uses FP32 and can produce different rankings and timings.

The export supports offline verification of ToolLatch’s aggregate calculations
from recorded hits and timings. It contains neither raw predictions nor the
BM25 per-request grades. Rebuilding an index lets you run the same retrieval
algorithm on new requests. Embedding
builds are hardware- and environment-dependent.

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

| Full-release result | Completeness@10 | Recall@10 |
| --- | ---: | ---: |
| ToolLatch BM25 reference | 30.59% (2,435/7,961) | 39.13% |
| ToolLatch | 39.15% (3,117/7,961) | 48.56% |
| Arcade BM25 reference, published | 28.82% | 37.0% |
| Arcade Tool Recommendation, published | 45.23% | 55.2% |

| Category | Queries | ToolLatch C@10 | Arcade C@10 | ToolLatch R@10 | Arcade R@10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Web | 5,230 | 43.96% | 45.60% | 54.24% | 56.81% |
| Code | 1,749 | 33.39% | 54.26% | 37.90% | 57.25% |
| Customized applications | 982 | 23.83% | 27.19% | 37.26% | 42.65% |

ToolLatch gained **8.57 percentage points** over its own BM25 run. Arcade
reported a **16.41-point** gain over its BM25 run. The dataset and metric
match, while the systems use different evaluation setups. Arcade applied
its fixed production search instruction and trained retrieval and reranking
models. ToolLatch used the raw requests and includes 2,300 requests that
informed configuration selection. The original 5,464 held-out requests
scored **36.16% Completeness@10** as a separate slice. Arcade reports aggregate
scores, so a paired significance test between the two systems is unavailable.
[Arcade methodology and reported scores](https://arxiv.org/html/2610.23707v1#S3.SS1)

## Apple ToolBench replication status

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

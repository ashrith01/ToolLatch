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

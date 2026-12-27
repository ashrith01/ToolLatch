# ToolLatch

ToolLatch is a local search engine that helps AI assistants find tools for a task.
It combines keyword and semantic search, then returns up to ten tool definitions
that cover different parts of the request.

[Interactive walkthrough](https://ashrith01.github.io/ToolLatch/) · [Quickstart](#quickstart) · [Architecture](#architecture) · [Results](#results)

## TL;DR

| What we tested | What happened |
| --- | --- |
| **Retrieval across 44,453 tools** | On 4,861 sealed Test queries, Clause-Coverage Greedy found every required tool in the top ten **38.22%** of the time vs. **34.97%** for S1 (exact McNemar *p* = 6.73 × 10⁻¹³). Warm p95 was **226 ms**. |
| **Host reliability with known-good tools** | Mock workflow passes improved from **0/4 to 3/4**, with **zero unintended writes**. |
| **Live discovery against 1,598 mock MCP tools** | **Arms A–C each passed 0/4**. Arm D’s best shortlist matched **3/15** reference tools, below its **10/15** gate, so its workflows were never run. |

[Evaluation methods and execution checks](evaluation/README.md)

[![ToolLatch walkthrough showing a request to find a login issue and update its assignee, the two clauses, and the first tools in the shortlist](docs/assets/walkthrough.png)](https://ashrith01.github.io/ToolLatch/)

The walkthrough replays saved output from the bundled example catalog.

## Quickstart

Use Python 3.12. The commands below default to Apple silicon with Metal
acceleration. The first run downloads
the pinned Qwen3 embedding model. Later runs can use `--offline` with the cached
model. The CLI needs no API key.

```bash
git clone https://github.com/ashrith01/ToolLatch.git
cd ToolLatch
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m toollatch search "Find the open login issue and update its assignee to Jordan"
```

<details>
<summary>Run on a CPU</summary>

```bash
python -m toollatch search --device cpu "Find the open login issue and update its assignee to Jordan"
```

</details>

The command returns JSON with the request, the clauses it detected, and the
ranked tool definitions. Ranking shows relevance to the request. Call order is
a separate decision for the assistant. The command searches the bundled [18-tool catalog](toollatch/example-tools.json)
and ranks `issues.assign` and `issues.search` first. See how to
[build an index for your catalog or the full benchmark](evaluation/README.md#build-a-local-index).

## Architecture

```mermaid
flowchart LR
    Request["Task request"] --> BM["BM25 keyword search"]
    Request --> Dense["Qwen3 semantic search"]
    Catalog["Tool names, descriptions, and argument names"] --> BM
    Catalog --> Dense
    BM --> Merge["Merge candidate rankings"]
    Dense --> Merge
    Request --> Split["Split explicit asks"]
    Split --> Select["Select for clause coverage"]
    Merge --> Select
    Select --> Output["Up to 10 tool definitions"]
```

1. **Retrieve candidates.** BM25 matches words. Qwen3-Embedding-0.6B matches
   meaning. Each search returns up to 200 candidates. Reciprocal rank fusion
   rewards candidates that rank well in either list.
2. **Find the asks.** The splitter recognizes phrases and action cues, such as “find the open login
   issue” and “update its assignee to Jordan.” Quoted phrases stay together. Requests without a recognized boundary stay as
   one clause.
3. **Pick a shortlist.** The greedy selector balances overall relevance with
   coverage of each clause. Once a tool covers a clause, the selector reduces
   that clause’s weight so the next pick can cover another ask. Single-clause
   requests keep the fused ranking.

The search returns definitions for an assistant to inspect. It makes no tool
calls. [Retrieval implementation](toollatch/retrieval.py)

## Results

**Completeness@10** is the share of requests whose top ten includes *every*
reference tool. Warm p95 is the time within which 95% of measured requests
finished with the model and indexes already loaded on an Apple M4. Both splits
used the same frozen configuration.

![Completeness at ten compared with BM25 on Validation and Test, with ToolLatch warm p95 latency shown separately](docs/assets/benchmark.png)

| Held-out split | Requests | Pooled Completeness@10 | Equal-source Completeness@10 | Warm p95 |
| --- | ---: | ---: | ---: | ---: |
| Validation | 603 | 19.57% | 25.50% | 89.8 ms |
| Test | 4,861 | 38.22% | 26.98% | 226.1 ms |

On Test, ToolLatch improved Completeness@10 from **29.81%** for BM25 to
**38.22%**, a gain of **8.41 percentage points**. Its candidate set contained
every required tool for **65.42%**
of requests. The drop to **38.22%** at ten shows how much coverage was lost
when the candidate set was narrowed. Complete shortlists were less common on
requests with multiple reference tools. On Test, ToolLatch completed
**327/1,583 (20.66%)** of these requests and **1,531/3,278 (46.71%)** of
single-reference requests. [Methodology and grade export](evaluation/README.md)

### Full ToolRet comparison with Arcade

This follow-up uses the full public release reported in Arcade’s paper,
with **7,961 requests**, **44,453 tools**, and the same top-ten metrics.

| System and evaluation set | Queries | Completeness@10 | Recall@10 |
| --- | ---: | ---: | ---: |
| **ToolLatch, full ToolRet** | **7,961** | **39.15%** | **48.56%** |
| **ToolLatch, held out from development** | **5,661** | **35.14%** | **42.56%** |
| ToolLatch BM25 reference, full ToolRet | 7,961 | 30.59% | 39.13% |
| Arcade BM25 reference, published full ToolRet | 7,961 | 28.82% | 37.0% |
| Arcade Tool Recommendation, published full ToolRet | 7,961 | 45.23% | 55.2% |

The **5,661-query** row excludes all **2,300** development queries and includes
197 ToolBench-SAM queries previously kept out of the stricter source-held-out
evaluation. The sealed Validation and Test splits above contain 5,464 queries.
ToolLatch uses BM25, a zero-shot local 0.6B encoder, and deterministic clause
coverage (no reranker, **$0 paid API cost**), while Arcade uses a fine-tuned
dense retriever and a fine-tuned cross-encoder. [Full ToolRet methodology](evaluation/README.md#full-toolret-comparison) · [Arcade paper](https://arxiv.org/html/2610.23707v1#S2.SS3)

### Related work

Apple’s *Plan or Retrieve First?* inspired **S1**, our Abstract Tool Stubs
control. We used a local 3B model (`qwen2.5:3b`) to test whether planning first
could reproduce that retrieval gain on ToolRet at **$0 paid API cost**. An
exact Apple comparison is pending verification of the 500 query IDs, reference
trajectories, and 46,984-API registry. [Apple paper](https://arxiv.org/abs/2610.19068) · [Replication status](evaluation/README.md#apple-toolbench-replication-status)

## Verify

```bash
python3 evaluation/verify.py
```

Run from the repository root to check the public grade export’s SHA-256 and
replay the sealed Clause-Coverage results from saved grades. It uses Python
3.12’s standard library and runs without a model or network access.
[Replay scope](evaluation/README.md#replay-the-published-results)

# ToolLatch

ToolLatch is a local search engine that helps AI assistants find tools for a task.
It combines keyword and semantic search, then returns up to ten tool definitions
that cover different parts of the request.

[Interactive walkthrough](https://ashrith01.github.io/ToolLatch/) · [Quickstart](#quickstart) · [Architecture](#architecture) · [Results](#results)

[![ToolLatch walkthrough showing a request to find a login issue and update its assignee, the two clauses, and the first tools in the shortlist](docs/assets/walkthrough.png)](https://ashrith01.github.io/ToolLatch/)

The walkthrough replays saved output from the bundled example catalog. On the
separate **44,453-tool** benchmark, ToolLatch found every required tool in the
top ten for **38.22%** of sealed Test requests at **226 ms** warm p95.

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

| System | Completeness@10 | Recall@10 |
| --- | ---: | ---: |
| ToolLatch BM25 reference | 30.59% | 39.13% |
| **ToolLatch** | **39.15%** | **48.56%** |
| Arcade BM25 reference, published | 28.82% | 37.0% |
| Arcade Tool Recommendation, published | 45.23% | 55.2% |

ToolLatch uses raw requests. Arcade used a fixed production instruction and
a trained retriever and reranker. The full release also includes **2,300**
requests used to select ToolLatch’s configuration. The sealed results above
measure ToolLatch on separate held-out sources. [Full ToolRet methodology](evaluation/README.md#full-toolret-comparison) · [Arcade paper](https://arxiv.org/abs/2610.23707)

Apple’s *Plan or Retrieve First?* motivated the look at planning before
search. An exact comparison is pending the study’s query IDs, reference
trajectories, and API registry. [Apple paper](https://aclanthology.org/2026.emnlp-industry.19/) · [Replication status](evaluation/README.md#apple-toolbench-replication-status)

## Verify

```bash
python -m unittest discover -s tests -v
python evaluation/verify.py
```

The first command checks the retrieval logic and index round trip. The second
recalculates the final aggregate metrics from the public grade export.
It uses recorded test outcomes and timings without rerunning the benchmark.

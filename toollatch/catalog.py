"""Load tool definitions and read or write an index for local reuse."""
from hashlib import file_digest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy import sparse

from .encoder import DIMENSIONS, MODEL, REVISION
from .retrieval import Index, document, lexical, tokenizer

DATASET = "mteb/ToolRetrieval"
DATASET_REVISION = "76d45e560059754e289ea202462865a585679619"
DATASET_FILE = "apigen-corpus/test-00000-of-00001.parquet"
DATASET_SHA256 = "774aa8c5263eed9870fb6eefc47491c67d3998e7eda1d897f9b359e20be67efb"
EXAMPLE = Path(__file__).with_name("example-tools.json")


def parse_catalog(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("The catalog must be a non-empty JSON array.")
    seen = set()
    result = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each catalog entry must be an object.")
        key, tool = row.get("id"), row.get("definition")
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("Each catalog entry needs a unique, non-empty string ID.")
        if not isinstance(tool, dict) or not document(tool).strip():
            raise ValueError(f"Catalog entry {key!r} needs a searchable tool definition.")
        seen.add(key)
        result.append((key, tool))
    return sorted(result, key=lambda row: row[0])


def load_catalog(path=EXAMPLE):
    return parse_catalog(json.loads(path.read_text(encoding="utf-8")))


def load_benchmark(offline):
    import duckdb
    from huggingface_hub import hf_hub_download

    path = hf_hub_download(
        repo_id=DATASET, repo_type="dataset", revision=DATASET_REVISION,
        filename=DATASET_FILE, local_files_only=offline, token=False,
    )
    with open(path, "rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != DATASET_SHA256:
            raise ValueError("The benchmark catalog checksum does not match.")
    with duckdb.connect() as db:
        rows = db.read_parquet(path).fetchall()
    if len(rows) != 44453:
        raise ValueError("The benchmark catalog should contain 44,453 tools.")
    return parse_catalog([{"id": key, "definition": json.loads(text)}
                          for key, text, _ in rows])


def build_index(rows, encoder):
    ids, tools = map(list, zip(*rows, strict=True))
    docs = [document(tool) for tool in tools]
    cv, bm25 = lexical(docs)
    return Index(ids, tools, cv, bm25, encoder.documents(docs))


def save_index(index, path):
    if path.exists():
        raise FileExistsError(f"{path} already exists. Choose a new index directory.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".toollatch-", dir=path.parent) as tmp:
        staging = Path(tmp) / "index"
        staging.mkdir(mode=0o700)
        definitions = [{"id": key, "definition": tool}
                       for key, tool in zip(index.ids, index.tools, strict=True)]
        metadata = {"model": MODEL, "revision": REVISION, "tools": definitions,
                    "vocabulary": {word: int(i) for word, i in index.tokenizer.vocabulary_.items()}}
        (staging / "index.json").write_text(json.dumps(metadata), encoding="utf-8")
        sparse.save_npz(staging / "bm25.npz", index.bm25)
        np.save(staging / "vectors.npy", index.vectors, allow_pickle=False)
        staging.rename(path)


def load_index(path):
    metadata = json.loads((path / "index.json").read_text(encoding="utf-8"))
    if (metadata.get("model"), metadata.get("revision")) != (MODEL, REVISION):
        raise ValueError("The index was built with a different encoder.")
    rows = parse_catalog(metadata.get("tools"))
    ids, tools = map(list, zip(*rows, strict=True))
    if ids != [row["id"] for row in metadata["tools"]]:
        raise ValueError("Tool IDs in the index must be sorted.")
    vocabulary = metadata.get("vocabulary")
    if (not isinstance(vocabulary, dict) or not vocabulary
            or sorted(vocabulary.values()) != list(range(len(vocabulary)))):
        raise ValueError("The index has an invalid vocabulary.")
    bm25 = sparse.load_npz(path / "bm25.npz")
    vectors = np.load(path / "vectors.npy", allow_pickle=False)
    if bm25.shape != (len(vocabulary), len(ids)) or vectors.shape != (len(ids), DIMENSIONS):
        raise ValueError("The index dimensions do not match its catalog.")
    return Index(ids, tools, tokenizer(vocabulary), bm25, vectors)

"""Recalculate the published ToolLatch metrics from the sealed grade export."""
from collections import defaultdict
import csv
from hashlib import file_digest
import json
from math import ceil, isclose
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent


def metrics(rows):
    sources = defaultdict(list)
    for row in rows:
        sources[row["source"]].append(row)
    complete = lambda row, field: int(row[field]) == int(row["target_count"])
    warm = sorted(float(row["discovery_ms"]) for row in rows if row["warm"] == "1")
    return {
        "n": len(rows),
        "complete10": sum(complete(row, "hits10") for row in rows),
        "c10": mean(complete(row, "hits10") for row in rows),
        "macro": mean(mean(complete(row, "hits10") for row in group) for group in sources.values()),
        "union": mean(complete(row, "hits_union") for row in rows),
        "complete30": mean(complete(row, "hits30") for row in rows),
        "recall5": mean(int(row["hits5"])/int(row["target_count"]) for row in rows),
        "recall10": mean(int(row["hits10"])/int(row["target_count"]) for row in rows),
        "warm_n": len(warm),
        "warm_p95_ms": warm[ceil(0.95*len(warm))-1],
    }


def main():
    results = json.loads((ROOT / "results.json").read_text())
    path = ROOT / "grades.csv"
    with path.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != results["public_grade_export_sha256"]:
            raise SystemExit("The grade export checksum does not match.")
    partitions = defaultdict(list)
    with path.open(newline="") as file:
        for row in csv.DictReader(file):
            partitions[row["partition"]].append(row)
    if partitions.keys() != results["splits"].keys():
        raise SystemExit("The grade export has unexpected partitions.")
    for split, rows in partitions.items():
        observed = metrics(rows)
        for key, value in results["splits"][split]["toollatch"].items():
            if not isclose(value, observed[key], rel_tol=1e-12):
                raise SystemExit(f"{split} {key} does not match.")
        print(f"{split.capitalize()} | {observed['n']:,} requests | "
              f"{observed['c10']:.2%} Completeness@10 | {observed['warm_p95_ms']:.1f} ms warm p95")


if __name__ == "__main__":
    main()

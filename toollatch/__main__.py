"""Command-line entry point for local indexing and tool discovery."""
import argparse
import json
import os
from pathlib import Path

# Establish the same inference settings before loading the encoder.
os.environ.update(PYTORCH_ENABLE_MPS_FALLBACK="0", TOKENIZERS_PARALLELISM="false",
                  HF_HUB_DISABLE_TELEMETRY="1")

from .catalog import build_index, load_benchmark, load_catalog, load_index, save_index
from .encoder import Encoder


def main():
    parser = argparse.ArgumentParser(description="Find tools for an AI assistant to use.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--device", choices=("mps", "cpu"), default="mps")
    common.add_argument("--offline", action="store_true", help="Use cached model and dataset files.")
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search", parents=[common], help="Return a ranked tool shortlist as JSON.")
    search.add_argument("request")
    search.add_argument("--index", type=Path, help="Use a saved index. Defaults to the example catalog.")
    build = commands.add_parser("build", parents=[common], help="Build an index once for repeated searches.")
    build.add_argument("output", type=Path)
    source = build.add_mutually_exclusive_group(required=True)
    source.add_argument("--catalog", type=Path, help="Read a JSON catalog in the example format.")
    source.add_argument("--benchmark", action="store_true", help="Load the pinned ToolRetrieval catalog.")
    args = parser.parse_args()

    try:
        if args.command == "search":
            if not args.request.strip():
                parser.error("Enter a non-empty request.")
            index = load_index(args.index) if args.index else None
            encoder = Encoder(args.device, args.offline)
            if index is None:
                index = build_index(load_catalog(), encoder)
            print(json.dumps(index.search(args.request, encoder), indent=2))
        else:
            if args.output.exists():
                parser.error(f"{args.output} already exists. Choose a new index directory.")
            rows = load_benchmark(args.offline) if args.benchmark else load_catalog(args.catalog)
            index = build_index(rows, Encoder(args.device, args.offline))
            save_index(index, args.output)
            print(f"Indexed {len(index.ids):,} tools in {args.output}")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

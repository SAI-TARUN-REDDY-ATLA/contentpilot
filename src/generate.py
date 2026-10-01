"""CLI entry point for generating a rhyme short."""

import argparse
import json
from pathlib import Path

from .content import load_rhyme, manifest
from .render import render


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a vertical child-rhyme short")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = load_rhyme(args.input)
    render(data, args.output)
    manifest_path = args.output.with_suffix(".json")
    manifest_path.write_text(json.dumps(manifest(data), indent=2) + "\n", encoding="utf-8")
    print(f"created {args.output}")
    print(f"manifest {manifest_path}")


if __name__ == "__main__":
    main()

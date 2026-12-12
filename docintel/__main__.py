"""CLI for fictional invoice extraction, human review and objective verification."""

import argparse
import json
import sys
from pathlib import Path

from .extraction import extract_files


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract fictional invoice fields with source evidence."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="generate fixed synthetic evaluation fixtures")
    generate.add_argument("--output", type=Path, required=True)
    extract = commands.add_parser("extract", help="extract one to five PDF/plaintext invoices")
    extract.add_argument("paths", nargs="+", type=Path)
    evaluation = commands.add_parser(
        "evaluate", help="score actual parsing against literal fixture labels"
    )
    evaluation.add_argument("--output", type=Path)
    commands.add_parser("demo", help="show actual extraction, review, rejection and cleanup")
    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            from .fixtures import generate_fixtures

            cases = generate_fixtures(args.output)
            print(
                json.dumps(
                    {"cases": len(cases), "files": [Path(case["file"]).name for case in cases]},
                    indent=2,
                )
            )
        elif args.command == "extract":
            results = extract_files(args.paths)
            print(json.dumps(results, indent=2))
            return 2 if any(result["status"] == "rejected" for result in results) else 0
        elif args.command == "evaluate":
            from .evaluation import evaluate

            result = evaluate()
            text = json.dumps(result, indent=2)
            if args.output:
                args.output.write_text(text + "\n")
            print(text)
        elif args.command == "demo":
            from .demo import run_demo

            print(json.dumps(run_demo(), indent=2))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

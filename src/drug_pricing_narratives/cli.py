from __future__ import annotations

import argparse
import json

from .pipeline import (
    prepare_validation_sample,
    run_hearings_baseline,
    run_schema_inspection,
    run_validation_scoring,
    write_phase2_template,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Drug pricing narrative analysis pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_schema = subparsers.add_parser("inspect-schema")
    p_schema.add_argument("--sample-size", type=int, default=100)

    p_run = subparsers.add_parser("run-hearings-baseline")
    p_run.add_argument("--sample-size", type=int, default=0)

    p_val = subparsers.add_parser("prepare-validation-sample")
    p_val.add_argument("--n-segments", type=int, default=400)

    p_score = subparsers.add_parser("score-validation")
    p_score.add_argument("--gold-file", type=str, required=True)

    subparsers.add_parser("write-phase2-template")

    args = parser.parse_args()

    if args.command == "inspect-schema":
        out = run_schema_inspection(sample_size=args.sample_size)
    elif args.command == "run-hearings-baseline":
        out = run_hearings_baseline(sample_size=args.sample_size)
    elif args.command == "prepare-validation-sample":
        out = prepare_validation_sample(n_segments=args.n_segments)
    elif args.command == "score-validation":
        out = run_validation_scoring(gold_file=args.gold_file)
    elif args.command == "write-phase2-template":
        out = write_phase2_template()
    else:
        raise ValueError(f"Unsupported command: {args.command}")

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

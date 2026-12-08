"""Command-line interface.

    python -m autograder --key examples/answer_key.csv \\
                         --submissions examples/submissions.csv \\
                         --out results
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .grader import CreditPolicy, Tolerance
from .loader import InputError, load_key, load_submissions
from .report import grade_class, summary_text, write_reports


def _fraction(text: str) -> float:
    value = float(text)
    if not 0 <= value <= 1:
        raise argparse.ArgumentTypeError("must be between 0 and 1")
    return value


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="autograder",
        description="Grade numeric math answers with tolerance, mistake detection and partial credit.",
    )
    p.add_argument("--key", required=True, help="answer key CSV (question, answer, points, tolerance)")
    p.add_argument("--submissions", required=True, help="student submissions CSV (student_id, name, q1, q2, ...)")
    p.add_argument("--out", default="results", help="folder for grades.csv, feedback.csv and summary.txt")
    p.add_argument("--tolerance", default="0.5%",
                   help="default tolerance when the key leaves it blank: '0.01' absolute or '1%%' relative")
    p.add_argument("--sign-credit", type=_fraction, default=0.5, help="share of points for a sign error (default 0.5)")
    p.add_argument("--rounding-credit", type=_fraction, default=0.5, help="share of points for a rounding error (default 0.5)")
    p.add_argument("--decimal-credit", type=_fraction, default=0.0, help="share of points for a decimal-place error (default 0)")
    p.add_argument("--reciprocal-credit", type=_fraction, default=0.0, help="share of points for a reciprocal (default 0)")
    p.add_argument("--quiet", action="store_true", help="don't print the summary")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    policy = CreditPolicy(args.sign_credit, args.rounding_credit, args.decimal_credit, args.reciprocal_credit)
    try:
        default_tol = Tolerance.parse(args.tolerance)
        key = load_key(args.key, default_tol)
        subs = load_submissions(args.submissions, key)
    except (InputError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    graded = grade_class(key, subs, policy)
    paths = write_reports(key, graded, args.out)
    if not args.quiet:
        print(summary_text(key, graded))
    print("Wrote " + ", ".join(str(p) for p in paths.values()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

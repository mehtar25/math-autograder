"""Grade a whole class and write the results.

Three files are written to the output folder:

* ``grades.csv``   one row per student: score, out of, percent
* ``feedback.csv`` one row per student per question, with the mistake type
  and a feedback message, ready to mail-merge or upload
* ``summary.txt``  class statistics, a grade histogram, how hard each
  question was, and which mistakes were most common
"""

from __future__ import annotations

import csv
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .grader import CreditPolicy, QuestionResult, Status, grade_answer
from .loader import KeyItem, Submission


@dataclass
class StudentResult:
    student_id: str
    name: str
    results: list[QuestionResult]

    @property
    def score(self) -> float:
        return round(sum(r.points for r in self.results), 2)

    @property
    def max_score(self) -> float:
        return round(sum(r.max_points for r in self.results), 2)

    @property
    def percent(self) -> float:
        return round(100 * self.score / self.max_score, 1) if self.max_score else 0.0


def grade_class(
    key: list[KeyItem], submissions: list[Submission], policy: CreditPolicy = CreditPolicy()
) -> list[StudentResult]:
    graded = []
    for sub in submissions:
        results = [
            grade_answer(k.question, sub.answers.get(k.question), k.answer, k.points, k.tolerance, policy)
            for k in key
        ]
        graded.append(StudentResult(sub.student_id, sub.name, results))
    return graded


def class_statistics(graded: list[StudentResult]) -> dict[str, float]:
    percents = [s.percent for s in graded]
    if not percents:
        return {}
    return {
        "students": len(percents),
        "mean": round(statistics.mean(percents), 1),
        "median": round(statistics.median(percents), 1),
        "stdev": round(statistics.stdev(percents), 1) if len(percents) > 1 else 0.0,
        "min": min(percents),
        "max": max(percents),
    }


def question_difficulty(key: list[KeyItem], graded: list[StudentResult]) -> list[tuple[str, float]]:
    """Share of students who got full marks on each question, hardest first."""
    out = []
    for i, k in enumerate(key):
        correct = sum(1 for s in graded if s.results[i].status is Status.CORRECT)
        out.append((k.question, round(100 * correct / len(graded), 1) if graded else 0.0))
    return sorted(out, key=lambda pair: pair[1])


def mistake_counts(graded: list[StudentResult]) -> Counter:
    return Counter(
        r.status for s in graded for r in s.results if r.status is not Status.CORRECT
    )


def histogram(graded: list[StudentResult], width: int = 30) -> list[str]:
    """Text histogram of percentages in 10-point bins."""
    bins = Counter(min(int(s.percent // 10), 9) for s in graded)
    peak = max(bins.values(), default=1)
    lines = []
    for b in range(9, -1, -1):
        label = "90-100" if b == 9 else f"{b * 10:>2}-{b * 10 + 9:<3}"
        bar = "#" * round(width * bins.get(b, 0) / peak)
        lines.append(f"  {label:>6} | {bar} {bins.get(b, 0) or ''}".rstrip())
    return lines


def write_reports(key: list[KeyItem], graded: list[StudentResult], out_dir: str | Path) -> dict[str, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {"grades": out / "grades.csv", "feedback": out / "feedback.csv", "summary": out / "summary.txt"}

    with paths["grades"].open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["student_id", "name", "score", "out_of", "percent"])
        for s in graded:
            w.writerow([s.student_id, s.name, s.score, s.max_score, s.percent])

    with paths["feedback"].open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["student_id", "name", "question", "given", "expected", "result", "points", "out_of", "feedback"])
        for s in graded:
            for r in s.results:
                w.writerow([s.student_id, s.name, r.question, r.given, r.expected,
                            r.status.value, r.points, r.max_points, r.feedback])

    paths["summary"].write_text(summary_text(key, graded), encoding="utf-8")
    return paths


def summary_text(key: list[KeyItem], graded: list[StudentResult]) -> str:
    stats = class_statistics(graded)
    lines = ["MATH AUTO-GRADER: CLASS SUMMARY", "=" * 40, ""]
    if not stats:
        return "\n".join(lines + ["No submissions to grade."]) + "\n"

    total = graded[0].max_score
    lines += [
        f"Students graded : {stats['students']}",
        f"Questions       : {len(key)} ({total:g} points)",
        f"Mean            : {stats['mean']}%",
        f"Median          : {stats['median']}%",
        f"Std deviation   : {stats['stdev']}",
        f"Range           : {stats['min']}% to {stats['max']}%",
        "",
        "Grade distribution",
        *histogram(graded),
        "",
        "Questions, hardest first (% of students with full marks)",
    ]
    for question, pct in question_difficulty(key, graded):
        flag = "  <- review in class" if pct < 50 else ""
        lines.append(f"  {question:<8} {pct:>5.1f}%{flag}")

    lines += ["", "Most common mistakes"]
    counts = mistake_counts(graded)
    if counts:
        for status, n in counts.most_common():
            lines.append(f"  {status.value.replace('_', ' '):<14} {n}")
    else:
        lines.append("  none: every answer was correct")
    return "\n".join(lines) + "\n"

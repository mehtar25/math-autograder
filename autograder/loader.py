"""Read the answer key and the class submissions from CSV files.

Answer key (one row per question)::

    question,answer,points,tolerance
    q1,3/4,2,
    q2,pi/4,2,1%
    q3,12.5,1,0.05

``tolerance`` is optional: a plain number is absolute (±0.05), a number
with ``%`` is relative (within 1%). Blank uses the default of 0.5%.

Submissions (one row per student, one column per question), the shape
most learning management systems export::

    student_id,name,q1,q2,q3
    1001,Avery,0.75,0.785,12.5
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .answers import AnswerParseError, parse_answer
from .grader import Tolerance


class InputError(ValueError):
    """Raised for a problem in the key or submissions file."""


@dataclass(frozen=True)
class KeyItem:
    question: str
    answer: str
    points: float
    tolerance: Tolerance


@dataclass
class Submission:
    student_id: str
    name: str
    answers: dict[str, str]


def _read_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.exists():
        raise InputError(f"file not found: {path}")
    # utf-8-sig strips the byte-order mark Excel adds to CSV exports
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        headers = [h.strip() for h in (reader.fieldnames or [])]
    clean = [{(k or "").strip(): (v or "") for k, v in row.items()} for row in rows]
    return headers, clean


def load_key(path: str | Path, default_tolerance: Tolerance | None = None) -> list[KeyItem]:
    headers, rows = _read_rows(Path(path))
    for required in ("question", "answer"):
        if required not in headers:
            raise InputError(f"answer key needs a '{required}' column (found: {', '.join(headers)})")

    items: list[KeyItem] = []
    seen: set[str] = set()
    for line, row in enumerate(rows, start=2):
        question = row["question"].strip()
        if not question:
            continue
        if question in seen:
            raise InputError(f"line {line}: question '{question}' appears twice in the key")
        seen.add(question)
        answer = row["answer"].strip()
        try:
            parse_answer(answer)
        except AnswerParseError as exc:
            raise InputError(f"line {line}: key answer '{answer}' for {question} is not a number ({exc})")
        try:
            points = float(row.get("points") or 1)
            tolerance = Tolerance.parse(row.get("tolerance"), default_tolerance)
        except ValueError as exc:
            raise InputError(f"line {line}: bad points or tolerance for {question} ({exc})")
        if points <= 0:
            raise InputError(f"line {line}: points for {question} must be positive")
        items.append(KeyItem(question, answer, points, tolerance))

    if not items:
        raise InputError("answer key has no questions")
    return items


def load_submissions(path: str | Path, key: list[KeyItem]) -> list[Submission]:
    headers, rows = _read_rows(Path(path))
    if "student_id" not in headers:
        raise InputError("submissions file needs a 'student_id' column")
    missing = [k.question for k in key if k.question not in headers]
    if missing:
        raise InputError(f"submissions file is missing question columns: {', '.join(missing)}")

    subs: list[Submission] = []
    seen: set[str] = set()
    for line, row in enumerate(rows, start=2):
        sid = row["student_id"].strip()
        if not sid:
            continue
        if sid in seen:
            raise InputError(f"line {line}: student {sid} has more than one submission")
        seen.add(sid)
        answers = {k.question: row.get(k.question, "") for k in key}
        subs.append(Submission(sid, row.get("name", "").strip(), answers))
    return subs

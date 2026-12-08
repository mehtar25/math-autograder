"""Compare one answer with the key and explain the result.

The grader does more than say right or wrong. When an answer is wrong it
checks for the mistakes graders see most often in first-year math and
names them, so students get feedback they can act on and the instructor
can see patterns across the class:

* **sign error**: the right size with the wrong sign (-4 instead of 4)
* **rounding**: close to the key but outside the allowed tolerance
* **decimal place**: off by a power of ten (0.5 instead of 5)
* **reciprocal**: the fraction flipped (4/3 instead of 3/4)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum

from .answers import AnswerParseError, is_blank, parse_answer


class Status(str, Enum):
    CORRECT = "correct"
    SIGN_ERROR = "sign_error"
    ROUNDING = "rounding"
    DECIMAL_PLACE = "decimal_place"
    RECIPROCAL = "reciprocal"
    INCORRECT = "incorrect"
    BLANK = "blank"
    UNREADABLE = "unreadable"


FEEDBACK = {
    Status.CORRECT: "Correct.",
    Status.SIGN_ERROR: "Right size, wrong sign. Recheck where a negative is introduced or dropped.",
    Status.ROUNDING: "Very close. Keep more decimal places until the final step.",
    Status.DECIMAL_PLACE: "Off by a power of ten. Check the decimal point and units.",
    Status.RECIPROCAL: "This is the reciprocal of the answer. Check which quantity goes on top.",
    Status.INCORRECT: "Incorrect. Review the method for this question.",
    Status.BLANK: "No answer given.",
    Status.UNREADABLE: "Answer could not be read as a number. Use forms like 3/4, 0.75 or sqrt(2).",
}


@dataclass(frozen=True)
class Tolerance:
    """How close an answer must be to the key to count as correct.

    ``Tolerance.parse("0.01")`` is absolute (within 0.01).
    ``Tolerance.parse("1%")`` is relative (within 1% of the key).
    """

    value: float
    relative: bool = True

    @classmethod
    def parse(cls, text: str | None, default: "Tolerance | None" = None) -> "Tolerance":
        if text is None or not str(text).strip():
            return default or DEFAULT_TOLERANCE
        text = str(text).strip()
        if text.endswith("%"):
            return cls(float(text[:-1]) / 100, relative=True)
        return cls(float(text), relative=False)

    def allowed(self, key: float) -> float:
        """Largest difference from ``key`` that still counts as correct."""
        if self.relative:
            # a tiny absolute floor so a key of 0 can still be matched
            return max(abs(key) * self.value, 1e-9)
        return self.value

    def __str__(self) -> str:
        return f"{self.value * 100:g}%" if self.relative else f"±{self.value:g}"


DEFAULT_TOLERANCE = Tolerance(0.005, relative=True)  # within 0.5%


@dataclass(frozen=True)
class CreditPolicy:
    """Share of a question's points given for each kind of mistake (0 to 1)."""

    sign_error: float = 0.5
    rounding: float = 0.5
    decimal_place: float = 0.0
    reciprocal: float = 0.0

    def credit_for(self, status: Status) -> float:
        if status is Status.CORRECT:
            return 1.0
        return {
            Status.SIGN_ERROR: self.sign_error,
            Status.ROUNDING: self.rounding,
            Status.DECIMAL_PLACE: self.decimal_place,
            Status.RECIPROCAL: self.reciprocal,
        }.get(status, 0.0)


@dataclass
class QuestionResult:
    question: str
    given: str
    expected: str
    status: Status
    points: float
    max_points: float
    feedback: str = field(default="")


def classify(given: float, key: float, tol: Tolerance) -> Status:
    """Decide which Status best describes ``given`` compared with ``key``."""
    allowed = tol.allowed(key)
    if math.isclose(given, key, abs_tol=allowed, rel_tol=0):
        return Status.CORRECT
    if key != 0 and math.isclose(given, -key, abs_tol=allowed, rel_tol=0):
        return Status.SIGN_ERROR
    # "close but not close enough": within 10 times the tolerance
    if math.isclose(given, key, abs_tol=allowed * 10, rel_tol=0):
        return Status.ROUNDING
    if key != 0 and given != 0:
        ratio = given / key
        for power in (-3, -2, -1, 1, 2, 3):
            if math.isclose(ratio, 10.0**power, rel_tol=tol.value if tol.relative else 0.005):
                return Status.DECIMAL_PLACE
        if abs(key) != 1 and math.isclose(given, 1 / key, rel_tol=0.005):
            return Status.RECIPROCAL
    return Status.INCORRECT


def grade_answer(
    question: str,
    raw_given: str | None,
    raw_key: str,
    max_points: float,
    tol: Tolerance = DEFAULT_TOLERANCE,
    policy: CreditPolicy = CreditPolicy(),
) -> QuestionResult:
    """Grade one student's answer to one question."""
    key = parse_answer(raw_key)  # a bad key is the instructor's error: let it raise
    given_text = "" if raw_given is None else str(raw_given).strip()

    if is_blank(raw_given):
        status = Status.BLANK
    else:
        try:
            status = classify(parse_answer(raw_given), key, tol)
        except AnswerParseError:
            status = Status.UNREADABLE

    points = round(max_points * policy.credit_for(status), 2)
    return QuestionResult(
        question=question,
        given=given_text,
        expected=raw_key,
        status=status,
        points=points,
        max_points=max_points,
        feedback=FEEDBACK[status],
    )

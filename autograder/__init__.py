"""Math Auto-Grader: grade numeric math answers with tolerance, mistake detection and partial credit."""

__version__ = "1.0.0"

from .answers import AnswerParseError, parse_answer
from .grader import CreditPolicy, Status, Tolerance, grade_answer

__all__ = ["AnswerParseError", "parse_answer", "CreditPolicy", "Status", "Tolerance", "grade_answer", "__version__"]

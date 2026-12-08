"""Parse student and key answers into numbers.

Students write the same value in many ways: ``0.75``, ``3/4``, ``.75``,
``7.5e-1``, ``sqrt(2)/2``, ``pi/4`` or ``e^2``. This module turns all of
them into a float with a small, safe expression evaluator built on
Python's ``ast`` module. It never calls ``eval``, so a submission like
``__import__('os')`` is rejected instead of executed.
"""

from __future__ import annotations

import ast
import math
import operator
import re

# Names a student may use in an answer.
_CONSTANTS = {"pi": math.pi, "e": math.e, "π": math.pi}

# Functions a student may use in an answer.
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "ln": math.log,
    "log": math.log10,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "abs": abs,
}

_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}

_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

# Longest expression we are willing to evaluate, to keep grading fast.
MAX_ANSWER_LENGTH = 100


class AnswerParseError(ValueError):
    """Raised when an answer cannot be read as a number."""


def normalize(raw: str) -> str:
    """Clean up common ways students type math before parsing.

    * strips spaces and a trailing period ("4." stays a number, "x = 4" -> "4")
    * removes thousands separators ("1,250" -> "1250")
    * turns "^" into "**" and the unicode minus and multiply signs into ASCII
    * inserts "*" for implied multiplication ("2pi" -> "2*pi", "3(4)" -> "3*(4)")
    """
    text = raw.strip().lower()
    text = re.sub(r"^[a-z]\s*=\s*", "", text)  # "x = 4" -> "4"
    text = text.replace("−", "-").replace("×", "*").replace("·", "*")
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)  # 1,250 -> 1250
    text = text.replace("^", "**").replace(" ", "")
    # implied multiplication: digit or ")" followed by a letter, "(" or "π"
    text = re.sub(r"(?<=[\d)])(?=[a-zπ(])", "*", text)
    # undo the damage that rule does to scientific notation ("1.5e3" -> "1.5*e3")
    text = re.sub(r"(?<=\d)\*e(?=[+-]?\d)", "e", text)
    return text


def _evaluate(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise AnswerParseError("exponent too large")
        return _BINARY_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_evaluate(node.operand))
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in _FUNCTIONS
        and len(node.args) == 1
        and not node.keywords
    ):
        return float(_FUNCTIONS[node.func.id](_evaluate(node.args[0])))
    raise AnswerParseError(f"unsupported syntax: {ast.dump(node)[:40]}")


def parse_answer(raw: str | None) -> float:
    """Return the numeric value of an answer, or raise AnswerParseError.

    >>> parse_answer("3/4")
    0.75
    >>> round(parse_answer("sqrt(2)/2"), 4)
    0.7071
    """
    if raw is None or not str(raw).strip():
        raise AnswerParseError("blank answer")
    text = normalize(str(raw))
    if len(text) > MAX_ANSWER_LENGTH:
        raise AnswerParseError("answer too long")
    try:
        tree = ast.parse(text, mode="eval")
        value = _evaluate(tree)
    except AnswerParseError:
        raise
    except (SyntaxError, ZeroDivisionError, OverflowError, ValueError, TypeError) as exc:
        raise AnswerParseError(str(exc) or type(exc).__name__) from exc
    if math.isnan(value) or math.isinf(value):
        raise AnswerParseError("answer is not a finite number")
    return value


def is_blank(raw: str | None) -> bool:
    return raw is None or not str(raw).strip()

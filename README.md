# Math Auto-Grader

![tests](https://github.com/mehtar25/math-autograder/actions/workflows/tests.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.9%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

A command-line tool that grades numeric answers to math quizzes. It accepts every reasonable way a student writes the same number, applies a per-question tolerance, **recognises common mistakes and gives partial credit for them**, and writes grades, per-question feedback and a class summary.

I built it from my experience as a TA/Grader for first-year calculus at MacEwan University. Marking by hand, the slow part isn't checking whether `0.785` equals `π/4`. It's deciding, hundreds of times, whether a wrong answer deserves part marks and writing the same feedback again. This tool does that consistently.

## What it does

| Student writes | Key | Result |
|---|---|---|
| `0.75`, `.75`, `3/4`, `6/8`, `x = 3/4` | `3/4` | ✅ correct: equivalent forms |
| `0.7854`, `π/4` | `pi/4` (±1%) | ✅ correct: within tolerance |
| `4` | `-4` | ⚠️ **sign error**: half marks by default |
| `0.79` | `pi/4` (±0.5%) | ⚠️ **rounding**: close but outside tolerance, half marks |
| `1.25` or `125` | `12.5` | ❌ **decimal place**: off by a power of ten |
| `4/3` | `3/4` | ❌ **reciprocal**: fraction flipped |
| `three quarters` | `3/4` | ❌ **unreadable**: flagged, not crashed |

Answers can use fractions, decimals, scientific notation (`1.5e3`), `pi`/`π`, `e`, `^` for powers, implied multiplication (`2pi`, `3sqrt(2)`) and `sqrt`, `ln`, `log`, `sin`, `cos`, `tan`, `abs`.

## Quick start

No packages to install. Python 3.9+ only.

```bash
git clone https://github.com/mehtar25/math-autograder.git
cd math-autograder
python -m autograder --key examples/answer_key.csv --submissions examples/submissions.csv --out results
```

Output (from the sample class of 8 students):

```
Students graded : 8
Questions       : 8 (14 points)
Mean            : 76.8%
Median          : 78.6%
Range           : 28.6% to 100.0%

Grade distribution
  90-100 | ############### 2
  80-89  | ######## 1
  70-79  | ############################## 4
  ...
Questions, hardest first (% of students with full marks)
  q5        50.0%
  q1        62.5%
  ...
Most common mistakes
  rounding       7
  decimal place  4
  incorrect      3
  sign error     2
  reciprocal     2
```

Three files land in `results/`:

* `grades.csv`: score, total and percent for each student
* `feedback.csv`: every answer with its result, points and a feedback message, ready to mail-merge or upload to an LMS
* `summary.txt`: class statistics, a grade histogram, question difficulty and the most common mistakes

## Input files

**Answer key**: one row per question. `points` defaults to 1. `tolerance` is optional: a plain number is absolute (`0.05` means ±0.05) and a percentage is relative (`1%`). Blank uses the default of 0.5%.

```csv
question,answer,points,tolerance
q1,3/4,2,
q3,pi/4,2,1%
q5,12.5,1,0.05
```

**Submissions**: one row per student and one column per question, the shape most LMS gradebooks export. Excel's UTF-8 CSV files work as well.

```csv
student_id,name,q1,q3,q5
1001,Student A,0.75,0.785,12.5
```

## Options

| Flag | Default | Meaning |
|---|---|---|
| `--tolerance` | `0.5%` | Tolerance for questions that leave it blank |
| `--sign-credit` | `0.5` | Share of points for a sign error |
| `--rounding-credit` | `0.5` | Share of points for a rounding error |
| `--decimal-credit` | `0` | Share of points for a decimal-place error |
| `--reciprocal-credit` | `0` | Share of points for a reciprocal |
| `--out` | `results` | Output folder |
| `--quiet` | off | Don't print the summary |

Example: no part marks for anything:

```bash
python -m autograder --key key.csv --submissions subs.csv --sign-credit 0 --rounding-credit 0
```

## How it works

```
autograder/
├── answers.py   parse an answer string into a number (safe AST evaluator)
├── grader.py    compare with the key, classify the mistake, apply partial credit
├── loader.py    read and validate the key and submissions CSVs
├── report.py    grade the class, compute statistics, write the reports
└── cli.py       command-line interface
```

**Safe parsing.** Answers come from students, so the parser never calls `eval`. It normalises the text (`^` to `**`, `2pi` to `2*pi`, removing `x =` and thousands separators), parses it with Python's `ast` module and evaluates only numbers, `+ - * / **`, a short list of constants and functions. Anything else, such as `__import__('os')`, is rejected as unreadable. Exponents are capped so `9^9^9` can't hang the grader.

**Mistake detection.** When an answer is outside tolerance, the grader checks in order: the key with its sign flipped, the key within ten times the tolerance (rounding), the key times 10^±1 to 10^±3 (decimal place), and 1/key (reciprocal). The first match names the mistake and sets the partial credit.

**Validation.** Bad input stops with a clear message and line number rather than a stack trace: a key answer that isn't a number, a duplicated question or student, or a question missing from the submissions.

## Tests

```bash
python -m unittest discover -s tests -t .
```

32 tests cover answer parsing (including rejecting code), each mistake type, tolerance rules, input validation and an end-to-end run of the CLI on the sample class. GitHub Actions runs them on Python 3.9 to 3.13 for every push.

## Ideas for next steps

* Symbolic answers (`2x + 3`) with SymPy
* Multi-part questions and answer ranges
* An HTML report with charts
* Direct import from Moodle or Canvas gradebook exports

## License

MIT

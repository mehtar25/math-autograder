import csv
import tempfile
import unittest
from pathlib import Path

from autograder.cli import main
from autograder.loader import InputError, load_key, load_submissions
from autograder.report import class_statistics, grade_class

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def write_csv(folder: Path, name: str, rows: list[list[str]]) -> Path:
    path = folder / name
    with path.open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)
    return path


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_bad_key_answer_is_reported_with_line(self):
        key = write_csv(self.tmp, "key.csv", [["question", "answer"], ["q1", "abc"]])
        with self.assertRaisesRegex(InputError, "line 2"):
            load_key(key)

    def test_duplicate_question_rejected(self):
        key = write_csv(self.tmp, "key.csv", [["question", "answer"], ["q1", "1"], ["q1", "2"]])
        with self.assertRaisesRegex(InputError, "twice"):
            load_key(key)

    def test_missing_question_column(self):
        key = write_csv(self.tmp, "key.csv", [["question", "answer"], ["q1", "1"], ["q2", "2"]])
        subs = write_csv(self.tmp, "subs.csv", [["student_id", "q1"], ["1", "1"]])
        with self.assertRaisesRegex(InputError, "q2"):
            load_submissions(subs, load_key(key))

    def test_duplicate_student_rejected(self):
        key = write_csv(self.tmp, "key.csv", [["question", "answer"], ["q1", "1"]])
        subs = write_csv(self.tmp, "subs.csv", [["student_id", "q1"], ["7", "1"], ["7", "2"]])
        with self.assertRaisesRegex(InputError, "more than one"):
            load_submissions(subs, load_key(key))


class ExampleClassTests(unittest.TestCase):
    def setUp(self):
        self.key = load_key(EXAMPLES / "answer_key.csv")
        self.subs = load_submissions(EXAMPLES / "submissions.csv", self.key)
        self.graded = {s.student_id: s for s in grade_class(self.key, self.subs)}

    def test_perfect_students(self):
        self.assertEqual(self.graded["1001"].percent, 100.0)
        self.assertEqual(self.graded["1008"].percent, 100.0)

    def test_mistakes_detected_for_student_b(self):
        statuses = {r.question: r.status.value for r in self.graded["1002"].results}
        self.assertEqual(statuses["q2"], "sign_error")
        self.assertEqual(statuses["q8"], "decimal_place")

    def test_statistics(self):
        stats = class_statistics(list(self.graded.values()))
        self.assertEqual(stats["students"], 8)
        self.assertLessEqual(stats["min"], stats["median"])
        self.assertLessEqual(stats["median"], stats["max"])

    def test_cli_writes_all_reports(self):
        out = Path(tempfile.mkdtemp()) / "results"
        code = main(["--key", str(EXAMPLES / "answer_key.csv"),
                     "--submissions", str(EXAMPLES / "submissions.csv"),
                     "--out", str(out), "--quiet"])
        self.assertEqual(code, 0)
        for name in ("grades.csv", "feedback.csv", "summary.txt"):
            self.assertTrue((out / name).exists(), name)
        with (out / "feedback.csv").open(encoding="utf-8") as fh:
            self.assertEqual(len(list(csv.DictReader(fh))), 8 * 8)

    def test_cli_reports_bad_input(self):
        self.assertEqual(main(["--key", "missing.csv", "--submissions", "x.csv", "--quiet"]), 2)


if __name__ == "__main__":
    unittest.main()

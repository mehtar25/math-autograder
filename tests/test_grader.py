import unittest

from autograder.grader import CreditPolicy, Status, Tolerance, classify, grade_answer


class ToleranceTests(unittest.TestCase):
    def test_parse_absolute_and_relative(self):
        self.assertEqual(Tolerance.parse("0.01"), Tolerance(0.01, relative=False))
        self.assertEqual(Tolerance.parse("2%"), Tolerance(0.02, relative=True))

    def test_blank_uses_default(self):
        default = Tolerance(0.1, relative=False)
        self.assertEqual(Tolerance.parse("", default), default)

    def test_relative_tolerance_scales_with_key(self):
        self.assertAlmostEqual(Tolerance(0.01).allowed(200), 2)

    def test_zero_key_still_matchable(self):
        self.assertEqual(classify(0.0, 0.0, Tolerance(0.01)), Status.CORRECT)


class ClassifyTests(unittest.TestCase):
    tol = Tolerance(0.005)  # 0.5%

    def test_correct_within_tolerance(self):
        self.assertEqual(classify(0.7854, 0.785398, self.tol), Status.CORRECT)

    def test_sign_error(self):
        self.assertEqual(classify(4, -4, self.tol), Status.SIGN_ERROR)

    def test_rounding(self):
        self.assertEqual(classify(0.79, 0.785398, self.tol), Status.ROUNDING)

    def test_decimal_place(self):
        self.assertEqual(classify(1.25, 12.5, self.tol), Status.DECIMAL_PLACE)
        self.assertEqual(classify(2500, 250, self.tol), Status.DECIMAL_PLACE)

    def test_reciprocal(self):
        self.assertEqual(classify(4 / 3, 0.75, self.tol), Status.RECIPROCAL)

    def test_plain_incorrect(self):
        self.assertEqual(classify(0.5, 0.75, self.tol), Status.INCORRECT)


class GradeAnswerTests(unittest.TestCase):
    def test_full_marks(self):
        r = grade_answer("q1", "3/4", "0.75", 2)
        self.assertEqual((r.status, r.points), (Status.CORRECT, 2))

    def test_partial_credit_follows_policy(self):
        policy = CreditPolicy(sign_error=0.25)
        r = grade_answer("q2", "4", "-4", 4, policy=policy)
        self.assertEqual((r.status, r.points), (Status.SIGN_ERROR, 1))

    def test_blank_and_unreadable_get_zero(self):
        self.assertEqual(grade_answer("q", "", "1", 2).status, Status.BLANK)
        r = grade_answer("q", "one", "1", 2)
        self.assertEqual((r.status, r.points), (Status.UNREADABLE, 0))

    def test_feedback_is_filled(self):
        r = grade_answer("q", "1.25", "12.5", 1)
        self.assertIn("power of ten", r.feedback)


if __name__ == "__main__":
    unittest.main()

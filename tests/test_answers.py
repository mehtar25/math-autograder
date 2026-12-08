import math
import unittest

from autograder.answers import AnswerParseError, normalize, parse_answer


class ParseAnswerTests(unittest.TestCase):
    def test_equivalent_forms_of_three_quarters(self):
        for text in ["0.75", ".75", "3/4", "6/8", "7.5e-1", " 0.75 ", "x = 3/4"]:
            with self.subTest(text=text):
                self.assertAlmostEqual(parse_answer(text), 0.75)

    def test_negative_numbers_and_unicode_minus(self):
        self.assertEqual(parse_answer("-4"), -4)
        self.assertEqual(parse_answer("−4"), -4)

    def test_constants_and_functions(self):
        self.assertAlmostEqual(parse_answer("pi/4"), math.pi / 4)
        self.assertAlmostEqual(parse_answer("π/4"), math.pi / 4)
        self.assertAlmostEqual(parse_answer("sqrt(2)/2"), math.sqrt(2) / 2)
        self.assertAlmostEqual(parse_answer("e^2"), math.e**2)
        self.assertAlmostEqual(parse_answer("ln(e)"), 1)

    def test_implied_multiplication(self):
        self.assertAlmostEqual(parse_answer("2pi"), 2 * math.pi)
        self.assertAlmostEqual(parse_answer("3sqrt(2)"), 3 * math.sqrt(2))
        self.assertAlmostEqual(parse_answer("2(3+1)"), 8)

    def test_scientific_notation_is_not_treated_as_e(self):
        self.assertEqual(parse_answer("1.5e3"), 1500)
        self.assertEqual(parse_answer("2E-2"), 0.02)

    def test_thousands_separator(self):
        self.assertEqual(parse_answer("2,500"), 2500)

    def test_rejects_words_and_code(self):
        for text in ["three quarters", "__import__('os')", "open('x')", "x", "1/0", "sqrt(-1)", "2**1000"]:
            with self.subTest(text=text):
                with self.assertRaises(AnswerParseError):
                    parse_answer(text)

    def test_blank_answer(self):
        for text in [None, "", "   "]:
            with self.assertRaises(AnswerParseError):
                parse_answer(text)

    def test_normalize(self):
        self.assertEqual(normalize("  X = 2^3 "), "2**3")
        self.assertEqual(normalize("2pi"), "2*pi")


if __name__ == "__main__":
    unittest.main()

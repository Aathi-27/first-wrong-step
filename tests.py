"""Tests for the diagnosis. Run: python3 tests.py

The labelled set is part of the suite: a rule that stops matching a trace fails
the build, which is the only way a rule set stays honest as it grows.
"""

from __future__ import annotations

import unittest
from fractions import Fraction

import algebra as A
import cases
import diagnose as D


class Parsing(unittest.TestCase):
    def test_implicit_multiplication(self):
        lhs, rhs = A.parse_line("2x + 3 = 7")
        self.assertTrue(A.equivalent(lhs, rhs, *A.parse_line("2*x + 3 = 7")))

    def test_brackets_and_powers(self):
        lhs, rhs = A.parse_line("3(x + 1)^2 = 12")
        self.assertTrue(A.equivalent(lhs, rhs, *A.parse_line("3x^2 + 6x + 3 = 12")))

    def test_rejects_two_variables(self):
        with self.assertRaises(A.ParseError):
            A.parse_line("2y = 4")

    def test_rejects_a_line_without_equals(self):
        with self.assertRaises(A.ParseError):
            A.parse_line("2x + 3")


class Equivalence(unittest.TestCase):
    def test_adding_to_both_sides_keeps_solutions(self):
        self.assertTrue(A.equivalent(*A.parse_line("x + 3 = 7"), *A.parse_line("x = 4")))

    def test_dividing_both_sides_keeps_solutions(self):
        self.assertTrue(A.equivalent(*A.parse_line("3x = 12"), *A.parse_line("x = 4")))

    def test_fraction_clearing_keeps_solutions(self):
        self.assertTrue(A.equivalent(*A.parse_line("x/2 + x/3 = 5"), *A.parse_line("5x/6 = 5")))

    def test_moving_a_term_without_flipping_the_sign_breaks_it(self):
        self.assertFalse(A.equivalent(*A.parse_line("x + 3 = 7"), *A.parse_line("x = 7 + 3")))

    def test_solution_sets_are_reported(self):
        self.assertEqual(A.solution_text(*A.parse_line("x^2 = 3x")), "x = 0, x = 3")
        self.assertEqual(A.solution_text(*A.parse_line("x + 1 = x + 2")), "no solution")


class Rules(unittest.TestCase):
    def check(self, lines, expected_rule, expected_line):
        d = D.diagnose(lines)
        self.assertEqual(d.rule if d.first_error else "correct", expected_rule, lines)
        self.assertEqual(d.first_error, expected_line, lines)

    def test_distribution_to_first_term_only(self):
        self.check(["2(x + 3) = 10", "2x + 3 = 10"], "distribute_first_only", 2)

    def test_minus_reaching_only_the_first_term(self):
        self.check(["8 - (3x - 5) = 2", "8 - 3x - 5 = 2"], "sign_inside_bracket", 2)

    def test_moving_a_term_without_changing_its_sign(self):
        self.check(["x + 3 = 7", "x = 7 + 3"], "moved_term_sign", 2)

    def test_adding_fractions_across(self):
        self.check(["x/2 + x/3 = 5", "2x/5 = 5"], "add_across_fractions", 2)

    def test_cancelling_inside_a_sum(self):
        self.check(["(x + 2)/2 = 5", "x = 5"], "cancel_terms_in_fraction", 2)

    def test_losing_a_root(self):
        self.check(["x^2 = 3x", "x = 3"], "lost_root", 2)

    def test_combining_unlike_terms(self):
        self.check(["2x + 3 = 11", "5x = 11"], "combined_unlike", 2)

    def test_scaling_one_side(self):
        self.check(["x/2 = 5", "x = 5"], "scaled_one_side", 2)

    def test_flipping_one_term(self):
        self.check(["3x + 5 = 20", "3x - 5 = 20"], "sign_flip_term", 2)

    def test_dropping_a_term(self):
        self.check(["2x + 3 = 7", "2x = 7"], "dropped_term", 2)

    def test_correct_work_is_not_flagged(self):
        d = D.diagnose(["3(x - 2) = 9", "3x - 6 = 9", "3x = 15", "x = 5"])
        self.assertTrue(d.correct)
        self.assertIsNone(d.first_error)

    def test_first_error_wins_over_later_ones(self):
        d = D.diagnose(["x + 3 = 7", "x = 7 + 3", "x = 10"])
        self.assertEqual(d.first_error, 2)


class LabelledSet(unittest.TestCase):
    def test_every_trace(self):
        wrong = []
        for t in cases.TRACES:
            d = D.diagnose(t["lines"])
            got = "correct" if d.first_error is None else d.rule
            if got != t["label"] or (t["line"] is not None and d.first_error != t["line"]):
                wrong.append((t["id"], t["label"], got, t["line"], d.first_error))
        self.assertEqual(wrong, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)

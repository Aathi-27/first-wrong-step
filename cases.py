"""The labelled set: student working with one named misconception, or none.

Each trace is a student's line-by-line work on one equation. The label is the
misconception behind the first step that stops being equivalent, or "correct"
when every line keeps the same solution set. The numbers are ordinary ones a
year 9 or 10 class would meet.

This is a small hand-built set, not a corpus of real student work. It exists so
that a change to a rule has to face every case the rule claims, and so the
numbers in the README are reproducible.
"""

from __future__ import annotations

TRACES: list[dict] = [
    # ---------------------------------------------------------- distribution
    {"id": "d1", "label": "distribute_first_only", "line": 2,
     "lines": ["2(x + 3) = 10", "2x + 3 = 10", "2x = 7", "x = 7/2"]},
    {"id": "d2", "label": "distribute_first_only", "line": 2,
     "lines": ["3(2x - 1) = 15", "6x - 1 = 15", "6x = 16", "x = 8/3"]},
    {"id": "d3", "label": "distribute_first_only", "line": 2,
     "lines": ["5(x + 2) = 20", "5x + 2 = 20", "5x = 18", "x = 18/5"]},
    {"id": "d4", "label": "distribute_first_only", "line": 2,
     "lines": ["4(2x - 3) = 20", "8x - 3 = 20", "8x = 23", "x = 23/8"]},

    # ---------------------------------------------------------- bracket signs
    {"id": "b1", "label": "sign_inside_bracket", "line": 2,
     "lines": ["8 - (3x - 5) = 2", "8 - 3x - 5 = 2", "3x = 1", "x = 1/3"]},
    {"id": "b2", "label": "sign_inside_bracket", "line": 2,
     "lines": ["10 - (2x + 4) = 6", "10 - 2x + 4 = 6", "2x = 8", "x = 4"]},
    {"id": "b3", "label": "sign_inside_bracket", "line": 2,
     "lines": ["4 - (x - 2) = 9", "4 - x - 2 = 9", "x = -7"]},

    # ---------------------------------------------------------- moving terms
    {"id": "m1", "label": "moved_term_sign", "line": 2,
     "lines": ["x + 3 = 7", "x = 7 + 3", "x = 10"]},
    {"id": "m2", "label": "moved_term_sign", "line": 2,
     "lines": ["5x + 4 = 19", "5x = 19 + 4", "5x = 23", "x = 23/5"]},
    {"id": "m3", "label": "moved_term_sign", "line": 2,
     "lines": ["2x - 6 = 10", "2x = 10 - 6", "2x = 4", "x = 2"]},

    # ---------------------------------------------------------- fractions
    {"id": "f1", "label": "add_across_fractions", "line": 2,
     "lines": ["x/2 + x/3 = 5", "2x/5 = 5", "x = 25/2"]},
    {"id": "f2", "label": "add_across_fractions", "line": 2,
     "lines": ["1/2 + 1/3 = 5/6", "1/2 + 1/3 = 2/5"]},
    {"id": "f3", "label": "add_across_fractions", "line": 2,
     "lines": ["x/4 + x/2 = 3", "2x/6 = 3", "x = 9"]},
    {"id": "f4", "label": "cancel_terms_in_fraction", "line": 2,
     "lines": ["(x + 2)/2 = 5", "x = 5"]},
    {"id": "f5", "label": "cancel_terms_in_fraction", "line": 2,
     "lines": ["(2x + 6)/2 = 8", "2x = 8", "x = 4"]},
    {"id": "f6", "label": "cancel_terms_in_fraction", "line": 2,
     "lines": ["(x + 4)/4 = 3", "x = 3"]},

    # ---------------------------------------------------------- roots
    {"id": "r1", "label": "lost_root", "line": 2,
     "lines": ["x^2 = 3x", "x = 3"]},
    {"id": "r2", "label": "lost_root", "line": 2,
     "lines": ["x^2 = 7x", "x = 7"]},
    {"id": "r3", "label": "lost_root", "line": 2,
     "lines": ["2x^2 = 8x", "2x = 8", "x = 4"]},

    # ---------------------------------------------------------- unlike terms
    {"id": "u1", "label": "combined_unlike", "line": 2,
     "lines": ["2x + 3 = 11", "5x = 11", "x = 11/5"]},
    {"id": "u2", "label": "combined_unlike", "line": 2,
     "lines": ["3x + 5 = 20", "8x = 20", "x = 5/2"]},

    # ---------------------------------------------------------- one side only
    {"id": "s1", "label": "scaled_one_side", "line": 2,
     "lines": ["x/2 = 5", "x = 5"]},
    {"id": "s2", "label": "scaled_one_side", "line": 2,
     "lines": ["3x = 12", "6x = 12", "x = 2"]},
    {"id": "s3", "label": "scaled_one_side", "line": 2,
     "lines": ["x/4 = 3", "x = 3"]},

    # ---------------------------------------------------------- sign flips
    {"id": "g1", "label": "sign_flip_term", "line": 2,
     "lines": ["3x + 5 = 20", "3x - 5 = 20", "3x = 25"]},
    {"id": "g2", "label": "sign_flip_term", "line": 2,
     "lines": ["7 - 2x = 3", "7 + 2x = 3", "2x = -4", "x = -2"]},

    # ---------------------------------------------------------- dropped terms
    {"id": "p1", "label": "dropped_term", "line": 2,
     "lines": ["2x + 3 = 7", "2x = 7", "x = 7/2"]},
    {"id": "p2", "label": "dropped_term", "line": 2,
     "lines": ["5x - 4 = 16", "5x = 16", "x = 16/5"]},

    # ---------------------------------------------------------- correct work
    {"id": "c1", "label": "correct", "line": None,
     "lines": ["2x + 3 = 7", "2x = 4", "x = 2"]},
    {"id": "c2", "label": "correct", "line": None,
     "lines": ["3(x - 2) = 9", "3x - 6 = 9", "3x = 15", "x = 5"]},
    {"id": "c3", "label": "correct", "line": None,
     "lines": ["x/2 + x/3 = 5", "5x/6 = 5", "x = 6"]},
    {"id": "c4", "label": "correct", "line": None,
     "lines": ["x^2 = 5x", "x^2 - 5x = 0", "x(x - 5) = 0"]},
    {"id": "c5", "label": "correct", "line": None,
     "lines": ["2(x + 1) = 3(x - 1)", "2x + 2 = 3x - 3", "2 = x - 3", "x = 5"]},
    {"id": "c6", "label": "correct", "line": None,
     "lines": ["8 - (3x - 5) = 2", "13 - 3x = 2", "3x = 11", "x = 11/3"]},
    {"id": "c7", "label": "correct", "line": None,
     "lines": ["x/2 = 3", "x = 6"]},
    {"id": "c8", "label": "correct", "line": None,
     "lines": ["(x + 2)/2 = 5", "x + 2 = 10", "x = 8"]},
    {"id": "c9", "label": "correct", "line": None,
     "lines": ["5x - 4 = 16", "5x = 20", "x = 4"]},
    {"id": "c10", "label": "correct", "line": None,
     "lines": ["3x + 5 = 20", "3x = 15", "x = 5"]},
]

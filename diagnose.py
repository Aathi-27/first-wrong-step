"""Read a student's line-by-line working and name the misconception behind the
first step that stops being equivalent.

The idea is narrow on purpose. A mark tells a student they were wrong. The
useful thing is which of their *moves* was wrong, because a move is a belief
you can teach against: "you distributed the 4 to the first term only", "you
moved the 3 across without changing its sign", "you divided both sides by x and
lost a root".

Each rule below is a wrong move, written as a transformation of the previous
line. Detection is: apply every rule to the previous line, and see which one
produces exactly the line the student wrote. That makes a diagnosis checkable
(the rewrite is shown) and it makes the rule set testable (a labelled set of
traces either matches or it does not).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

import algebra as A


@dataclass
class Rule:
    id: str
    name: str
    explanation: str
    why: str
    repair: str


RULES: dict[str, Rule] = {
    "distribute_first_only": Rule(
        "distribute_first_only",
        "distributed to the first term only",
        "You multiplied the first term inside the bracket by the outside number "
        "and left the second term as it was.",
        "Distribution is a property of the whole bracket: every term inside gets "
        "multiplied, not just the one nearest the number.",
        "Expand 4(2x - 3), then check it with x = 1 by evaluating both forms.",
    ),
    "sign_inside_bracket": Rule(
        "sign_inside_bracket",
        "the minus only reached the first term",
        "When you removed the bracket, the minus sign changed the sign of the "
        "first term inside and not the rest.",
        "Subtracting a bracket subtracts every term in it. The bracket is one "
        "quantity, so the minus applies to the whole quantity.",
        "Simplify 9 - (2x - 7), then substitute x = 2 into your answer and into the original.",
    ),
    "add_across_fractions": Rule(
        "add_across_fractions",
        "added the tops and the bottoms",
        "You added the numerators and added the denominators as if fractions "
        "added the way whole numbers do.",
        "A fraction is a number, not two numbers. Adding the denominators changes "
        "the size of the pieces, so the answer no longer measures the same thing.",
        "Work out 2/3 + 1/4 with a common denominator, then compare it with (2+1)/(3+4).",
    ),
    "cancel_terms_in_fraction": Rule(
        "cancel_terms_in_fraction",
        "cancelled a number inside a sum",
        "You cancelled a factor that was multiplying one term of the numerator "
        "but not the others.",
        "You can only cancel a factor that multiplies the whole numerator. In "
        "(x + 2)/2 the 2 divides the x as well, so the sum cannot be split that way.",
        "Simplify (6x + 8)/2, then check your answer with x = 1.",
    ),
    "moved_term_sign": Rule(
        "moved_term_sign",
        "moved a term across without changing its sign",
        "A term crossed the equals sign and kept the sign it had.",
        "The equals sign is a balance. Moving a term to the other side is "
        "subtracting it from both sides, which changes its sign.",
        "Solve 5x + 4 = 19, and after each line substitute your answer into the line above it.",
    ),
    "sign_flip_term": Rule(
        "sign_flip_term",
        "changed the sign of one term",
        "Exactly one term changed sign between the two lines, with nothing else "
        "in the step to justify it.",
        "A sign only changes when you subtract that term or multiply the whole "
        "side by a negative. One term changing alone breaks the balance.",
        "Solve 7 - 2x = 3 and write down, for each line, what you did to both sides.",
    ),
    "scaled_one_side": Rule(
        "scaled_one_side",
        "multiplied only one side",
        "One side was multiplied by a number and the other was not.",
        "An equation stays true only if the same operation is done to both sides. "
        "One side alone changes the solution.",
        "Solve x/3 = 4, and write the operation you apply to each side at every step.",
    ),
    "dropped_term": Rule(
        "dropped_term",
        "a term disappeared",
        "A term that was in the previous line is missing from this one.",
        "Terms do not vanish. A term can combine with another or cancel against "
        "the other side, but it has to go somewhere.",
        "Solve 3x - 5 = 2x + 4 and circle every term you move.",
    ),
    "lost_root": Rule(
        "lost_root",
        "divided by the variable and lost a solution",
        "Both sides were divided by something containing x, so one of the "
        "solutions disappeared.",
        "Dividing by an expression containing x is only safe when that expression "
        "cannot be zero. Here it can, and the case it rules out is a real solution.",
        "Solve x^2 = 5x and count the solutions before you divide anything.",
    ),
    "combined_unlike": Rule(
        "combined_unlike",
        "combined terms that are not alike",
        "A term in x and a constant were added together as if they were the same kind.",
        "2x and 3 are different objects: two of something, plus three ones. They "
        "can only be added once x is known.",
        "Simplify 2x + 3 + 4x - 1 and say which terms you were allowed to add.",
    ),
    "unclassified": Rule(
        "unclassified",
        "this step changes the solutions, but no single move explains it",
        "The two lines do not have the same solution set, and none of the "
        "misconceptions this tool knows produces the second line from the first.",
        "Something changed that the tool cannot name. The next move is to check the "
        "step by substitution rather than to guess.",
        "Substitute a value for x in both lines and compare; then rewrite the step "
        "showing the operation applied to both sides.",
    ),
}


@dataclass
class Step:
    number: int
    raw: str
    lhs: object = None
    rhs: object = None
    error: str = ""
    equivalent: bool | None = None
    rule: str = ""
    detail: str = ""
    solutions: str = ""
    previous_solutions: str = ""
    note: str = ""


@dataclass
class Diagnosis:
    steps: list[Step] = field(default_factory=list)
    first_error: int | None = None
    rule: str = ""
    correct: bool = False
    note: str = ""

    @property
    def rule_info(self) -> Rule | None:
        return RULES.get(self.rule) if self.rule else None


# ---------------------------------------------------------------- helpers


def _is_constant(node) -> bool:
    n, d = A.to_rational(node)
    return max(n) == 0 if n else True


def _const_value(node) -> Fraction | None:
    if not _is_constant(node):
        return None
    n, d = A.to_rational(node)
    return n.get(0, Fraction(0)) / d.get(0, Fraction(1))


def _subterms(node) -> list:
    """Every subtree, so a rule can be tried at any depth."""
    out = [node]
    kind = node[0]
    if kind in ("add", "mul"):
        for child in node[1]:
            out += _subterms(child)
    elif kind in ("div",):
        out += _subterms(node[1]) + _subterms(node[2])
    elif kind == "neg":
        out += _subterms(node[1])
    elif kind == "pow":
        out += _subterms(node[1])
    return out


def _replace(node, target, replacement):
    """Rebuild the tree with `target` (matched by identity) swapped out."""
    if node is target:
        return replacement
    kind = node[0]
    if kind in ("add", "mul"):
        return (kind, [_replace(c, target, replacement) for c in node[1]])
    if kind == "div":
        return ("div", _replace(node[1], target, replacement), _replace(node[2], target, replacement))
    if kind == "neg":
        return ("neg", _replace(node[1], target, replacement))
    if kind == "pow":
        return ("pow", _replace(node[1], target, replacement), node[2])
    return node


def _same(a_lhs, a_rhs, b_lhs, b_rhs) -> bool:
    try:
        return A.equivalent(a_lhs, a_rhs, b_lhs, b_rhs)
    except A.ParseError:
        return False


# ---------------------------------------------------------------- subtree rules


def _rule_rewrites(node) -> list[tuple[object, str]]:
    """Candidate wrong rewrites of one expression, with the rule that made it."""
    out = []
    for sub in _subterms(node):
        kind = sub[0]
        # a(b + c) -> ab + c
        if kind == "mul" and len(sub[1]) == 2:
            left, right = sub[1]
            for const, bracket in ((left, right), (right, left)):
                if bracket[0] == "add" and len(bracket[1]) >= 2 and _is_constant(const):
                    terms = bracket[1]
                    wrong = ("add", [("mul", [const, terms[0]])] + list(terms[1:]))
                    out.append((wrong, "distribute_first_only"))
        # -(a + b) -> -a + b
        if kind == "neg" and sub[1][0] == "add" and len(sub[1][1]) >= 2:
            terms = sub[1][1]
            wrong = ("add", [("neg", terms[0])] + list(terms[1:]))
            out.append((wrong, "sign_inside_bracket"))
        # a + (-(b + c)) -> a - b + c
        if kind == "add":
            terms = sub[1]
            for i, term in enumerate(terms):
                if term[0] == "neg" and term[1][0] == "add" and len(term[1][1]) >= 2:
                    inner = term[1][1]
                    wrong_terms = list(terms[:i]) + [("neg", inner[0])] + list(inner[1:]) + list(terms[i + 1:])
                    out.append((("add", wrong_terms), "sign_inside_bracket"))
        # a/b + c/d -> (a+c)/(b+d)
        if kind == "add":
            terms = sub[1]
            for i in range(len(terms)):
                for j in range(i + 1, len(terms)):
                    if terms[i][0] == "div" and terms[j][0] == "div":
                        wrong = ("div",
                                 ("add", [terms[i][1], terms[j][1]]),
                                 ("add", [terms[i][2], terms[j][2]]))
                        rest = [t for k, t in enumerate(terms) if k not in (i, j)]
                        out.append((("add", [wrong] + rest) if rest else wrong, "add_across_fractions"))
        # (x + k)/k -> x   (cancelling a term of the numerator)
        if kind == "div" and sub[1][0] == "add" and _is_constant(sub[2]):
            den = _const_value(sub[2])
            if den not in (None, 0):
                terms = sub[1][1]
                for i, term in enumerate(terms):
                    val = _const_value(term)
                    if val is None or len(terms) < 2:
                        continue
                    if val == den or (den and val % den == 0):
                        rest = [t for k, t in enumerate(terms) if k != i]
                        out.append((("add", rest) if len(rest) > 1 else rest[0],
                                    "cancel_terms_in_fraction"))
        # 2x + 3 -> 5x
        if kind == "add" and len(sub[1]) == 2:
            a, b = sub[1]
            if a[0] == "mul" and _is_constant(a[1][0]) and b[0] == "num":
                k = _const_value(a[1][0])
                c = _const_value(b)
                if k is not None and c is not None and a[1][1] == ("var",):
                    out.append((("mul", [("num", k + c), ("var",)]), "combined_unlike"))
            if b[0] == "mul" and _is_constant(b[1][0]) and a[0] == "num":
                k = _const_value(b[1][0])
                c = _const_value(a)
                if k is not None and c is not None and b[1][1] == ("var",):
                    out.append((("mul", [("num", k + c), ("var",)]), "combined_unlike"))
    return out


# ---------------------------------------------------------------- equation-level rules


def _side_polys(node):
    n, d = A.to_rational(node)
    if len(d) > 1 or d.get(0, Fraction(1)) != 1:
        # a side that is not a plain polynomial: bring it over a common
        # denominator so comparisons stay exact
        return n, d
    return n, d


def _side_diffs(prev_side, cur_side) -> list[tuple[int, Fraction, Fraction]]:
    """(degree, old, new) for every coefficient that changed on one side."""
    pn, pd = _side_polys(prev_side)
    cn, cd = _side_polys(cur_side)
    a = A._mul_poly(pn, cd)
    b = A._mul_poly(cn, pd)
    degrees = set(a) | set(b)
    return [(d, a.get(d, Fraction(0)), b.get(d, Fraction(0)))
            for d in sorted(degrees)
            if a.get(d, Fraction(0)) != b.get(d, Fraction(0))]


def _side_scaled(prev_side, cur_side) -> bool:
    """cur is prev multiplied by a constant other than 1 (or 0)."""
    pn, pd = _side_polys(prev_side)
    cn, cd = _side_polys(cur_side)
    left = A._mul_poly(pn, cd)
    right = A._mul_poly(cn, pd)
    if not left or not right:
        return False
    if left == right:
        return False
    return A.proportional(left, right)


def _equation_rules(prev, cur) -> list[str]:
    """Rules that only make sense comparing the two lines as wholes."""
    hits = []
    pl, pr = prev
    cl, cr = cur
    try:
        dl = _side_diffs(pl, cl)
        dr = _side_diffs(pr, cr)
        # one side multiplied by a constant, the other left alone
        if not dr and _side_scaled(pl, cl):
            hits.append("scaled_one_side")
        if not dl and _side_scaled(pr, cr):
            hits.append("scaled_one_side")
        # exactly one term changed sign on one side, nothing else moved
        for diffs, other in ((dl, dr), (dr, dl)):
            if other or len(diffs) != 1:
                continue
            deg, old, new = diffs[0]
            if new == 0:
                hits.append("dropped_term")
            elif old != 0 and old == -new:
                hits.append("sign_flip_term")
    except A.ParseError:
        pass
    # a term crossed the equals sign and kept its sign
    if _moved_without_sign_change(pl, pr, cl, cr):
        hits.append("moved_term_sign")
    # a solution disappeared
    try:
        before = A.solutions(pl, pr)
        after = A.solutions(cl, cr)
        if before and after is not None and len(after) < len(before) and set(after) < set(before):
            hits.append("lost_root")
    except A.ParseError:
        pass
    return hits


def _leading_ratio(a: dict, b: dict):
    da, db = max(a), max(b)
    if a[da] == 0 or b[db] == 0:
        return None
    return b[db] / a[da]


def _coeff_diffs(a: dict, b: dict) -> list[int]:
    degrees = set(a) | set(b)
    return [d for d in degrees if a.get(d, Fraction(0)) != b.get(d, Fraction(0))]


def _ratio(prev_node, cur_node):
    """cur / prev when both are constants, else None."""
    p = _const_value(prev_node)
    c = _const_value(cur_node)
    if p is None or c is None or p == 0:
        return None
    return c / p


def _moved_without_sign_change(pl, pr, cl, cr) -> bool:
    """prev: (A + b) = c   cur: A = c + b   with b keeping its sign."""
    if pr[0] != "num" or cr[0] != "add":
        return False
    if pl[0] != "add":
        return False
    c_val = _const_value(pr)
    if c_val is None:
        return False
    for term in pl[1]:
        b_val = _const_value(term)
        if b_val is None or b_val == 0:
            continue
        rest_terms = [t for t in pl[1] if t is not term]
        rest = ("add", rest_terms) if len(rest_terms) > 1 else (rest_terms[0] if rest_terms else ("num", Fraction(0)))
        # the student wrote the same term on the other side, unchanged
        candidate_terms = list(cr[1])
        if len(candidate_terms) == 2:
            if _const_value(candidate_terms[0]) == c_val and _const_value(candidate_terms[1]) == b_val:
                return _same(rest, cr, cl, cr) or _same(rest, pr, cl, ("num", c_val + b_val))
            if _const_value(candidate_terms[1]) == c_val and _const_value(candidate_terms[0]) == b_val:
                return _same(rest, cr, cl, cr) or _same(rest, pr, cl, ("num", c_val + b_val))
    return False


# ---------------------------------------------------------------- the diagnosis


def diagnose(lines: list[str]) -> Diagnosis:
    d = Diagnosis()
    prev = None
    for i, raw in enumerate(lines, start=1):
        step = Step(number=i, raw=raw.strip())
        if not step.raw:
            continue
        try:
            step.lhs, step.rhs = A.parse_line(step.raw)
        except A.ParseError as exc:
            step.error = str(exc)
            d.steps.append(step)
            if d.first_error is None:
                d.first_error = i
                d.rule = "unclassified"
                d.note = f"line {i} could not be read: {exc}"
            prev = prev
            continue
        step.solutions = A.solution_text(step.lhs, step.rhs)
        if prev is not None:
            pl, pr = prev
            step.previous_solutions = A.solution_text(pl, pr)
            step.equivalent = A.equivalent(pl, pr, step.lhs, step.rhs)
            if step.equivalent:
                step.note = "same solution set as the line above"
                if A.has_variable_denominator(step.lhs, step.rhs) or A.has_variable_denominator(pl, pr):
                    step.note = "same solution set, but the step divides by something containing x"
            else:
                rule = _match(pl, pr, step.lhs, step.rhs)
                step.rule = rule
                if d.first_error is None:
                    d.first_error = i
                    d.rule = rule
                info = RULES.get(rule)
                step.detail = info.explanation if info else ""
        else:
            step.note = "starting line"
        d.steps.append(step)
        prev = (step.lhs, step.rhs)
    if d.first_error is None:
        d.correct = True
        d.note = "every line keeps the same solution set"
    return d


def _match(pl, pr, cl, cr) -> str:
    # 1. a rewrite of one side, at any depth
    for side_name, prev_side, cur_side, other in (("lhs", pl, cl, pr), ("rhs", pr, cr, pl)):
        for wrong, rule in _rule_rewrites(prev_side):
            if side_name == "lhs" and _same(wrong, other, cl, cr):
                return rule
            if side_name == "rhs" and _same(other, wrong, cl, cr):
                return rule
    # 1b. the student replaced one side with a wrong value of the other side
    #     (adding fractions in their head, then writing the result on the right)
    for wrong, rule in _rule_rewrites(pl):
        if _same(cl, pl, cl, pl) and _same(wrong, pr, cr, pr):
            return rule
    for wrong, rule in _rule_rewrites(pr):
        if _same(cr, pr, cr, pr) and _same(pl, wrong, pl, cr):
            return rule
    # 2. whole-equation explanations
    hits = _equation_rules((pl, pr), (cl, cr))
    for preferred in ("lost_root", "moved_term_sign", "scaled_one_side",
                      "sign_flip_term", "dropped_term"):
        if preferred in hits:
            return preferred
    return "unclassified"


def report_text(d: Diagnosis) -> str:
    out = []
    for step in d.steps:
        if step.error:
            out.append(f"{step.number}. {step.raw}   [could not read: {step.error}]")
            continue
        if step.equivalent:
            mark = "ok"
        elif step.rule:
            mark = f"first wrong step: {RULES[step.rule].name}"
        else:
            mark = "not equivalent"
        out.append(f"{step.number}. {step.raw}   [{mark}]")
    if d.first_error:
        step = d.steps[d.first_error - 1]
        info = RULES.get(step.rule or "unclassified")
        out.append("")
        out.append(f"Step {d.first_error} is where it breaks: {info.name}.")
        out.append(info.explanation)
        out.append(f"Before: {step.previous_solutions}.  After: {step.solutions}.")
        out.append(f"Why it matters: {info.why}")
        out.append(f"Repair: {info.repair}")
    else:
        out.append("")
        out.append("Every step keeps the same solution set.")
    return "\n".join(out)

"""A small algebra engine: parse a student's line, compare two lines.

Only what this project needs: one variable, rational numbers, + - * / and
integer powers, implicit multiplication (2x, 3(x+1)), and the ability to say
whether two equations have the same solution set.

The comparison is exact (fractions, not floats), which matters because the
whole point is to catch a change the student believes is harmless.
"""

from __future__ import annotations

import re
from fractions import Fraction

VAR = "x"


class ParseError(ValueError):
    pass


# ---------------------------------------------------------------- tokenizer

_TOKEN = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)|([A-Za-z])|(\*\*|[-+*/^()=]))")


def tokenize(text: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise ParseError(f"cannot read {text[pos:pos+12]!r}")
        num, name, op = m.groups()
        if num is not None:
            tokens.append(("num", num))
        elif name is not None:
            if name.lower() != VAR:
                raise ParseError(f"only {VAR} is supported, found {name!r}")
            tokens.append(("var", name))
        else:
            tokens.append(("op", "**" if op == "**" else op))
        pos = m.end()
    return tokens


# ---------------------------------------------------------------- parser
# nodes are tuples: ('num', Fraction) ('var',) ('add', [..]) ('mul', [..])
# ('div', a, b) ('pow', a, int) ('neg', a)


class Parser:
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def parse_expr(self):
        node = self.parse_term()
        while self.peek() == ("op", "+") or self.peek() == ("op", "-"):
            op = self.take()[1]
            rhs = self.parse_term()
            node = ("add", [node, rhs]) if op == "+" else ("add", [node, ("neg", rhs)])
        return node

    def parse_term(self):
        node = self.parse_unary()
        while True:
            kind, val = self.peek()
            if (kind, val) == ("op", "*"):
                self.take()
                node = ("mul", [node, self.parse_unary()])
            elif (kind, val) == ("op", "/"):
                self.take()
                node = ("div", node, self.parse_unary())
            elif kind in ("num", "var") or (kind, val) == ("op", "("):
                node = ("mul", [node, self.parse_unary()])  # implicit: 2x, 3(x+1)
            else:
                return node

    def parse_unary(self):
        if self.peek() == ("op", "-"):
            self.take()
            return ("neg", self.parse_unary())
        if self.peek() == ("op", "+"):
            self.take()
            return self.parse_unary()
        return self.parse_power()

    def parse_power(self):
        base = self.parse_atom()
        if self.peek() == ("op", "^"):
            self.take()
            kind, val = self.take()
            if kind != "num" or "." in val:
                raise ParseError("exponent must be a whole number")
            return ("pow", base, int(val))
        return base

    def parse_atom(self):
        kind, val = self.take()
        if kind == "num":
            return ("num", Fraction(val))
        if kind == "var":
            return ("var",)
        if (kind, val) == ("op", "("):
            node = self.parse_expr()
            if self.take() != ("op", ")"):
                raise ParseError("missing closing bracket")
            return node
        raise ParseError(f"unexpected {val!r}")


def parse_expr(text: str):
    p = Parser(tokenize(text))
    node = p.parse_expr()
    if p.i != len(p.t):
        raise ParseError(f"left over: {' '.join(v for _, v in p.t[p.i:])}")
    return node


def parse_line(text: str):
    """Split one line of working into (lhs, rhs). A line without '=' raises."""
    if "=" not in text:
        raise ParseError("a line needs an = sign")
    parts = [p for p in re.split(r"=", text)]
    if len(parts) != 2:
        raise ParseError("one = per line")
    lhs, rhs = parts
    if not lhs.strip() or not rhs.strip():
        raise ParseError("empty side")
    return parse_expr(lhs), parse_expr(rhs)


# ---------------------------------------------------------------- rational polynomials
# A rational function is (num, den), each a dict {degree: Fraction}.


def _clean(poly: dict) -> dict:
    return {d: c for d, c in poly.items() if c != 0}


def _add_poly(a: dict, b: dict, sign: int = 1) -> dict:
    out = dict(a)
    for d, c in b.items():
        out[d] = out.get(d, Fraction(0)) + sign * c
    return _clean(out)


def _mul_poly(a: dict, b: dict) -> dict:
    out: dict = {}
    for da, ca in a.items():
        for db, cb in b.items():
            out[da + db] = out.get(da + db, Fraction(0)) + ca * cb
    return _clean(out)


def _scale_poly(a: dict, k: Fraction) -> dict:
    return _clean({d: c * k for d, c in a.items()})


def _poly_str(p: dict) -> str:
    if not p:
        return "0"
    parts = []
    for d in sorted(p, reverse=True):
        c = p[d]
        if c == 0:
            continue
        term = ""
        if d == 0:
            term = f"{abs(c)}" if c.denominator != 1 else str(abs(c))
        else:
            base = VAR if d == 1 else f"{VAR}^{d}"
            coef = "" if abs(c) == 1 else (str(abs(c)) if c.denominator != 1 else str(abs(c)))
            term = f"{coef}{base}"
        parts.append(("+" if c > 0 else "-") + term)
    s = " ".join(parts)
    return s[1:].strip() if s.startswith("+") else s


def to_rational(node) -> tuple[dict, dict]:
    kind = node[0]
    if kind == "num":
        return ({0: node[1]}, {0: Fraction(1)})
    if kind == "var":
        return ({1: Fraction(1)}, {0: Fraction(1)})
    if kind == "neg":
        n, d = to_rational(node[1])
        return (_scale_poly(n, Fraction(-1)), d)
    if kind == "add":
        n = {}
        d = {0: Fraction(1)}
        for child in node[1]:
            cn, cd = to_rational(child)
            # n/d + cn/cd = (n*cd + cn*d) / (d*cd)
            n = _add_poly(_mul_poly(n, cd), _mul_poly(cn, d))
            d = _mul_poly(d, cd)
        return (n, d)
    if kind == "mul":
        n = {0: Fraction(1)}
        d = {0: Fraction(1)}
        for child in node[1]:
            cn, cd = to_rational(child)
            n = _mul_poly(n, cn)
            d = _mul_poly(d, cd)
        return (n, d)
    if kind == "div":
        an, ad = to_rational(node[1])
        bn, bd = to_rational(node[2])
        if not bn:
            raise ParseError("division by zero")
        return (_mul_poly(an, bd), _mul_poly(ad, bn))
    if kind == "pow":
        base_n, base_d = to_rational(node[1])
        e = node[2]
        if e < 0:
            if not base_n:
                raise ParseError("division by zero")
            return (_pow_poly(base_d, -e), _pow_poly(base_n, -e))
        return (_pow_poly(base_n, e), _pow_poly(base_d, e))
    raise ParseError(f"unknown node {kind}")


def _pow_poly(p: dict, e: int) -> dict:
    out = {0: Fraction(1)}
    for _ in range(e):
        out = _mul_poly(out, p)
    return out


def normalise(poly: dict) -> tuple:
    """Scale a polynomial so its leading coefficient is 1; keeps direction."""
    if not poly:
        return ()
    lead_deg = max(poly)
    lead = poly[lead_deg]
    return tuple((d, poly[d] / lead) for d in sorted(poly, reverse=True))


def proportional(a: dict, b: dict) -> bool:
    if not a and not b:
        return True
    if not a or not b:
        return False
    return normalise(a) == normalise(b)


def equation_poly(lhs, rhs) -> tuple[dict, dict]:
    """The equation as a rational function lhs - rhs."""
    ln, ld = to_rational(lhs)
    rn, rd = to_rational(rhs)
    n = _add_poly(_mul_poly(ln, rd), _scale_poly(_mul_poly(rn, ld), Fraction(-1)))
    d = _mul_poly(ld, rd)
    return (n, d)


def equivalent(lhs1, rhs1, lhs2, rhs2) -> bool:
    """Same solution set, up to multiplying the whole equation by a constant.

    n1/d1 ~ n2/d2 exactly when n1*d2 and n2*d1 are proportional as polynomials.
    """
    n1, d1 = equation_poly(lhs1, rhs1)
    n2, d2 = equation_poly(lhs2, rhs2)
    left = _mul_poly(n1, d2)
    right = _mul_poly(n2, d1)
    return proportional(left, right)


def solutions(lhs, rhs) -> list[Fraction] | None:
    """Solutions in the domain, for the report. None means every x works."""
    n, d = equation_poly(lhs, rhs)
    if not n:
        return None
    deg = max(n)
    if deg > 2:
        return []
    if deg == 0:
        return []  # a non-zero constant is never zero: no solution
    if deg == 1:
        return [-n.get(0, Fraction(0)) / n[1]]
    a = n.get(2, Fraction(0))
    b = n.get(1, Fraction(0))
    c = n.get(0, Fraction(0))
    disc = b * b - 4 * a * c
    if disc < 0:
        return []
    root = _sqrt(disc)
    if root is None:
        return []
    return sorted({(-b + root) / (2 * a), (-b - root) / (2 * a)})


def _sqrt(fr: Fraction):
    from math import isqrt

    if fr < 0:
        return None
    num, den = fr.numerator, fr.denominator
    rn, rd = isqrt(num), isqrt(den)
    if rn * rn == num and rd * rd == den:
        return Fraction(rn, rd)
    return None


def has_variable_denominator(lhs, rhs) -> bool:
    _, d1 = to_rational(lhs)
    _, d2 = to_rational(rhs)
    return any(deg > 0 and c != 0 for deg, c in d1.items()) or \
           any(deg > 0 and c != 0 for deg, c in d2.items())


def describe(node) -> str:
    """Render an AST back to readable text."""
    kind = node[0]
    if kind == "num":
        f = node[1]
        return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"
    if kind == "var":
        return VAR
    if kind == "neg":
        inner = describe(node[1])
        return f"-{inner}"
    if kind == "add":
        out = describe(node[1][0])
        for child in node[1][1:]:
            if child[0] == "neg":
                out += f" - {describe(child[1])}"
            else:
                out += f" + {describe(child)}"
        return out
    if kind == "mul":
        return " * ".join(describe(c) for c in node[1])
    if kind == "div":
        return f"({describe(node[1])})/({describe(node[2])})"
    if kind == "pow":
        return f"{describe(node[1])}^{node[2]}"
    return "?"


def describe_equation(lhs, rhs) -> str:
    return f"{describe(lhs)} = {describe(rhs)}"


def solution_text(lhs, rhs) -> str:
    sols = solutions(lhs, rhs)
    if sols is None:
        return "every x"
    if not sols:
        return "no solution"
    return ", ".join(f"{VAR} = {s}" for s in sols)

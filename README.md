# first wrong step

**A mark says a student is wrong. This says which move was wrong, why it is
wrong, and what to give them next.**

When a student solves `2(x + 3) = 10` and writes `2x + 3 = 10`, the mark is a
cross, and the cross is the least useful thing you can tell them. The useful
thing is that they distributed the 2 to the first term only. That is a belief
about how brackets work, it will produce the same error on every bracket for
the rest of the year, and it can be taught against in two minutes.

first wrong step reads a student's line-by-line working, finds the first line
that stops having the same solution set as the line above it, and names the
wrong move that produced it.

![the diagnosis](report.png)

## What it does

Paste the working, one step per line:

```
5x + 4 = 19
5x = 19 + 4
5x = 23
x = 23/5
```

It answers:

- which line is the first that changes the answer (line 2)
- which move did it (the term crossed the equals sign and kept its sign)
- what the equation meant before and after (`x = 3` became `x = 23/5`)
- why the move is wrong, in one sentence a teacher can say out loud
- one repair item aimed at that belief, not at that question

The ten wrong moves it names:

| move | what the student did |
|---|---|
| distributed to the first term only | `2(x + 3)` → `2x + 3` |
| the minus only reached the first term | `8 - (3x - 5)` → `8 - 3x - 5` |
| moved a term without changing its sign | `x + 3 = 7` → `x = 7 + 3` |
| added the tops and the bottoms | `x/2 + x/3` → `2x/5` |
| cancelled a number inside a sum | `(x + 2)/2` → `x` |
| divided by the variable and lost a root | `x^2 = 3x` → `x = 3` |
| combined terms that are not alike | `2x + 3` → `5x` |
| multiplied only one side | `x/2 = 5` → `x = 5` |
| changed the sign of one term | `3x + 5 = 20` → `3x - 5 = 20` |
| a term disappeared | `2x + 3 = 7` → `2x = 7` |

## How it works

Two pieces, both deliberately plain.

**Exact algebra.** Each line is parsed into an expression tree and turned into a
rational polynomial with `Fraction` coefficients, so nothing is approximate.
Two lines are compared by whether their solution sets match: `n1/d1 ~ n2/d2`
exactly when `n1*d2` and `n2*d1` are proportional as polynomials. That is why
`x/2 + x/3 = 5` and `5x/6 = 5` count as the same step while `x/2 + x/3 = 5` and
`2x/5 = 5` do not, and why a division by something containing `x` shows up as a
lost root rather than a rounding difference.

**Each misconception is a rewrite.** A rule is not a keyword: it is the wrong
move written as a transformation of the previous line. Detection applies every
rule at every depth of the previous line and asks which one produces exactly the
line the student wrote. That has three consequences worth having. The diagnosis
is checkable, because the rewrite is shown. The rule set is testable, because a
labelled trace either matches or does not. And a wrong step that no rule
explains is reported as unclassified with the before and after solution sets,
instead of being forced into the nearest label.

## Measured

38 traces, hand-built and labelled: 28 with exactly one misconception at a known
line, 10 correct. `eval.py` reproduces these numbers.

| | result |
|---|---|
| first wrong line found | 28 / 28 |
| misconception named | 28 / 28 |
| correct work flagged as wrong | 0 / 10 |

The set is small and it is not a corpus of real student work. What it buys is
that every rule has to answer for the cases it claims, and the suite fails if a
rule stops matching one. The honest reading is: the rules fire on the moves they
describe, and coverage of a real class is the next measurement, not this one.

## What it cannot do

- **One variable, and simple structure.** Linear and quadratic equations, plus
  rational terms. No systems, no inequalities, no geometry, no word problems,
  no logs or trigonometry.
- **Line by line.** A student who writes three moves on one line hides the one
  that went wrong; the tool will blame the line.
- **No handwriting, no photos.** The input is text.
- **Ten misconceptions.** There are more. Anything outside the list comes back
  as unclassified, with the solution sets, which is useful but not a diagnosis.
- **It does not mark.** It says where the reasoning broke, not how many marks
  the work is worth.

## The classroom plan

The point of naming a misconception is the next five minutes, so the pilot is
built around that:

1. **Before:** a 10-item diagnostic set, one item per misconception, on paper.
   Each item is written so that the misconception produces a distinctive wrong
   answer.
2. **During:** students type their working into the tool on the items they got
   wrong. The teacher sees, per student and per class, which moves are breaking,
   not which questions are.
3. **After:** each student gets the repair item for their own misconception, and
   then one fresh item of the same kind, unassisted. The measure is whether the
   specific misconception stops appearing, not whether the score moves.
4. **What would count as working:** the share of students whose misconception
   disappears on the unassisted item, against a class that only receives the
   mark. Thirty students, two classes, one topic, is enough to see whether the
   diagnosis is actionable at all.

The tool is built for that loop: it needs no model, no account and no network,
so a school can run it on a laptop in a classroom with the wifi off.

## Run it

```bash
python3 server.py        # demo at http://127.0.0.1:8766/
python3 eval.py          # the measured table
python3 tests.py         # 22 tests, the labelled set included
python3 -c "import diagnose, json; print(diagnose.report_text(diagnose.diagnose(['2(x + 3) = 10','2x + 3 = 10'])))"
```

No dependencies outside the Python standard library.

## Built with

Python 3 standard library only: `fractions` for exact arithmetic, a hand-written
tokenizer and recursive-descent parser, `http.server` for the demo. No model is
called at runtime: every diagnosis is a rule you can read, and the rewrite it
performed is shown next to it.

Built for ConstructEd 2026. The code was written with an AI coding agent (Claude)
from a written design, and every number above comes from `eval.py` on the traces
in `cases.py`.

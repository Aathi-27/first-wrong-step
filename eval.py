"""Measure the diagnosis against the labelled set.

    python3 eval.py          # table + samples/metrics.json

The set is small and hand-built, so these numbers say the rules fire on the
cases they claim. They do not say the tool works on a real class.
"""

from __future__ import annotations

import json
import os

import cases
import diagnose as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "metrics.json")


def main() -> dict:
    rows = []
    per_rule: dict[str, dict] = {}
    line_ok = 0
    rule_ok = 0
    correct_traces = 0
    false_alarms = 0
    for t in cases.TRACES:
        d = D.diagnose(t["lines"])
        got_rule = "correct" if d.first_error is None else d.rule
        got_line = d.first_error
        is_correct_trace = t["label"] == "correct"
        if is_correct_trace:
            correct_traces += 1
            if d.first_error is not None:
                false_alarms += 1
        else:
            if got_line == t["line"]:
                line_ok += 1
            if got_rule == t["label"]:
                rule_ok += 1
        bucket = per_rule.setdefault(t["label"], {"n": 0, "hit": 0})
        bucket["n"] += 1
        if got_rule == t["label"]:
            bucket["hit"] += 1
        rows.append({"id": t["id"], "expected": t["label"], "got": got_rule,
                     "expected_line": t["line"], "got_line": got_line,
                     "ok": got_rule == t["label"] and got_line == t["line"]})
    with_errors = len(cases.TRACES) - correct_traces
    metrics = {
        "traces": len(cases.TRACES),
        "traces_with_a_misconception": with_errors,
        "correct_traces": correct_traces,
        "first_error_line_accuracy": round(line_ok / with_errors, 3) if with_errors else 0,
        "misconception_top1_accuracy": round(rule_ok / with_errors, 3) if with_errors else 0,
        "correct_traces_flagged": false_alarms,
        "per_misconception": per_rule,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"metrics": metrics, "rows": rows}, fh, indent=2)

    print(f"{'misconception':<26}{'traces':>7}{'named right':>13}")
    for k, v in sorted(per_rule.items()):
        print(f"{k:<26}{v['n']:>7}{v['hit']:>13}")
    print()
    print(f"traces: {metrics['traces']}  ({with_errors} with a misconception, {correct_traces} correct)")
    print(f"first wrong line correct: {line_ok}/{with_errors}")
    print(f"misconception named correctly: {rule_ok}/{with_errors}")
    print(f"correct work flagged as wrong: {false_alarms}/{correct_traces}")
    return metrics


if __name__ == "__main__":
    main()

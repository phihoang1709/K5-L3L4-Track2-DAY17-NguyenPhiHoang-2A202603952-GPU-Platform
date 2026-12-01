"""Print the validity guard for one bench tag. Exit 1 when the tag is invalid.

Usage:  python s1_variants/guard.py <tag>
Rules (grader/evaluate.py): loss_tail_mean <= 1.15 x baseline, agreement >= 0.98.
"""
import json
import sys

base = json.load(open("results/s1/bench_baseline.json"))
tag = sys.argv[1]
cur = json.load(open(f"results/s1/bench_{tag}.json"))

lb, lt = base["train"]["loss_tail_mean"], cur["train"]["loss_tail_mean"]
ok_loss = lt <= 1.15 * lb
ok_agr = cur["infer"]["agreement_ok"]
print(f"[guard] {tag}: loss_tail {lb:.3f} -> {lt:.3f} {'OK' if ok_loss else 'FAIL'}"
      f" | agreement {cur['infer']['agreement']:.4f} {'OK' if ok_agr else 'FAIL'}")
sys.exit(0 if ok_loss and ok_agr else 1)

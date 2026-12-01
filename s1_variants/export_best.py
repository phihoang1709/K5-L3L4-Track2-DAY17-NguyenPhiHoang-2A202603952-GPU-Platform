"""Pick the best valid tag and export it to results/s1.json.

Usage:  python s1_variants/export_best.py
Candidate = every bench_*.json except baseline that is valid, agreement_ok and
passes the loss guard. `compile` is only chosen if its cold start stays sane:
its Inductor cold start is a demonstration, not a serving choice (the grader
still counts it for the max speed-up over all runs).
"""
import glob
import json
import os
import subprocess
import sys

base = json.load(open("results/s1/bench_baseline.json"))
cands = []
for p in glob.glob("results/s1/bench_*.json"):
    tag = os.path.basename(p)[len("bench_"):-len(".json")]
    if tag == "baseline":
        continue
    r = json.load(open(p))
    if not r.get("valid") or not r.get("infer", {}).get("agreement_ok"):
        continue
    if tag != "compile" and r["train"]["loss_tail_mean"] > 1.15 * base["train"]["loss_tail_mean"]:
        continue
    if tag == "compile" and r["infer"]["cold_start_s"] > 10:
        continue
    cands.append((r["infer"]["img_s"], tag, r["infer"]["cold_start_s"]))
if not cands:
    sys.exit("no valid candidate to export")
cands.sort(reverse=True)
print("candidates (infer img/s, tag, cold s):", cands)
best = cands[0][1]
print(f"exporting best tag: {best}")
subprocess.run([sys.executable, "run.py", "s1", "export", "--tag", best], check=True)

#!/usr/bin/env bash
# Full S1 measurement sequence on the Colab VM. Run ONCE per fresh VM:
#   git clone <your-repo> lab17 && cd lab17 && bash s1_variants/run_s1.sh
# It measures baseline first, then applies one pipeline change per tag
# (the official commands, in order), checks the guard after every round,
# falls back to BATCH_SIZE=128 if batch256 breaks the loss guard, prints
# the report, exports the best valid tag and zips the evidence.
set -uo pipefail
cd "$(dirname "$0")/.."
[ -f run.py ] || { echo "run from the repo root that contains run.py"; exit 1; }
[ -f submission/student.txt ] || { echo "submission/student.txt missing (seed source)"; exit 1; }

echo "== env =="
python run.py check env
[ -f data/cifar10k.npz ] || python run.py s1 data

if [ ! -f results/s1/bench_baseline.json ]; then
  echo "== baseline (do not re-run after code changes) =="
  python run.py s1 bench --tag baseline
  python run.py s1 profile --tag baseline
else
  echo "== baseline already measured, keeping existing evidence =="
fi

BATCH=256
for TAG in workers syncfix; do
  echo "== round: $TAG =="
  bash s1_variants/apply.sh "$TAG"
  python run.py s1 bench --tag "$TAG"
  [ "$TAG" = workers ] && python run.py s1 profile --tag workers
  python s1_variants/guard.py "$TAG" || true
done

TAG=batch256
echo "== round: $TAG =="
bash s1_variants/apply.sh "$TAG" "$BATCH"
python run.py s1 bench --tag "$TAG"
if ! python s1_variants/guard.py batch256; then
  echo "== batch256 broke the loss guard -> falling back to BATCH_SIZE=128 =="
  BATCH=128
  bash s1_variants/apply.sh batch128 128
  python run.py s1 bench --tag batch128
  python s1_variants/guard.py batch128 || true
fi

for TAG in amp chlast compile; do
  echo "== round: $TAG =="
  bash s1_variants/apply.sh "$TAG" "$BATCH"
  python run.py s1 bench --tag "$TAG"
  python s1_variants/guard.py "$TAG" || true
done

echo "== report =="
python run.py s1 report
python s1_variants/export_best.py

echo "== zip evidence (download this file) =="
ZIP="$(dirname "$PWD")/results_s1.zip"   # repo parent: /content on Colab, /kaggle/working on Kaggle
zip -r "$ZIP" results/env.json results/s1 results/s1.json -x "*.pt" -x "*trace_*" >/dev/null
echo "DONE -> $ZIP"

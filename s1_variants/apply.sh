#!/usr/bin/env bash
# Apply one pipeline variant:  bash s1_variants/apply.sh <tag> [BATCH_SIZE]
# Copies s1_variants/pipeline_<tag>.py over lab/s1/pipeline.py, optionally
# overriding BATCH_SIZE (used when batch256 fails the loss guard).
set -euo pipefail
cd "$(dirname "$0")/.."
TAG="$1"
BATCH="${2:-}"
cp "s1_variants/pipeline_${TAG}.py" "lab/s1/pipeline.py"
if [ -n "$BATCH" ]; then
  sed -i "s/^BATCH_SIZE = .*/BATCH_SIZE = ${BATCH}/" lab/s1/pipeline.py
fi
echo "applied variant: ${TAG}${BATCH:+ (BATCH_SIZE=${BATCH})}"

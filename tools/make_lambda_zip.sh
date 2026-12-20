#!/usr/bin/env bash
# Build the Lambda upload zip: handler.py and planner/ must sit at the root.
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
OUT="$ROOT/winter-planner-lambda.zip"

rm -f "$OUT"
cd "$ROOT/backend"
zip -r "$OUT" handler.py planner \
  -x "*__pycache__*" -x "*.pyc" -x "*.DS_Store" > /dev/null

echo "Built $OUT"
unzip -l "$OUT" | sed -n '1,20p'
echo
echo "The listing above must show handler.py and planner/ at the top level."

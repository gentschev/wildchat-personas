#!/bin/sh
# Download the WildChat-4.8M public release (3,199,860 non-toxic conversations, 86 Parquet
# files, 15.3 GB) from Hugging Face into data/raw/wildchat-4.8m/. Resumes partial files and
# skips finished ones, so it can be rerun safely. No account or token is needed.
set -u
DEST="$(cd "$(dirname "$0")/.." && pwd)/data/raw/wildchat-4.8m"
BASE="https://huggingface.co/datasets/allenai/WildChat-4.8M/resolve/main/data"
mkdir -p "$DEST"
i=0
while [ $i -lt 86 ]; do
  f=$(printf 'train-%05d-of-00086.parquet' $i)
  if [ -f "$DEST/$f.done" ]; then i=$((i+1)); continue; fi
  n=0
  until curl -sSfL -C - --retry 5 --retry-delay 10 -o "$DEST/$f" "$BASE/$f"; do
    n=$((n+1)); [ $n -ge 5 ] && { echo "failed: $f"; exit 1; }; sleep 30
  done
  touch "$DEST/$f.done"; echo "ok $f"
  i=$((i+1))
done
echo "all 86 files downloaded"

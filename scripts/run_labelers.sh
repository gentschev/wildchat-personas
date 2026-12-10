#!/bin/bash
# Run one labeler over every batch of a labeling task, each batch in a fresh session.
# Usage: scripts/run_labelers.sh <task_dir> <claude|codex|gemini> [model] [out_name]
# Prompt = <task_dir>/instructions.md + the batch file. Output: <task_dir>/<out_name>/batch_N.jsonl
# Defaults: the large models (claude-opus-5-5, the codex config default, gemini-4-neon-high), out_name = labeler.
# Runs from an empty folder so no project files are in the labeler's view.
set -u
task=$(cd "$1" && pwd); who=$2; model=${3:-}; name=${4:-$who}
out="$task/$name"; mkdir -p "$out"
work=$(mktemp -d); cd "$work"
for b in "$task"/batch_*.txt; do
  n=$(basename "$b" .txt)
  [ -s "$out/$n.jsonl" ] && continue
  prompt=$(cat "$task/instructions.md"; printf '\n\n# Input\n\n'; cat "$b")
  case $who in
    claude) printf '%s' "$prompt" | claude -p --model "${model:-claude-opus-5-5}" > "$out/$n.jsonl" 2> "$out/$n.err" ;;
    codex)  printf '%s' "$prompt" | codex exec --skip-git-repo-check -s read-only ${model:+-m "$model"} -o "$out/$n.jsonl" - > "$out/$n.log" 2>&1 ;;
    gemini) agy --model "${model:-gemini-4-neon-high}" --sandbox --print-timeout 900s -p="$prompt" < /dev/null > "$out/$n.jsonl" 2> "$out/$n.err" ;;  # Antigravity CLI; the Gemini CLI is deprecated
  esac
  echo "$name $n: $(grep -c '"id"' "$out/$n.jsonl" 2>/dev/null) lines"
done

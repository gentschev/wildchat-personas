"""Compare labels from the short and long views (see build_view_test.py).

Usage: uv run python -I scripts/compare_view_test.py [labeler]   (default luna)
Prints, per question, how often short_b and long agree with short_a, and which answers move
between the short and long views.
"""
import collections, glob, json, os, re, sys

who = sys.argv[1] if len(sys.argv) > 1 else "luna"

def load(task):
    got = {}
    for f in glob.glob(f"labels/view_test/{task}/{who}/batch_*.jsonl"):
        for m in re.finditer(r"\{[^{}]*\}", open(f, encoding="utf-8").read()):
            try:
                r = json.loads(m.group(0))
                got[r["id"]] = r
            except (json.JSONDecodeError, KeyError):
                pass
    return got

a, b, l = load("short_a"), load("short_b"), load("long")
ids = sorted(set(a) & set(b) & set(l))
print(len(ids), "conversations labeled in all three views")
for q in ["source", "use"]:
    ab = sum(a[i][q] == b[i][q] for i in ids) / len(ids)
    al = sum(a[i][q] == l[i][q] for i in ids) / len(ids)
    print(f"{q}: short vs short again {ab:.1%}; short vs long {al:.1%}")
    moves = collections.Counter((a[i][q], l[i][q]) for i in ids if a[i][q] != l[i][q] and b[i][q] == a[i][q])
    print("   stable in the short view but changed in the long view:", dict(moves.most_common(10)))

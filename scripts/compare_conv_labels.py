"""Score conversation labelers against a large-model reference.

Usage: uv run python -I scripts/compare_conv_labels.py <task_dir> <reference labelers> [small labelers]
(labeler lists comma-separated; small defaults to haiku,luna,hydrogen; the Decisions API is scored
only if <task_dir>/decisions/labels.jsonl exists)
Reference for a conversation = the answer all reference labelers agree on (conversations where they
disagree are left out and counted). Scores the Decisions API (decisions/labels.jsonl), each small
model, the small-model majority (2 of 3; no majority = no answer), and each reference labeler, per
question: agreement with the reference, coverage, and per-answer precision and recall. Writes
<task_dir>/comparison.csv with every labeler's answers side by side.
"""
import glob, json, os, re, sys
import pandas as pd

task, ref = sys.argv[1], sys.argv[2].split(",")
SMALL = sys.argv[3].split(",") if len(sys.argv) > 3 else ["haiku", "luna", "hydrogen"]
LARGE = ["claude", "codex", "neon"]

def load_cli(name):
    rows = []
    for f in glob.glob(os.path.join(task, name, "batch_*.jsonl")):
        text = open(f, encoding="utf-8").read()
        for m in re.finditer(r"\{[^{}]*\}", text):  # tolerate several objects on one line
            try:
                rows.append(json.loads(m.group(0)))
            except json.JSONDecodeError:
                pass
    d = pd.DataFrame(rows)
    return d.drop_duplicates("id").set_index("id")[["source", "use"]] if len(d) else None

labs = {n: load_cli(n) for n in SMALL + LARGE if os.path.isdir(os.path.join(task, n))}
dec_path = os.path.join(task, "decisions", "labels.jsonl")
dec = pd.read_json(dec_path, lines=True).set_index("id") if os.path.exists(dec_path) else None
if dec is not None:
    labs["decisions"] = dec[["source", "use"]]
ids = sorted(set().union(*[set(d.index) for d in labs.values() if d is not None]))
side = pd.DataFrame(index=ids)
for n, d in labs.items():
    if d is not None:
        for q in ["source", "use"]:
            side[f"{n}_{q}"] = d[q]
for q in ["source", "use"]:
    s = side[[f"{n}_{q}" for n in SMALL if f"{n}_{q}" in side]]
    side[f"smallmaj_{q}"] = s.apply(lambda r: r.mode().iloc[0] if r.value_counts().max() >= 2 else None, axis=1)
    r = side[[f"{n}_{q}" for n in ref]]
    side[f"ref_{q}"] = r.apply(lambda x: x.iloc[0] if x.nunique(dropna=False) == 1 else None, axis=1)
if dec is not None:
    side["decisions_source_conf"] = dec["source_conf"]; side["decisions_use_conf"] = dec["use_conf"]
side.to_csv(os.path.join(task, "comparison.csv"), index_label="id")

for q in ["source", "use"]:
    has = side[f"ref_{q}"].notna()
    print(f"\n## {q}: reference ({'+'.join(ref)}) agrees on {has.sum()} of {len(side)}")
    print("   reference answers:", side.loc[has, f"ref_{q}"].value_counts().to_dict())
    for n in ["decisions", "smallmaj"] + SMALL + LARGE:
        col = f"{n}_{q}"
        if col not in side:
            continue
        sub = side[has]
        answered = sub[col].notna()
        acc = (sub.loc[answered, col] == sub.loc[answered, f"ref_{q}"]).mean()
        print(f"   {n:10s} agreement {acc:.1%} on {answered.sum()} answered")
    for n in ["decisions", "smallmaj"]:
        if f"{n}_{q}" not in side:
            continue
        sub = side[has & side[f"{n}_{q}"].notna()]
        rows = []
        for a in sorted(set(sub[f"ref_{q}"]) | set(sub[f"{n}_{q}"])):
            tp = ((sub[f"{n}_{q}"] == a) & (sub[f"ref_{q}"] == a)).sum()
            pp = (sub[f"{n}_{q}"] == a).sum(); rp = (sub[f"ref_{q}"] == a).sum()
            rows.append(f"{a} P {tp}/{pp} R {tp}/{rp}")
        print(f"   {n} per answer: " + "; ".join(rows))
    if dec is None:
        continue
    sub = side[has]
    conf = sub["decisions_" + q + "_conf"]; right = sub[f"decisions_{q}"] == sub[f"ref_{q}"]
    for lo, hi in [(0, .6), (.6, .8), (.8, .9), (.9, 1.01)]:
        k = (conf >= lo) & (conf < hi)
        if k.sum():
            print(f"   decisions confidence {lo:.1f}-{min(hi,1):.1f}: {k.sum()} items, {right[k].mean():.0%} agree")

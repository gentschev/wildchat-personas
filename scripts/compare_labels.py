"""Compare labelers on the id_type task (two questions: source and writers) and check the
template-share cut against their labels.

Usage: uv run python -I scripts/compare_labels.py labels/id_type
Reads <task>/key.csv and <task>/<labeler>/batch_*.jsonl for every labeler folder present.
Writes <task>/review.csv: every ID, each labeler's two answers and reason, and whether the
labelers agree on each question.
"""
import glob, json, os, sys
import pandas as pd

task = sys.argv[1].rstrip("/")
QS = ["source", "writers"]
key = pd.read_csv(f"{task}/key.csv")
labelers = sorted(d for d in os.listdir(task) if glob.glob(f"{task}/{d}/batch_*.jsonl"))
df = key.copy()
for who in labelers:
    rows = []
    for f in sorted(glob.glob(f"{task}/{who}/batch_*.jsonl")):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if line.startswith("{"):
                rows.append(json.loads(line))
    lab = pd.DataFrame(rows).rename(columns={"id": "label_id", "reason": f"{who}_reason",
                                             **{q: f"{who}_{q}" for q in QS}})
    missing = set(key.label_id) - set(lab.label_id)
    if missing:
        print(f"{who}: missing {sorted(missing)}")
    df = df.merge(lab.drop_duplicates("label_id"), on="label_id", how="left")

print(f"Labelers: {', '.join(labelers)}; IDs: {len(df)}")
for q in QS:
    cols = [f"{w}_{q}" for w in labelers]
    df[f"agree_{q}"] = df[cols].nunique(axis=1) == 1
    print(f"\n{q}: all agree on {df[f'agree_{q}'].sum()} of {len(df)}")
    for i, a in enumerate(labelers):
        for b in labelers[i + 1:]:
            print(f"  {a} vs {b}: {(df[f'{a}_{q}'] == df[f'{b}_{q}']).sum()}")
df["agree"] = df.agree_source & df.agree_writers
print(f"\nBoth questions, all agree: {df.agree.sum()} of {len(df)}")

for who in labelers:
    print(f"\n{who}, source/writers by template-share band:")
    print(pd.crosstab(df.band, df[f"{who}_source"] + "/" + df[f"{who}_writers"]).to_string())

agreed = df[df.agree]
if len(agreed):
    a = labelers[0]
    print("\nWhere all labelers agree on both, persona sources (OWN and ONE) by band (the cut keeps bands 1-3):")
    print(agreed.groupby("band").apply(
        lambda g: f"{((g[f'{a}_source'] == 'OWN') & (g[f'{a}_writers'] == 'ONE')).sum()} of {len(g)}").to_string())

cols = (["label_id", "band", "template_share", "msgs", "agree", "agree_source", "agree_writers"]
        + [f"{w}_{q}" for w in labelers for q in QS] + [f"{w}_reason" for w in labelers])
df[cols].to_csv(f"{task}/review.csv", index=False)
print(f"\nwrote {task}/review.csv")

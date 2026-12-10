"""Finish the version 3 pool labels: rerun Sonnet's blocked batches small, add Hydrogen as a
tie-break, and merge into one table.

Usage: uv run python -I scripts/pool_tiebreak.py sonnet-retry   # 5-conversation batches for Sonnet's blocked batches
       uv run python -I scripts/pool_tiebreak.py hydrogen       # batches of the conversations Hydrogen must label
       uv run python -I scripts/pool_tiebreak.py merge          # labels/pool_v3/labels.csv
Run label_pool.py on labels/pool_v3/sonnet_small (sonnet) after the first step and on
labels/pool_v3/tiebreak (hydrogen) after the second. Labels per labeler come from its carried
version 2 labels (conversations both views show whole) plus its version 3 runs. Each question is
decided separately: the answer two of the three models give. Where Sonnet and Luna agree, Hydrogen
is not asked, since it could not change the majority. No majority gives NO_MAJORITY.
"""
import csv, glob, json, os, re, shutil, sys
import duckdb

T = "labels/pool_v3"
QS = ["source", "use"]

def compact(ms):  # same view as scripts/build_pool_v3.py
    def cut(t):
        return t if len(t) <= 500 else t[:300] + f" [... {len(t) - 500} characters cut ...] " + t[-200:]
    shown = list(enumerate(ms, 1))
    if len(ms) > 12:
        shown = shown[:6] + [(None, f"[{len(ms) - 12} messages not shown]")] + shown[-6:]
    return "\n".join(t if i is None else f"[{i}] " + cut(t) for i, t in shown) + "\n"

def texts():
    rows = duckdb.sql(f"""SELECT k.conv_id, m.content FROM read_csv('{T}/key.csv') k
      JOIN read_parquet('data/derived/clean_messages.parquet') m USING (conversation_hash, hashed_ip)
      ORDER BY k.conv_id, m.conv_row, m.msg_index""").fetchall()
    by = {}
    for cid, t in rows:
        by.setdefault(cid, []).append(t)
    return {cid: compact(ms) for cid, ms in by.items()}

def parse(files):
    got = {}
    for f in files:
        for m in re.finditer(r"\{[^{}]*\}", open(f, encoding="utf-8").read()):
            try:
                r = json.loads(m.group(0))
            except json.JSONDecodeError:
                continue
            if str(r.get("id", "")).startswith("P") and all(q in r for q in QS):
                got.setdefault(r["id"], {q: r[q] for q in QS})
    return got

def labels(name):
    runs = [f"{T}/{name}_todo/{name}", f"{T}/sonnet_small/{name}", f"{T}/tiebreak/{name}"]
    files = [f"{T}/carried_{name}.jsonl"]
    for d in runs:
        files += sorted(glob.glob(f"{d}/batch_*.jsonl") + glob.glob(f"{d}/batch_*.jsonl.partial"))
    return parse([f for f in files if os.path.exists(f)])

def write_batches(task, ids, text, size):
    os.makedirs(f"{task}/batches", exist_ok=True)
    shutil.copy("labels/conv_use_v3/instructions.md", f"{task}/instructions.md")
    for i in range(0, len(ids), size):
        with open(f"{task}/batches/batch_{i // size + 1:04d}.txt", "w", encoding="utf-8") as f:
            for cid in ids[i:i + size]:
                f.write(f"=== {cid} ===\n{text[cid]}\n")
    print(len(ids), "conversations in", (len(ids) + size - 1) // size, "batches in", task)

step = sys.argv[1]
text = texts()
if step == "sonnet-retry":
    have = labels("sonnet")
    write_batches(f"{T}/sonnet_small", sorted(c for c in text if c not in have), text, 5)
elif step == "hydrogen":
    s, l = labels("sonnet"), labels("luna")
    ids = sorted(c for c in text if c not in s or c not in l or any(s[c][q] != l[c][q] for q in QS))
    h = labels("hydrogen")
    ids = [c for c in ids if c not in h]
    write_batches(f"{T}/tiebreak", ids, text, 25)
elif step == "merge":
    s, l, h = labels("sonnet"), labels("luna"), labels("hydrogen")
    key = {r["conv_id"]: r for r in csv.DictReader(open(f"{T}/key.csv", encoding="utf-8"))}
    counts = {q: {} for q in QS}
    with open(f"{T}/labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["conv_id", "hashed_ip", "conversation_hash"] +
                   [f"{m}_{q}" for m in ("sonnet", "luna", "hydrogen") for q in QS] + QS)
        for cid in sorted(text):
            votes = [d.get(cid, {}) for d in (s, l, h)]
            final = []
            for q in QS:
                vs = [v[q] for v in votes if q in v]
                top = max(set(vs), key=vs.count) if vs else None
                ans = top if top is not None and vs.count(top) >= 2 else "NO_MAJORITY"
                final.append(ans)
                counts[q][ans] = counts[q].get(ans, 0) + 1
            w.writerow([cid, key[cid]["hashed_ip"], key[cid]["conversation_hash"]] +
                       [v.get(q, "") for v in votes for q in QS] + final)
    print("labels per model:", {"sonnet": len(s), "luna": len(l), "hydrogen": len(h)})
    for q in QS:
        print(q, dict(sorted(counts[q].items(), key=lambda x: -x[1])))

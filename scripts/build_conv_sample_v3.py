"""Rebuild the 264-conversation check sample in the compact view (version 3).

Usage: uv run python -I scripts/build_conv_sample_v3.py
Same conversations and IDs as labels/conv_use/key.csv, shown as in the pool's version 3 run (first 6
and last 6 user messages, each cut to its first 300 and last 200 characters). Writes
labels/conv_use_v3/batch_N.txt (25 per batch) beside the version 3 instructions, for
scripts/run_labelers.sh and scripts/compare_conv_labels.py.
"""
import shutil
import duckdb

def compact(ms):  # same view as scripts/build_pool_v3.py
    def cut(t):
        return t if len(t) <= 500 else t[:300] + f" [... {len(t) - 500} characters cut ...] " + t[-200:]
    shown = list(enumerate(ms, 1))
    if len(ms) > 12:
        shown = shown[:6] + [(None, f"[{len(ms) - 12} messages not shown]")] + shown[-6:]
    return "\n".join(t if i is None else f"[{i}] " + cut(t) for i, t in shown) + "\n"

OUT = "labels/conv_use_v3"
shutil.copy("labels/conv_use/key.csv", f"{OUT}/key.csv")
c = duckdb.connect()
rows = c.sql(f"""SELECT k.conv_id, m.content FROM read_csv('{OUT}/key.csv') k
  JOIN read_parquet('data/derived/clean_messages.parquet') m USING (conversation_hash, hashed_ip)
  ORDER BY k.conv_id, m.conv_row, m.msg_index""").fetchall()
by = {}
for cid, t in rows:
    by.setdefault(cid, []).append(t)
ids = sorted(by)
for b in range(0, len(ids), 25):
    with open(f"{OUT}/batch_{b // 25 + 1}.txt", "w", encoding="utf-8") as f:
        for cid in ids[b:b + 25]:
            f.write(f"=== {cid} ===\n{compact(by[cid])}\n")
print(len(ids), "conversations in", (len(ids) + 24) // 25, "batches")

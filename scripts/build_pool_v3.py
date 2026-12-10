"""Version 3 of the pool batches: the compact view, reusing version 2 labels where the view is unchanged.

Usage: uv run python -I scripts/build_pool_v3.py
The version 2 short view (first 6 messages, 400 characters each) changed Luna's source label on
16.5% of conversations it cuts, against 4% run-to-run noise (labels/view_test, 2026-12-08), mostly
PASTED to OWN_WITH_PASTE where the person's request came after the paste. Version 3 shows the first
6 and last 6 user messages, each cut to its first 300 and last 200 characters; it matched a long
view on 93.5% (source) and 89.5% (use). Conversations the short view showed whole (at most 6
messages, none over 400 characters) look the same in both views, so their version 2 labels carry
over. For each labeler, writes labels/pool_v3/<labeler>_todo/batches/ with every conversation it
still needs (25 per batch, fewer when a batch would pass 25,000 characters) and
labels/pool_v3/carried_<labeler>.jsonl with the carried labels. The version 3 instructions differ
from version 2 only in the paragraph describing what the labeler sees.
"""
import glob, json, os, re, shutil
import duckdb

OUT = "labels/pool_v3"
LABELERS = ["sonnet", "luna", "hydrogen"]

def compact(ms):
    def cut(t):
        return t if len(t) <= 500 else t[:300] + f" [... {len(t) - 500} characters cut ...] " + t[-200:]
    shown = list(enumerate(ms, 1))
    if len(ms) > 12:
        shown = shown[:6] + [(None, f"[{len(ms) - 12} messages not shown]")] + shown[-6:]
    return "\n".join(t if i is None else f"[{i}] " + cut(t) for i, t in shown) + "\n"

def v2_labels(name):
    got = {}
    for f in glob.glob(f"labels/pool_v2/{name}/batch_*.jsonl") + glob.glob(f"labels/pool_v2/{name}/batch_*.jsonl.partial"):
        for m in re.finditer(r"\{[^{}]*\}", open(f, encoding="utf-8").read()):
            try:
                r = json.loads(m.group(0))
            except json.JSONDecodeError:
                continue
            if str(r.get("id", "")).startswith("P") and "source" in r and "use" in r:
                got.setdefault(r["id"], r)
    return got

c = duckdb.connect()
c.sql("CREATE TABLE k AS SELECT * FROM read_csv('labels/pool_v2/key.csv')")
rows = c.sql("""SELECT k.conv_id, m.content FROM k JOIN read_parquet('data/derived/clean_messages.parquet') m
  USING (conversation_hash, hashed_ip) ORDER BY k.conv_id, m.conv_row, m.msg_index""").fetchall()
by = {}
for cid, t in rows:
    by.setdefault(cid, []).append(t)
whole = {cid for cid, ms in by.items() if len(ms) <= 6 and max(len(t) for t in ms) <= 400}
os.makedirs(OUT, exist_ok=True)
shutil.copy("labels/pool_v2/key.csv", f"{OUT}/key.csv")
print(f"{len(by)} conversations; {len(whole)} shown whole by both views; {len(by) - len(whole)} cut by the short view")
for name in LABELERS:
    old = {cid: r for cid, r in v2_labels(name).items() if cid in whole}
    with open(f"{OUT}/carried_{name}.jsonl", "w", encoding="utf-8") as f:
        for cid in sorted(old):
            f.write(json.dumps({"id": cid, "source": old[cid]["source"], "use": old[cid]["use"]}) + "\n")
    todo = [cid for cid in sorted(by) if cid not in old]
    d = f"{OUT}/{name}_todo"
    os.makedirs(f"{d}/batches", exist_ok=True)
    shutil.copy("labels/conv_use_v3/instructions.md", f"{d}/instructions.md")
    n, cur, size = 0, [], 0
    def flush():
        global n, cur, size
        if cur:
            n += 1
            with open(f"{d}/batches/batch_{n:04d}.txt", "w", encoding="utf-8") as f:
                f.write("".join(cur))
        cur, size = [], 0
    for cid in todo:
        block = f"=== {cid} ===\n{compact(by[cid])}\n"
        if cur and (len(cur) >= 25 or size + len(block) > 25000):
            flush()
        cur.append(block)
        size += len(block)
    flush()
    print(f"{name}: {len(old)} labels carried over; {len(todo)} conversations to label in {n} batches")

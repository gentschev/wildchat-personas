"""Test whether the short view (6 messages, 400 characters each) changes labels on long conversations.

Usage: uv run python -I scripts/build_view_test.py
Draws 200 pool conversations at random from those the short view cuts (more than 6 user messages,
or any message over 400 characters). Writes four tasks for the same conversations, each in
batches of 10, with the version 2 instructions:
  labels/view_test/short_a  the short view, as the pool run shows it
  labels/view_test/short_b  the same short view again (measures the labeler's run-to-run noise)
  labels/view_test/long     every user message, each cut to its first 1,500 and last 500 characters
  labels/view_test/compact  the first 6 and last 6 user messages, each cut to its first 300 and
                            last 200 characters (the view used for the pool from version 3)
Run label_pool.py on each with one labeler and compare: long vs short_a, against short_b vs short_a.
"""
import os, shutil
import duckdb

OUT = "labels/view_test"
c = duckdb.connect()
c.sql("CREATE TABLE k AS SELECT * FROM read_csv('labels/pool_v2/key.csv')")
c.sql("""CREATE TABLE m AS SELECT k.conv_id, m.content, row_number() OVER (PARTITION BY k.conv_id ORDER BY m.conv_row, m.msg_index) i
  FROM k JOIN read_parquet('data/derived/clean_messages.parquet') m USING (conversation_hash, hashed_ip)""")
ids = [r[0] for r in c.sql("""SELECT conv_id FROM m GROUP BY 1 HAVING count(*) > 6 OR max(length(content)) > 400
  ORDER BY hash(conv_id || 'view-test') LIMIT 200""").fetchall()]
rows = c.sql("SELECT conv_id, content FROM m WHERE conv_id IN (SELECT unnest($ids)) ORDER BY conv_id, i",
             params={"ids": ids}).fetchall()
by = {}
for cid, t in rows:
    by.setdefault(cid, []).append(t)

def short(ms):
    out = [f"[{i}] " + t[:400] + (f" [... {len(t) - 400} more characters]" if len(t) > 400 else "")
           for i, t in enumerate(ms[:6], 1)]
    if len(ms) > 6:
        out.append(f"[{len(ms) - 6} more messages not shown]")
    return "\n".join(out) + "\n"

def long(ms):
    return "\n".join(f"[{i}] " + (t if len(t) <= 2000 else t[:1500] + f" [... {len(t) - 2000} characters cut ...] " + t[-500:])
                     for i, t in enumerate(ms, 1)) + "\n"

def compact(ms):
    def cut(t):
        return t if len(t) <= 500 else t[:300] + f" [... {len(t) - 500} characters cut ...] " + t[-200:]
    shown = list(enumerate(ms, 1))
    if len(ms) > 12:
        shown = shown[:6] + [(None, f"[{len(ms) - 12} messages not shown]")] + shown[-6:]
    return "\n".join(t if i is None else f"[{i}] " + cut(t) for i, t in shown) + "\n"

for name, view in [("short_a", short), ("short_b", short), ("long", long), ("compact", compact)]:
    d = os.path.join(OUT, name)
    os.makedirs(os.path.join(d, "batches"), exist_ok=True)
    shutil.copy("labels/conv_use_v2/instructions.md", os.path.join(d, "instructions.md"))
    order = sorted(ids)
    for b in range(0, len(order), 10):
        with open(os.path.join(d, "batches", f"batch_{b // 10 + 1:04d}.txt"), "w", encoding="utf-8") as f:
            for cid in order[b:b + 10]:
                f.write(f"=== {cid} ===\n{view(by[cid])}\n")
n6 = sum(len(by[i]) > 6 for i in ids)
print(len(ids), "conversations;", n6, "with more than 6 messages;",
      sum(len(t) for i in ids for t in by[i]), "characters in all")

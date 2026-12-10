"""Build labeling batches for every conversation of the persona pool.

Usage: uv run python -I scripts/build_pool_batches.py
Pool: US IDs with 10-199 cleaned messages, template share under 0.5, one country (2,919 IDs), as in
build_conv_sample.py. Takes every conversation of those IDs, in a hashed (effectively random) order
so that a partly finished run is still a random sample. Conversation IDs P00001...; each shows its
user messages in order (up to 6), each cut to 400 characters, exactly as in the sample. Writes
labels/pool_v2/batches/batch_NNNN.txt (25 per batch), labels/pool_v2/key.csv, and copies the
version 2 instructions to labels/pool_v2/instructions.md.
"""
import os, shutil
import duckdb

OUT = "labels/pool_v2"
os.makedirs(f"{OUT}/batches", exist_ok=True)
shutil.copy("labels/conv_use_v2/instructions.md", f"{OUT}/instructions.md")
c = duckdb.connect()
c.sql("""CREATE TABLE pool AS SELECT t.hashed_ip FROM read_parquet('data/derived/id_template_share.parquet') t
  WHERE msgs BETWEEN 10 AND 199 AND template_share < 0.5 AND hashed_ip IN (
    SELECT hashed_ip FROM read_parquet('data/derived/clean_messages.parquet')
    GROUP BY 1 HAVING count(DISTINCT country) = 1 AND any_value(country) = 'United States')""")
c.sql("""CREATE TABLE convs AS SELECT DISTINCT m.hashed_ip, m.conversation_hash
  FROM read_parquet('data/derived/clean_messages.parquet') m JOIN pool USING (hashed_ip)""")
c.sql("""CREATE TABLE key AS SELECT 'P' || lpad(CAST(row_number() OVER (ORDER BY hash(conversation_hash || 'pool')) AS VARCHAR), 5, '0') conv_id,
  hashed_ip, conversation_hash FROM convs""")
c.sql(f"COPY (SELECT * FROM key ORDER BY conv_id) TO '{OUT}/key.csv'")
msgs = c.sql("""SELECT k.conv_id, m.content FROM key k JOIN read_parquet('data/derived/clean_messages.parquet') m
  USING (conversation_hash, hashed_ip) ORDER BY k.conv_id, m.conv_row, m.msg_index""").fetchall()
by = {}
for cid, content in msgs:
    by.setdefault(cid, []).append(content)
ids = sorted(by)
for b in range(0, len(ids), 25):
    with open(f"{OUT}/batches/batch_{b // 25 + 1:04d}.txt", "w", encoding="utf-8") as f:
        for cid in ids[b:b + 25]:
            f.write(f"=== {cid} ===\n")
            ms = by[cid]
            for i, t in enumerate(ms[:6], 1):
                cut = t[:400] + (f" [... {len(t) - 400} more characters]" if len(t) > 400 else "")
                f.write(f"[{i}] {cut}\n")
            if len(ms) > 6:
                f.write(f"[{len(ms) - 6} more messages not shown]\n")
            f.write("\n")
print(c.sql("SELECT count(DISTINCT hashed_ip), count(*) FROM key").fetchall()[0], "IDs, conversations;",
      len(ids), "with messages;", (len(ids) + 24) // 25, "batches")

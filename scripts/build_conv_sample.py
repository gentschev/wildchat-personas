"""Build the conversation-level labeling sample for comparing labeling methods.

Usage: uv run python -I scripts/build_conv_sample.py
Pool: US IDs with 10-199 cleaned messages and template share under 0.5 (2,919 IDs). Draws 80 IDs
at random and 20 IDs from those with the highest share of messages whose text (digits removed,
letters only, lowercase, 30+ characters) other IDs also sent in WildChat-4.8M, a signal of pasted
quiz material; then 3 random conversations per ID (300). Each conversation shows its user messages
in order (up to 6), each cut to 400 characters. Writes labels/conv_use/batch_N.txt (25 per batch),
labels/conv_use/key.csv, and data/derived/id_shared_share.parquet (the per-ID shared share).
"""
import os
import duckdb

OUT = "labels/conv_use"
os.makedirs(OUT, exist_ok=True)
c = duckdb.connect()
norm = "trim(regexp_replace(regexp_replace(lower(content),'[0-9]+','','g'),'[^a-z]+',' ','g'))"
c.sql("""CREATE TABLE pool AS SELECT t.hashed_ip FROM read_parquet('data/derived/id_template_share.parquet') t
  WHERE msgs BETWEEN 10 AND 199 AND template_share < 0.5 AND hashed_ip IN (
    SELECT hashed_ip FROM read_parquet('data/derived/clean_messages.parquet')
    GROUP BY 1 HAVING count(DISTINCT country) = 1 AND any_value(country) = 'United States')""")
c.sql(f"""CREATE TABLE cnt AS SELECT {norm} t, count(DISTINCT hashed_ip) ids
  FROM read_parquet('data/derived/user_messages.parquet') WHERE length(content) >= 30 GROUP BY 1""")
c.sql(f"""CREATE TABLE shared AS SELECT m.hashed_ip, avg(CASE WHEN cnt.ids >= 2 THEN 1 ELSE 0 END) shared_share
  FROM read_parquet('data/derived/clean_messages.parquet') m JOIN pool USING (hashed_ip)
  LEFT JOIN cnt ON cnt.t = {norm} WHERE length(m.content) >= 30 GROUP BY 1""")
c.sql("COPY shared TO 'data/derived/id_shared_share.parquet'")
c.sql("""CREATE TABLE pick AS
  (SELECT hashed_ip, 'random' arm FROM pool ORDER BY hash(hashed_ip || 'conv-random') LIMIT 80)
  UNION ALL
  (SELECT hashed_ip, 'shared' arm FROM shared WHERE hashed_ip NOT IN
     (SELECT hashed_ip FROM pool ORDER BY hash(hashed_ip || 'conv-random') LIMIT 80)
   ORDER BY shared_share DESC, hash(hashed_ip) LIMIT 20)""")
c.sql("""CREATE TABLE convs AS SELECT * FROM (
  SELECT p.hashed_ip, p.arm, m.conversation_hash,
    row_number() OVER (PARTITION BY p.hashed_ip ORDER BY hash(m.conversation_hash || 'conv')) r
  FROM pick p JOIN (SELECT DISTINCT hashed_ip, conversation_hash FROM read_parquet('data/derived/clean_messages.parquet')) m
  USING (hashed_ip)) WHERE r <= 3""")
c.sql("""CREATE TABLE key AS SELECT 'C' || lpad(CAST(row_number() OVER (ORDER BY hash(conversation_hash || 'order')) AS VARCHAR), 3, '0') conv_id,
  hashed_ip, arm, conversation_hash FROM convs""")
c.sql(f"COPY (SELECT * FROM key ORDER BY conv_id) TO '{OUT}/key.csv'")
msgs = c.sql("""SELECT k.conv_id, m.content FROM key k JOIN read_parquet('data/derived/clean_messages.parquet') m
  USING (conversation_hash, hashed_ip) ORDER BY k.conv_id, m.conv_row, m.msg_index""").fetchall()
by = {}
for cid, content in msgs:
    by.setdefault(cid, []).append(content)
ids = sorted(by)
for b in range(0, len(ids), 25):
    with open(f"{OUT}/batch_{b // 25 + 1}.txt", "w", encoding="utf-8") as f:
        for cid in ids[b:b + 25]:
            f.write(f"=== {cid} ===\n")
            ms = by[cid]
            for i, t in enumerate(ms[:6], 1):
                cut = t[:400] + (f" [... {len(t) - 400} more characters]" if len(t) > 400 else "")
                f.write(f"[{i}] {cut}\n")
            if len(ms) > 6:
                f.write(f"[{len(ms) - 6} more messages not shown]\n")
            f.write("\n")
print(len(ids), "conversations in", (len(ids) + 24) // 25, "batches;",
      c.sql("SELECT arm, count(*) FROM key GROUP BY 1").fetchall())

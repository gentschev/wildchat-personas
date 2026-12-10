"""Build the labeling sample for checking the template-share cut on US persona candidates.

Usage: uv run python -I scripts/build_id_label_sample.py
Draws 10 US IDs with 10-199 cleaned messages from each of five template-share bands (50 IDs),
shows each with up to 15 random messages in time order, each cut to 400 characters. Labelers do
not see the template share or the band. Writes labels/id_type/batch_1.txt ... batch_5.txt (10 IDs
each, in an order fixed by a hash) and labels/id_type/key.csv (ID, short label ID, band, template share).
"""
import os
import duckdb

OUT = "labels/id_type"
os.makedirs(OUT, exist_ok=True)
c = duckdb.connect()
c.sql("""CREATE TABLE us AS
  SELECT t.hashed_ip, t.msgs, t.template_share,
    CASE WHEN template_share < 0.1 THEN '1 <0.1' WHEN template_share < 0.25 THEN '2 0.1-0.25'
         WHEN template_share < 0.5 THEN '3 0.25-0.5' WHEN template_share < 0.75 THEN '4 0.5-0.75'
         ELSE '5 0.75+' END band
  FROM read_parquet('data/derived/id_template_share.parquet') t
  WHERE msgs BETWEEN 10 AND 199 AND hashed_ip IN (
    SELECT hashed_ip FROM read_parquet('data/derived/clean_messages.parquet')
    GROUP BY 1 HAVING count(DISTINCT country) = 1 AND any_value(country) = 'United States')""")
c.sql("""CREATE TABLE pick AS
  SELECT *, 'U' || lpad(CAST(row_number() OVER (ORDER BY hash(hashed_ip || 'order')) AS VARCHAR), 2, '0') label_id FROM (
    SELECT *, row_number() OVER (PARTITION BY band ORDER BY hash(hashed_ip || 'pick')) r FROM us) WHERE r <= 10""")
c.sql(f"COPY (SELECT label_id, hashed_ip, band, template_share, msgs FROM pick ORDER BY label_id) TO '{OUT}/key.csv'")
msgs = c.sql("""
  SELECT p.label_id, coalesce(m.msg_timestamp, m.conv_timestamp) ts, m.content FROM (
    SELECT m.*, row_number() OVER (PARTITION BY m.hashed_ip ORDER BY hash(m.content || m.conv_row::VARCHAR || m.msg_index::VARCHAR)) k
    FROM read_parquet('data/derived/clean_messages.parquet') m JOIN pick USING (hashed_ip)) m
  JOIN pick p USING (hashed_ip) WHERE k <= 15 ORDER BY p.label_id, ts""").fetchall()

blocks = {}
for lid, ts, content in msgs:
    text = content.strip()
    if len(text) > 400:
        text = text[:400] + f" [... {len(text) - 400:,} more characters]"
    blocks.setdefault(lid, []).append(f"--- message ({ts:%Y-%m-%d}) ---\n{text}")
ids = sorted(blocks)
for b in range(5):
    with open(f"{OUT}/batch_{b + 1}.txt", "w", encoding="utf-8") as f:
        for lid in ids[b * 10:(b + 1) * 10]:
            f.write(f"===== ID {lid} =====\n" + "\n".join(blocks[lid]) + "\n\n")
print(c.sql("SELECT band, count(*) FROM pick GROUP BY 1 ORDER BY 1"))
print({b: os.path.getsize(f"{OUT}/batch_{b + 1}.txt") for b in range(5)})

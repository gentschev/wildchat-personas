"""Clean English user messages from WildChat-4.8M (public) into data/derived/clean_messages.parquet.

Rules, each chosen after looking at the data (counts in notes/data-log.md):
  R1 drop empty or whitespace-only messages.
  R2 drop whole conversations whose first user message pastes a fake conversation history
     (a line starting "User:", "Assistant:", "System:", "Bot:", "Human:" or "AI:").
  R3 drop messages of 30+ characters whose exact text (trimmed) was sent by 2+ different IDs:
     sampled cases are scripts, templates and shared prompts, not a person's own writing.
  R4 within one ID, keep only the first copy of an identical text (resends, regenerations).
Messages are kept only if the message itself is labeled English.
Also writes data/derived/id_template_share.parquet: per ID, the share of its kept messages whose
first 40 characters match another of its kept messages (a sign of scripted use), for a threshold
to be chosen after looking at its distribution.
"""
import duckdb

SRC = "read_parquet('data/derived/user_messages.parquet')"
c = duckdb.connect()
c.sql(f"CREATE TABLE m AS SELECT *, trim(content) AS t FROM {SRC} WHERE msg_language = 'English'")
n0 = c.sql("SELECT count(*) FROM m").fetchall()[0][0]

def step(name, sql):
    before = c.sql("SELECT count(*) FROM m").fetchall()[0][0]
    c.sql(sql)
    after = c.sql("SELECT count(*) FROM m").fetchall()[0][0]
    print(f"{name}: removed {before - after:,} messages, {after:,} remain")

print(f"English-labeled user messages: {n0:,}")
step("R1 empty", "DELETE FROM m WHERE t IS NULL OR t = ''")
step("R2 fake-history conversations", """
  DELETE FROM m WHERE conv_row IN (
    SELECT conv_row FROM read_parquet('data/derived/user_messages.parquet')
    WHERE user_turn = 1 AND regexp_matches(content, '(?m)^\\s*(User|Assistant|System|Bot|Human|AI)\\s*:'))""")
step("R3 long texts sent by 2+ IDs", """
  DELETE FROM m WHERE length(t) >= 30 AND md5(t) IN (
    SELECT md5(t) FROM m WHERE length(t) >= 30 GROUP BY 1 HAVING count(DISTINCT hashed_ip) >= 2)""")
step("R4 repeats within an ID", """
  DELETE FROM m WHERE rowid IN (
    SELECT rowid FROM (SELECT rowid, row_number() OVER (PARTITION BY hashed_ip, md5(t) ORDER BY msg_timestamp, conv_row, msg_index) k FROM m)
    WHERE k > 1)""")

c.sql("COPY (SELECT * EXCLUDE (t) FROM m) TO 'data/derived/clean_messages.parquet' (FORMAT parquet, COMPRESSION zstd)")
c.sql("""COPY (
  SELECT hashed_ip, count(*) msgs,
         avg(CASE WHEN cnt > 1 THEN 1.0 ELSE 0.0 END) template_share
  FROM (SELECT hashed_ip, count(*) OVER (PARTITION BY hashed_ip, left(t, 40)) cnt FROM m)
  GROUP BY 1) TO 'data/derived/id_template_share.parquet' (FORMAT parquet)""")
print(c.sql("""SELECT count(DISTINCT hashed_ip) ids, count(*) msgs FROM m"""))

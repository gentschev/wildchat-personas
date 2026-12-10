"""Look at WildChat-4.8M (public) rows that share a conversation_hash with another row.

Usage: uv run python -I scripts/check_hash_duplicates.py
Reports how many hashes repeat, whether the copies share ID, model, timestamp and turn count,
and prints a few examples, so we can decide whether they are true duplicates.
"""
import duckdb

SRC = "read_parquet('data/raw/wildchat-4.8m/*.parquet')"
c = duckdb.connect()
c.sql(f"""CREATE TABLE h AS
  SELECT conversation_hash, count(*) n, count(DISTINCT hashed_ip) ips, count(DISTINCT model) models,
         count(DISTINCT "timestamp") ts, count(DISTINCT turn) turns,
         count(DISTINCT md5(conversation[1].content)) first_msgs,
         count(DISTINCT language) langs
  FROM {SRC} GROUP BY 1 HAVING count(*) > 1""")
print("Hashes that appear on more than one row:")
print(c.sql("""SELECT count(*) hashes, sum(n) rows, sum(n) - count(*) extra_rows, max(n) max_copies,
  sum((ips = 1)::int) same_id, sum((models = 1)::int) same_model, sum((ts = 1)::int) same_timestamp,
  sum((turns = 1)::int) same_turns, sum((first_msgs = 1)::int) same_first_msg, sum((langs = 1)::int) same_lang
  FROM h"""))
print("Copies per hash:")
print(c.sql("SELECT n copies, count(*) hashes FROM h GROUP BY 1 ORDER BY 1 LIMIT 10"))
print("Examples:")
print(c.sql(f"""
  WITH pick AS (SELECT conversation_hash FROM h ORDER BY hash(conversation_hash) LIMIT 6)
  SELECT left(s.conversation_hash, 10) hash, left(hashed_ip, 10) ip, model, "timestamp", turn, language,
         left(replace(conversation[1].content, chr(10), ' '), 60) first_msg
  FROM {SRC} s JOIN pick USING (conversation_hash) ORDER BY 1, 4""").fetchdf().to_string())

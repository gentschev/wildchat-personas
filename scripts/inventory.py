"""Inventory WildChat-4.8M (public): schema, counts, missing values, nested utterance fields."""
import duckdb, sys
SRC = "data/raw/wildchat-4.8m/*.parquet"
c = duckdb.connect()
print(c.sql(f"DESCRIBE SELECT * FROM read_parquet('{SRC}')"))
print(c.sql(f"""SELECT count(*) rows, count(DISTINCT conversation_hash) uniq_hash,
  count(*) FILTER (WHERE hashed_ip IS NULL) null_ip, count(*) FILTER (WHERE country IS NULL) null_country,
  count(*) FILTER (WHERE language IS NULL) null_lang, count(*) FILTER (WHERE toxic) toxic_true,
  count(*) FILTER (WHERE redacted) redacted_true, min(turn) min_turn, max(turn) max_turn
  FROM read_parquet('{SRC}')"""))
print(c.sql(f"SELECT model, count(*) n FROM read_parquet('{SRC}') GROUP BY 1 ORDER BY 2 DESC"))

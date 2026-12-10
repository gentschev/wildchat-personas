"""Exploration of data/derived/user_messages.parquet: order, lengths, duplicates, raw samples."""
import duckdb

T = "read_parquet('data/derived/user_messages.parquet')"
c = duckdb.connect()
c.sql(f"CREATE VIEW m AS SELECT *, length(content) AS nchar FROM {T}")

print("User messages at even positions (should be 0 if roles alternate starting with user):")
print(c.sql("SELECT count(*) FILTER (WHERE msg_index % 2 = 0) even_pos, count(*) total FROM m"))

print("Length in characters, English-labeled conversations:")
print(c.sql("""SELECT quantile_cont(nchar, [0.01,0.1,0.25,0.5,0.75,0.9,0.99,0.999]) q, max(nchar) mx
               FROM m WHERE conv_language='English'"""))
print(c.sql("""SELECT CASE WHEN nchar<20 THEN 'a <20' WHEN nchar<100 THEN 'b 20-99' WHEN nchar<500 THEN 'c 100-499'
               WHEN nchar<2000 THEN 'd 500-1999' WHEN nchar<10000 THEN 'e 2k-10k' ELSE 'f 10k+' END band,
               count(*) n FROM m WHERE conv_language='English' GROUP BY 1 ORDER BY 1"""))

print("Exact duplicate message texts (English conversations):")
print(c.sql("""SELECT count(*) msgs, count(DISTINCT content) distinct_texts,
               count(*) - count(DISTINCT content) repeats FROM m WHERE conv_language='English'"""))
print("Most repeated texts, with how many IDs sent each:")
print(c.sql("""SELECT left(replace(content, chr(10), ' '), 110) text, count(*) n, count(DISTINCT hashed_ip) ids
               FROM m WHERE conv_language='English' GROUP BY content ORDER BY n DESC LIMIT 25"""))

print("Fake conversation history in first turns:")
print(c.sql("""SELECT count(*) FILTER (WHERE user_turn=1 AND regexp_matches(content, '(?m)^(User|Assistant|System|Bot|Human|AI):')) fake_hist,
               count(*) FILTER (WHERE user_turn=1) first_turns FROM m WHERE conv_language='English'"""))

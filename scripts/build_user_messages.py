"""Extract user messages from WildChat-4.8M (public) into data/derived/user_messages.parquet.

One row per user message, for conversations or messages labeled English. Keeps the metadata
needed for personas, cleaning and splits. No filtering beyond language happens here; cleaning
is a separate, documented step.
"""
import duckdb

SRC = "data/raw/wildchat-4.8m/*.parquet"
OUT = "data/derived/user_messages.parquet"

c = duckdb.connect()
c.sql("SET preserve_insertion_order=false")
c.sql(f"""
COPY (
  WITH conv AS (
    SELECT row_number() OVER () AS conv_row, conversation_hash, model, language AS conv_language,
           turn AS conv_turns, hashed_ip, country, state, "header"."accept-language" AS accept_language,
           "timestamp" AS conv_timestamp, conversation
    FROM read_parquet('{SRC}')
  ),
  msgs AS (
    SELECT conv_row, conversation_hash, model, conv_language, conv_turns, hashed_ip, country, state,
           accept_language, conv_timestamp,
           unnest(conversation) AS m, generate_subscripts(conversation, 1) AS msg_index
    FROM conv
  )
  SELECT conv_row, conversation_hash, model, conv_language, conv_turns, hashed_ip, country, state,
         accept_language, conv_timestamp, msg_index,
         (msg_index + 1) // 2 AS user_turn,
         m.content AS content, m."language" AS msg_language, m.toxic AS msg_toxic,
         m.redacted AS msg_redacted, m."timestamp" AS msg_timestamp, m.turn_identifier
  FROM msgs
  WHERE m."role" = 'user' AND (conv_language = 'English' OR m."language" = 'English')
) TO '{OUT}' (FORMAT parquet, COMPRESSION zstd)
""")
print(c.sql(f"""SELECT count(*) msgs, count(DISTINCT conv_row) convs, count(DISTINCT hashed_ip) ids,
  count(*) FILTER (WHERE msg_language='English') msg_english, count(*) FILTER (WHERE conv_language='English') conv_english,
  count(*) FILTER (WHERE content IS NULL OR trim(content)='') empty
  FROM read_parquet('{OUT}')"""))

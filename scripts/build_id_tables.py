"""Per-ID tables from the merged conversation labels, style numbers, and the consistency test.

Usage: uv run python -I scripts/build_id_tables.py
Reads labels/pool_v3/labels.csv. Writes labels/pool_v3/id_summary.csv, one row per ID:
  conversations; counts by source and by use; own_share = share of conversations labeled OWN or
  OWN_WITH_PASTE; use shares among conversations with a clear use (WORK, STUDY, JOB_SEARCH,
  PERSONAL); and style numbers measured on the messages of the ID's OWN conversations only (pasted
  material would swamp them): own_messages, median characters, share starting lowercase, share
  ending with . ? or !, share containing a question mark. Persona sources are set per use (Greg,
  2026-12-09, after scripts/work_personal_formality.py showed word choice differs between work and
  personal writing): for each use, own_msgs_<use> and own_convs_<use> count the messages and
  conversations of the ID's OWN conversations with that use, and persona_<use> is true when there are
  at least 10 messages across at least 2 conversations. An ID can be a source for several uses.
  There is no MIXED label; the spread of an ID's conversations across uses is in the share columns.
Prints the distributions, the persona-source counts, and the consistency test: for IDs with at least 10 own messages, split each ID's OWN conversations
at random into two halves (so messages of one conversation stay together), describe each half by the four style numbers (length on a log scale,
standardized), and check how often an ID's first half is nearest to its own second half among all
IDs' second halves. Chance is 1 in the number of IDs. Repeated over 20 random splits.
"""
import numpy as np
import pandas as pd
import duckdb

T = "labels/pool_v3"
CLEAR = ["WORK", "STUDY", "JOB_SEARCH", "PERSONAL"]
lab = pd.read_csv(f"{T}/labels.csv")

g = lab.groupby("hashed_ip")
ids = pd.DataFrame({"conversations": g.size()})
for q, vals in [("source", ["OWN", "OWN_WITH_PASTE", "PASTED", "TEMPLATE", "UNCLEAR", "NO_MAJORITY"]),
                ("use", CLEAR + ["UNCLEAR", "NO_MAJORITY"])]:
    ct = pd.crosstab(lab["hashed_ip"], lab[q])
    for v in vals:
        ids[f"{q}_{v.lower()}"] = ct[v] if v in ct else 0
ids["own_share"] = (ids["source_own"] + ids["source_own_with_paste"]) / ids["conversations"]
ids["clear_use"] = ids[[f"use_{v.lower()}" for v in CLEAR]].sum(axis=1)
for v in CLEAR:
    ids[f"share_{v.lower()}"] = (ids[f"use_{v.lower()}"] / ids["clear_use"]).where(ids["clear_use"] > 0)

# Style numbers on messages of OWN conversations.
own = lab.loc[lab["source"] == "OWN", ["conv_id", "hashed_ip", "conversation_hash"]]
duckdb.register("own", own)
own = lab.loc[lab["source"] == "OWN", ["conv_id", "hashed_ip", "conversation_hash", "use"]]
duckdb.register("own", own)
msgs = duckdb.sql("""SELECT o.hashed_ip, o.conversation_hash, o.use, m.content FROM own o
  JOIN read_parquet('data/derived/clean_messages.parquet') m USING (conversation_hash, hashed_ip)""").df()
t = msgs["content"].str.strip()
msgs["chars"] = t.str.len()
msgs["lower_start"] = t.str.match(r"^[a-z]").astype(float)
msgs["end_punct"] = t.str.contains(r"[.?!]$").astype(float)
msgs["question"] = t.str.contains(r"\?").astype(float)
msgs = msgs[msgs["chars"] > 0]
st = msgs.groupby("hashed_ip").agg(own_messages=("chars", "size"), median_chars=("chars", "median"),
                                   lower_start=("lower_start", "mean"), end_punct=("end_punct", "mean"),
                                   question=("question", "mean"))
ids = ids.join(st, how="left")
ids["own_messages"] = ids["own_messages"].fillna(0).astype(int)
MIN_MSGS, MIN_CONVS = 10, 2
pu = msgs.groupby(["hashed_ip", "use"]).agg(n=("chars", "size"), cv=("conversation_hash", "nunique"))
for v in CLEAR:
    x = pu.xs(v, level="use") if v in pu.index.get_level_values("use") else pu.iloc[0:0]
    ids[f"own_msgs_{v.lower()}"] = x["n"].reindex(ids.index).fillna(0).astype(int)
    ids[f"own_convs_{v.lower()}"] = x["cv"].reindex(ids.index).fillna(0).astype(int)
    ids[f"persona_{v.lower()}"] = (ids[f"own_msgs_{v.lower()}"] >= MIN_MSGS) & (ids[f"own_convs_{v.lower()}"] >= MIN_CONVS)
ids.reset_index().to_csv(f"{T}/id_summary.csv", index=False)

print(f"{len(ids)} IDs, {len(lab)} conversations")
print("source:", lab["source"].value_counts().to_dict())
print("use:", lab["use"].value_counts().to_dict())
print("\nown_share by band (IDs):")
print(pd.cut(ids["own_share"], [-.01, .25, .5, .75, .9, 1.0]).value_counts().sort_index().to_string())
print("\nown messages per ID:")
print(pd.cut(ids["own_messages"], [-1, 0, 4, 9, 24, 49, 1000]).value_counts().sort_index().to_string())
print("\nconversations with a clear use per ID:")
print(pd.cut(ids["clear_use"], [-1, 0, 2, 4, 9, 1000]).value_counts().sort_index().to_string())
c = ids[ids["clear_use"] >= 5]
top = c[[f"share_{v.lower()}" for v in CLEAR]].max(axis=1)
print(f"\nIDs with 5+ clear-use conversations: {len(c)}; largest single use covers:")
print(pd.cut(top, [0, .5, .7, .9, .999, 1.0]).value_counts().sort_index().to_string())
src = ids[[f"persona_{v.lower()}" for v in CLEAR]]
print(f"\nPersona sources ({MIN_MSGS}+ own messages in {MIN_CONVS}+ conversations of the use):",
      {v: int(ids[f"persona_{v.lower()}"].sum()) for v in CLEAR},
      f"| IDs that are a source for any use: {int(src.any(axis=1).sum())}, for two or more: {int((src.sum(axis=1) >= 2).sum())}")

# Consistency test.
rng = np.random.default_rng(0)
el = msgs[msgs["hashed_ip"].isin(st.index[st["own_messages"] >= 10])].copy()
el["log_chars"] = np.log1p(el["chars"])
feats = ["log_chars", "lower_start", "end_punct", "question"]
hits, ranks = [], []
for rep in range(20):
    # Split by conversation, so the test compares a person's conversations, not one conversation's messages.
    convs = el["conversation_hash"].unique()
    side = dict(zip(convs, rng.random(len(convs)) < 0.5))
    el["half"] = el["conversation_hash"].map(side)
    a = el[el["half"]].groupby("hashed_ip")[feats].mean()
    b = el[~el["half"]].groupby("hashed_ip")[feats].mean()
    both = a.index.intersection(b.index)
    a, b = a.loc[both], b.loc[both]
    mu, sd = pd.concat([a, b]).mean(), pd.concat([a, b]).std()
    A, B = ((a - mu) / sd).to_numpy(), ((b - mu) / sd).to_numpy()
    d = ((A[:, None, :] - B[None, :, :]) ** 2).sum(-1)
    own_d = np.diag(d)
    rank = (d < own_d[:, None]).sum(1)  # how many other IDs' halves are nearer than its own
    hits.append((rank == 0).mean())
    ranks.append(np.median(rank / (len(both) - 1)))
print(f"\nConsistency test (split by conversation): {len(both)} IDs with 10+ own messages and own conversations in both halves; style numbers {feats}")
print(f"  own other half is the nearest: {np.mean(hits):.1%} (chance {1 / len(both):.2%}), over 20 splits")
print(f"  median share of other IDs nearer than its own other half: {np.mean(ranks):.1%} (chance 50%)")

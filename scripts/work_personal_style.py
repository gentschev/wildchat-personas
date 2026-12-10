"""Does a user's style stay the same between work and personal conversations?

Usage: uv run python -I scripts/work_personal_style.py
Uses messages of OWN conversations only (own writing, no pasted material), labeled WORK or
PERSONAL in labels/pool_v3/labels.csv, and the four style numbers of build_id_tables.py (log
length, starts lowercase, ends with . ? or !, contains a question mark).

1. Shift: for users with at least 3 own messages in each use, the per-user difference (work minus
   personal) in each style number, its median, how many users shift each way, a sign test, and the
   size of the shift relative to how much users differ from each other.
2. Matching: for users with at least 3 own work messages and at least 2 personal conversations
   (6+ messages), split the personal conversations at random into halves P1 and P2. Query with the
   work profile and, separately, with P1, and find where the user's own P2 ranks among all users'
   P2 (percent of other users nearer; 50% is chance). If work writing were as close to personal
   writing as personal writing is to itself, the two would match. 50 random splits.
"""
import numpy as np
import pandas as pd
import duckdb
from scipy.stats import binomtest

lab = pd.read_csv("labels/pool_v3/labels.csv")
own = lab[(lab.source == "OWN") & lab.use.isin(["WORK", "PERSONAL"])][["hashed_ip", "conversation_hash", "use"]]
duckdb.register("own", own)
m = duckdb.sql("""SELECT o.hashed_ip, o.conversation_hash, o.use, m.content FROM own o
  JOIN read_parquet('data/derived/clean_messages.parquet') m USING (conversation_hash, hashed_ip)""").df()
t = m["content"].str.strip()
m = m[t.str.len() > 0].copy()
t = m["content"].str.strip()
m["log_chars"] = np.log1p(t.str.len())
m["lower_start"] = t.str.match(r"^[a-z]").astype(float)
m["end_punct"] = t.str.contains(r"[.?!]$").astype(float)
m["question"] = t.str.contains(r"\?").astype(float)
F = ["log_chars", "lower_start", "end_punct", "question"]

# 1. Shift.
n = m.groupby(["hashed_ip", "use"]).size().unstack(fill_value=0)
both = n.index[(n.get("WORK", 0) >= 3) & (n.get("PERSONAL", 0) >= 3)]
prof = m[m.hashed_ip.isin(both)].groupby(["hashed_ip", "use"])[F].mean()
w, p = prof.xs("WORK", level="use"), prof.xs("PERSONAL", level="use")
diff = (w - p).loc[both]
between_sd = pd.concat([w, p]).std()
print(f"1. Shift, {len(both)} users with 3+ own messages in both uses (work minus personal):")
for f in F:
    d = diff[f]
    up, down = (d > 0).sum(), (d < 0).sum()
    pv = binomtest(int(up), int(up + down)).pvalue if up + down else float("nan")
    extra = f" (work about {np.expm1(d.median() + np.log1p(1)) / 1 - 1:+.0%} longer at the median)" if f == "log_chars" else ""
    print(f"   {f:12s} median {d.median():+.3f}; higher at work for {up}, lower for {down} (sign test p={pv:.3f}); "
          f"median |shift| = {d.abs().median() / between_sd[f]:.2f} of the between-user SD{extra if f != 'log_chars' else ''}")
print(f"   log_chars median shift {diff['log_chars'].median():+.3f} = work messages {np.exp(diff['log_chars'].median()) - 1:+.0%} longer for the median user")

# 2. Matching.
rng = np.random.default_rng(0)
pc = m[m.use == "PERSONAL"].groupby("hashed_ip").agg(convs=("conversation_hash", "nunique"), msgs=("content", "size"))
wn = m[m.use == "WORK"].groupby("hashed_ip").size()
elig = pc.index[(pc.convs >= 2) & (pc.msgs >= 6)].intersection(wn.index[wn >= 3])
W = m[(m.use == "WORK") & m.hashed_ip.isin(elig)].groupby("hashed_ip")[F].mean()
pm = m[(m.use == "PERSONAL") & m.hashed_ip.isin(elig)].copy()
cross, within = [], []
for rep in range(50):
    convs = pm["conversation_hash"].unique()
    side = dict(zip(convs, rng.random(len(convs)) < 0.5))
    pm["half"] = pm["conversation_hash"].map(side)
    P1 = pm[pm.half].groupby("hashed_ip")[F].mean()
    P2 = pm[~pm.half].groupby("hashed_ip")[F].mean()
    ids = W.index.intersection(P1.index).intersection(P2.index)
    if len(ids) < 10:
        continue
    allv = pd.concat([W.loc[ids], P1.loc[ids], P2.loc[ids]])
    mu, sd = allv.mean(), allv.std()
    z = lambda x: ((x.loc[ids] - mu) / sd).to_numpy()
    Wz, P1z, P2z = z(W), z(P1), z(P2)
    for Q, out in [(Wz, cross), (P1z, within)]:
        d = ((Q[:, None, :] - P2z[None, :, :]) ** 2).sum(-1)
        out.append(np.median((d < np.diag(d)[:, None]).sum(1) / (len(ids) - 1)))
print(f"\n2. Matching, {len(ids)} users per split (3+ own work messages; 2+ personal conversations, 6+ messages):")
print(f"   share of other users nearer to the user's own personal half, median user, mean over {len(cross)} splits:")
print(f"   querying with the user's WORK writing:            {np.mean(cross):.1%}")
print(f"   querying with the user's OTHER PERSONAL writing:  {np.mean(within):.1%}   (chance 50%)")

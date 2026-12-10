"""Formality and word choice: do users write differently in work and personal conversations?

Usage: uv run --with scipy python -I scripts/work_personal_formality.py
Same messages as scripts/work_personal_style.py (OWN conversations labeled WORK or PERSONAL).

1. Formality markers, share of a user's messages with each: a greeting at the start (hi, hello,
   hey, dear, good morning/afternoon/evening); please; thanks or thank you; a contraction (don't,
   I'm, it's ...); casual spelling (u, ur, pls, plz, thx, lol, gonna, wanna, ok, okay, ya, yeah);
   lowercase "i" as a word; a bare command start (the first word is write, make, create, give,
   generate, list, tell, explain, draft, provide, rewrite, summarize, translate, describe, suggest).
   Per-user shift work minus personal, for users with 3+ own messages in each, with a sign test.
2. Word choice: each piece of writing described by the relative frequencies of 60 common function
   words (the, and, to, of, I, you, my, can, please ...), a standard style measure that topic
   affects little. Same matching test as work_personal_style.py: where does the user's own
   personal half rank when the query is their work writing, against their other personal half?
   Cosine distance. 50 random splits.
"""
import re
import numpy as np
import pandas as pd
import duckdb
from scipy.stats import binomtest

lab = pd.read_csv("labels/pool_v3/labels.csv")
own = lab[(lab.source == "OWN") & lab.use.isin(["WORK", "PERSONAL"])][["hashed_ip", "conversation_hash", "use"]]
duckdb.register("own", own)
m = duckdb.sql("""SELECT o.hashed_ip, o.conversation_hash, o.use, m.content FROM own o
  JOIN read_parquet('data/derived/clean_messages.parquet') m USING (conversation_hash, hashed_ip)""").df()
m["t"] = m["content"].str.strip()
m = m[m.t.str.len() > 0].copy()
low = m.t.str.lower()
MARK = {
    "greeting": low.str.match(r"^(hi|hello|hey|dear|good (morning|afternoon|evening))\b"),
    "please": low.str.contains(r"\bplease\b"),
    "thanks": low.str.contains(r"\b(thanks|thank you|thx|ty)\b"),
    "contraction": low.str.contains(r"\b\w+'(t|m|s|re|ve|ll|d)\b|\b\w+’(t|m|s|re|ve|ll|d)\b"),
    "casual": low.str.contains(r"\b(u|ur|pls|plz|thx|lol|gonna|wanna|ok|okay|ya|yeah|yea)\b"),
    "lower_i": m.t.str.contains(r"(^|\s)i(\s|'|’|$)"),
    "command_start": low.str.match(r"^(write|make|create|give|generate|list|tell|explain|draft|provide|"
                                    r"rewrite|summarize|summarise|translate|describe|suggest)\b"),
}
for k, v in MARK.items():
    m[k] = v.astype(float)

n = m.groupby(["hashed_ip", "use"]).size().unstack(fill_value=0)
both = n.index[(n.WORK >= 3) & (n.PERSONAL >= 3)]
prof = m[m.hashed_ip.isin(both)].groupby(["hashed_ip", "use"])[list(MARK)].mean()
w, p = prof.xs("WORK", level="use").loc[both], prof.xs("PERSONAL", level="use").loc[both]
print(f"1. Formality markers, {len(both)} users with 3+ own messages in both uses")
print(f"   {'marker':14s} {'work':>6s} {'personal':>9s}   higher at work / lower   sign test")
for k in MARK:
    d = w[k] - p[k]
    up, down = int((d > 0).sum()), int((d < 0).sum())
    pv = binomtest(up, up + down).pvalue if up + down else float("nan")
    print(f"   {k:14s} {w[k].mean():6.1%} {p[k].mean():9.1%}   {up:3d} / {down:3d}            p={pv:.3f}")

FW = ("the a an and or but if so to of in on for with at by from about as into than then that this these "
      "those it its is are was be been have has had do does did not no i me my we our you your he she they "
      "them can could would should will just also very what how why which who please").split()
idx = {w_: i for i, w_ in enumerate(FW)}

def vec(texts):
    v = np.zeros(len(FW))
    tot = 0
    for t in texts:
        toks = re.findall(r"[a-z']+", t.lower())
        tot += len(toks)
        for x in toks:
            if x in idx:
                v[idx[x]] += 1
    return v / max(tot, 1)

rng = np.random.default_rng(0)
pc = m[m.use == "PERSONAL"].groupby("hashed_ip").agg(convs=("conversation_hash", "nunique"), msgs=("t", "size"))
wn = m[m.use == "WORK"].groupby("hashed_ip").size()
elig = sorted(pc.index[(pc.convs >= 2) & (pc.msgs >= 6)].intersection(wn.index[wn >= 3]))
W = np.array([vec(m[(m.use == "WORK") & (m.hashed_ip == h)].t) for h in elig])
pm = m[(m.use == "PERSONAL") & m.hashed_ip.isin(elig)].copy()

def cos_rank(Q, P):
    Qn = Q / (np.linalg.norm(Q, axis=1, keepdims=True) + 1e-12)
    Pn = P / (np.linalg.norm(P, axis=1, keepdims=True) + 1e-12)
    d = 1 - Qn @ Pn.T
    return np.median((d < np.diag(d)[:, None]).sum(1) / (len(P) - 1))

cross, within = [], []
for rep in range(50):
    convs = pm.conversation_hash.unique()
    side = dict(zip(convs, rng.random(len(convs)) < 0.5))
    pm["half"] = pm.conversation_hash.map(side)
    keep = [i for i, h in enumerate(elig) if pm[(pm.hashed_ip == h) & pm.half].shape[0] and pm[(pm.hashed_ip == h) & ~pm.half].shape[0]]
    hs = [elig[i] for i in keep]
    P1 = np.array([vec(pm[(pm.hashed_ip == h) & pm.half].t) for h in hs])
    P2 = np.array([vec(pm[(pm.hashed_ip == h) & ~pm.half].t) for h in hs])
    cross.append(cos_rank(W[keep], P2))
    within.append(cos_rank(P1, P2))
print(f"\n2. Word choice (60 function words), about {len(hs)} users per split; share of other users nearer to")
print(f"   the user's own personal half, median user, mean over {len(cross)} splits (chance 50%):")
print(f"   query = the user's WORK writing:            {np.mean(cross):.1%}")
print(f"   query = the user's OTHER PERSONAL writing:  {np.mean(within):.1%}")

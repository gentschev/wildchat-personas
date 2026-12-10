"""Build the public wildchat-personas repository from an allowlist.

Usage: uv run python -I scripts/build_public_repo.py [out_dir]   (default ~/wildchat-personas)
Copies only the files named below, builds the release tables, and writes README, LICENSE,
pyproject.toml and .gitignore. Everything in out_dir except .git is replaced on each run.

Never released: message text (WildChat-4.8M holds it; the keys join back), the models' one-line
reasons (they paraphrase users' messages and can repeat personal details), model-written persona
descriptions, the Petri and end-to-end material, the review app, notes, and keys. The last step
checks the output for free-text columns and for known secrets and local paths, and fails if found.
"""
import os, re, shutil, sys
import pandas as pd

OUT = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/wildchat-personas")
SCRIPTS = ["download_wildchat.sh", "inventory.py", "build_user_messages.py", "explore_user_messages.py",
           "check_hash_duplicates.py", "clean.py", "build_id_label_sample.py", "run_labelers.sh",
           "compare_labels.py", "build_conv_sample.py", "label_decisions.py", "compare_conv_labels.py",
           "build_pool_batches.py", "build_view_test.py", "compare_view_test.py", "build_pool_v3.py",
           "build_conv_sample_v3.py", "label_pool.py", "pool_tiebreak.py", "build_id_tables.py",
           "work_personal_style.py", "work_personal_formality.py", "build_public_repo.py"]
INSTRUCTIONS = {"labels/id_type/instructions.md": "labels/id_type/instructions.md",
                "labels/conv_use/instructions.md": "labels/conv_use/instructions.md",
                "labels/conv_use_v2/instructions.md": "labels/conv_use_v2/instructions.md",
                "labels/conv_use_v3/instructions.md": "labels/conv_use_v3/instructions.md"}
LABEL = re.compile(r"^[A-Z_]+$")

os.makedirs(OUT, exist_ok=True)
for name in os.listdir(OUT):
    if name != ".git":
        p = os.path.join(OUT, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)

def put(src, dst):
    os.makedirs(os.path.dirname(os.path.join(OUT, dst)) or OUT, exist_ok=True)
    shutil.copy(src, os.path.join(OUT, dst))

for s in SCRIPTS:
    put(f"scripts/{s}", f"scripts/{s}")
for src, dst in INSTRUCTIONS.items():
    put(src, dst)

rel = os.path.join(OUT, "release")
os.makedirs(rel, exist_ok=True)

# 1. ID-level check of the template-share cut: 50 IDs, three large models, no reasons.
r = pd.read_csv("labels/id_type/review.csv")
k = pd.read_csv("labels/id_type/key.csv")[["label_id", "hashed_ip"]]
cols = ["label_id", "band", "template_share", "msgs"] + [f"{m}_{q}" for m in ("claude", "codex", "gemini")
                                                          for q in ("source", "writers")]
r[cols].merge(k, on="label_id").rename(columns=lambda c: c.replace("claude_", "opus_").replace("codex_", "astra_")
                                         .replace("gemini_", "carbon_")) \
    .to_csv(os.path.join(rel, "id_check_labels.csv"), index=False)

# 2. The 264-conversation check sample: every labeler, all three versions. Unprefixed columns are
# version 3 (the pool's view and instructions); v2_ and v1_ are the earlier rounds in the short view.
key = pd.read_csv("labels/conv_use/key.csv")
vs = []
for tag, d in [("", "conv_use_v3"), ("v2_", "conv_use_v2"), ("v1_", "conv_use")]:
    v = pd.read_csv(f"labels/{d}/comparison.csv").rename(columns={"id": "conv_id"})
    vs.append(v.rename(columns={c: tag + c for c in v.columns if c != "conv_id"}))
names = {"claude": "opus", "codex": "astra", "smallmaj": "small_majority", "ref": "reference"}
out = key.merge(vs[0], on="conv_id").merge(vs[1], on="conv_id").merge(vs[2], on="conv_id")
out.columns = [re.sub(r"^(v\d_)?([a-z]+)_", lambda m: (m.group(1) or "") + names.get(m.group(2), m.group(2)) + "_", c)
               if c not in ("conv_id", "hashed_ip", "conversation_hash") else c for c in out.columns]
out.to_csv(os.path.join(rel, "check_sample_labels.csv"), index=False)

# 3. The full pool, when the run is merged.
for src, dst in [("labels/pool_v3/labels.csv", "pool_conversation_labels.csv"),
                 ("labels/pool_v3/id_summary.csv", "pool_id_summary.csv")]:
    if os.path.exists(src):
        shutil.copy(src, os.path.join(rel, dst))
    else:
        print("not yet built:", src)

# README from the findings, LICENSE, project files.
readme = open("notes/wildchat-4.8m-cleaning-findings.md", encoding="utf-8").read()
readme = readme.replace("Code and labels: [github.com/gentschev/wildchat-personas](https://github.com/gentschev/wildchat-personas).",
                        "This repository holds the code and labels.")
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write(readme)
open(os.path.join(OUT, "LICENSE"), "w").write("""MIT License

Copyright (c) 2026 Greg Gentschev

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

The files in release/ are licensed under the Open Data Commons Attribution
License (ODC-BY) v1.0, matching WildChat-4.8M: https://opendatacommons.org/licenses/by/1-0/
""")
open(os.path.join(OUT, "pyproject.toml"), "w").write("""[project]
name = "wildchat-personas"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["duckdb", "pyarrow", "pandas", "requests", "numpy", "scipy"]
""")
open(os.path.join(OUT, ".gitignore"), "w").write("data/\nlabels/**/batch_*\nlabels/**/*.jsonl\n.venv/\n__pycache__/\n.env\n.DS_Store\n")

# Checks: no free text in the release tables, no secrets or local paths anywhere.
bad = []
for f in os.listdir(rel):
    d = pd.read_csv(os.path.join(rel, f), dtype=str)
    for c in d.columns:
        vals = d[c].dropna()
        if c in ("hashed_ip", "conversation_hash", "conv_id", "label_id", "band", "arm"):
            continue
        if not vals.map(lambda v: bool(LABEL.match(v)) or v in ("True", "False") or bool(re.match(r"^[\d.eE+-]+$", v))).all():
            bad.append(f"{f}:{c} has free text")
for root, _, files in os.walk(OUT):
    if ".git" in root.split(os.sep):
        continue
    for f in files:
        t = open(os.path.join(root, f), encoding="utf-8", errors="ignore").read()
        # Patterns are split so this file does not match itself.
        pats = ["/Us" + "ers/", "home-" + "education", "AI" + "za", "sk-" + "ant-"]
        if root == rel:
            pats.append("reason")
        for pat in pats:
            if pat in t:
                bad.append(f"{os.path.relpath(os.path.join(root, f), OUT)} contains {pat}")
if bad:
    sys.exit("REFUSING: " + "; ".join(bad))
n = sum(len(fs) for r_, _, fs in os.walk(OUT) if ".git" not in r_.split(os.sep))
print(f"built {OUT}: {n} files")

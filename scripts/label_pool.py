"""Label the full pool with the small-model trio through the command-line tools.

Usage: python3 scripts/label_pool.py [task_dir] [workers per model] [models]
Defaults: labels/pool_v2, 2, sonnet,luna,hydrogen. Runs Claude Sonnet 5.5 (claude -p), GPT-6 Luna
(codex exec) and Gemini 4 Hydrogen (agy) side by side, each with its own small pool of workers.
The full pool runs Sonnet and Luna; Hydrogen then labels only the conversations where they disagree
or one has no answer, which gives the same result as a three-way majority at a fraction of
Hydrogen's quota. A batch counts as done when its output holds an answer for every conversation;
done batches are skipped, so the run can be stopped and restarted. A batch that failed every
attempt before (a .partial file holding what came back, or an empty .failed marker) is not
retried. Failed batches are retried up to 3 times with a growing pause; a subscription usage-limit
message instead waits 20 minutes and retries without counting as an attempt. The
CLIs run from an empty temporary folder so they cannot read the repo. Progress goes to
<task_dir>/progress.log, one line per batch.
"""
import glob, os, re, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

task = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "labels/pool_v2")
workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2
only = sys.argv[3].split(",") if len(sys.argv) > 3 else ["sonnet", "luna", "hydrogen"]
instr = open(os.path.join(task, "instructions.md"), encoding="utf-8").read()
batches = sorted(glob.glob(os.path.join(task, "batches", "batch_*.txt")))
cwd = tempfile.mkdtemp()
lock = threading.Lock()
MODELS = {
    "sonnet": lambda p, out: subprocess.run(["claude", "-p", "--model", "claude-sonnet-5-5"], input=p,
                                            capture_output=True, text=True, cwd=cwd, timeout=900).stdout,
    "luna": lambda p, out: (subprocess.run(["codex", "exec", "--skip-git-repo-check", "-s", "read-only", "-m",
                                            "gpt-6-luna", "-o", out, "-"], input=p, capture_output=True,
                                           text=True, cwd=cwd, timeout=900), open(out, encoding="utf-8").read()
                            if os.path.exists(out) else "")[1],
    # agy reports a quota error on stderr, so return both streams (labels are parsed by id).
    "hydrogen": lambda p, out: (lambda r: r.stdout + "\n" + r.stderr)(subprocess.run(
        ["agy", "--model", "gemini-4-hydrogen-medium", "--sandbox", "--print-timeout", "900s", f"-p={p}"],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, cwd=cwd, timeout=960)),
}

def ids_in(text):
    return set(re.findall(r'"id"\s*:\s*"(P\d+)"', text))

LIMIT = re.compile(r"hit your .{0,40}limit|usage limit|quota", re.I)

def log(msg):
    with lock, open(os.path.join(task, "progress.log"), "a") as f:
        f.write(time.strftime("%H:%M:%S ") + msg + "\n")

def one(name, b):
    n = os.path.basename(b)[:-4]
    want = set(re.findall(r"^=== (P\d+) ===", open(b, encoding="utf-8").read(), re.M))
    out = os.path.join(task, name, n + ".jsonl")
    if os.path.exists(out) and want <= ids_in(open(out, encoding="utf-8").read()):
        return
    if os.path.exists(out + ".partial") or os.path.exists(out + ".failed"):
        return
    prompt = instr + "\n\n# Input\n\n" + open(b, encoding="utf-8").read()
    attempt = 0
    while attempt < 3:
        attempt += 1
        tmp = out + ".tmp"
        try:
            text = MODELS[name](prompt, tmp)
        except Exception as e:
            text = ""
            log(f"{name} {n} attempt {attempt} error {type(e).__name__}")
        got = ids_in(text) & want
        if len(got) == len(want):
            open(out, "w", encoding="utf-8").write(text)
            log(f"{name} {n} ok")
            return
        if not got and LIMIT.search(text[:600]):
            # A subscription usage limit: wait for it to reset; this does not count as an attempt.
            log(f"{name} {n} usage limit, waiting 20 minutes: {text[:120].strip()}")
            attempt -= 1
            time.sleep(1200)
            continue
        log(f"{name} {n} attempt {attempt}: {len(got)}/{len(want)}")
        time.sleep(30 * attempt)
    open(out + (".partial" if text else ".failed"), "w", encoding="utf-8").write(text)
    log(f"{name} {n} FAILED")

def run(name):
    os.makedirs(os.path.join(task, name), exist_ok=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda b: one(name, b), batches))
    log(f"{name} finished")

log(f"start: {len(batches)} batches, {workers} workers per model")
threads = [threading.Thread(target=run, args=(m,)) for m in only]
for t in threads:
    t.start()
for t in threads:
    t.join()
log("all finished")

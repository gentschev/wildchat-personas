"""Label conversations with Google's Decisions API (gemini-decision-1), same questions as the CLI labelers.

Usage: GEMINI_API_KEY=... uv run --with requests python -I scripts/label_decisions.py <task_dir>
Reads <task_dir>/batch_*.txt (blocks starting "=== <id> ==="), sends each conversation as shared
input with two choice questions (source, use), writes <task_dir>/decisions/labels.jsonl with the
top choice, per-option probabilities and confidence. Requests the API refuses (safety filters) are
written with an "error" field. Already-labeled IDs are skipped, so the script can be rerun.
"""
import glob, json, os, re, sys, time
import requests

task = sys.argv[1]
out_dir = os.path.join(task, "decisions")
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "labels.jsonl")
done = set()
if os.path.exists(out_path):
    done = {json.loads(l)["id"] for l in open(out_path, encoding="utf-8")}

PREAMBLE = ("These are the messages one person sent to a chatbot (ChatGPT, 2023-2025) in one conversation, "
            "in order; the chatbot's replies are not shown. Long messages are cut off.\n\n")
QUESTIONS = {
    "source": {"type": "choice", "instructions": "Whose words are these messages?", "criteria": {
        "OWN": "The person's own writing: questions, requests, follow-ups, chat.",
        "OWN_WITH_PASTE": "The person writes their own request or comments around material they pasted in (an essay, email, code, document, question).",
        "PASTED": "Mostly copied material with little or none of the person's own writing: homework or quiz questions, articles, documents, code, product lists. Short questions worded like a textbook, worksheet or test count as pasted.",
        "TEMPLATE": "A prompt template or machine-generated prompt with slots filled in, such as a long fixed instruction block for an image generator.",
        "UNCLEAR": "Too little to tell, or too hard to tell."}},
    "use": {"type": "choice", "instructions": "What is this conversation for? Judge the purpose, not the subject; a coding question can be work, study or a hobby.", "criteria": {
        "WORK": "Tasks for a paid job or the person's own business: work emails and reports, marketing copy, code or analysis for an employer or client, replies to customers, a teacher's lesson plans. Freelance work and side businesses count.",
        "STUDY": "Coursework for a class or credential: homework, essays, exam preparation, course material. Quiz or test-style questions (multiple choice, short answer, fill in the blank, numbered problems) count even when no class is mentioned.",
        "JOB_SEARCH": "Looking for a job: resumes, cover letters, applications, interview practice, salary negotiation, choosing between offers.",
        "PERSONAL": "Everything else done for oneself: hobbies, games, role-play, creative writing for fun, health, relationships, shopping, travel, cooking, personal finances, general curiosity, learning outside any course.",
        "UNCLEAR": "The messages do not show what they are for, or it is too hard to tell which use it is."}},
}
key = os.environ["GEMINI_API_KEY"]
url = "https://generativelanguage.googleapis.com/v1beta/decisions"

convs = []
for f in sorted(glob.glob(os.path.join(task, "batch_*.txt")), key=lambda p: int(re.search(r"(\d+)", os.path.basename(p)).group(1))):
    for block in open(f, encoding="utf-8").read().split("=== ")[1:]:
        cid, body = block.split(" ===\n", 1)
        convs.append((cid.strip(), body.strip()))

with open(out_path, "a", encoding="utf-8") as out:
    for cid, body in convs:
        if cid in done:
            continue
        payload = {"model": "gemini-decision-1", "input": PREAMBLE + body, "questions": QUESTIONS}
        for attempt in range(4):
            try:
                r = requests.post(url, headers={"x-goog-api-key": key}, json=payload, timeout=60)
                if r.status_code == 429 or r.status_code >= 500:
                    time.sleep(5 * (attempt + 1)); continue
                j = r.json(); break
            except requests.RequestException:
                time.sleep(5 * (attempt + 1))
        else:
            j = {"error": {"message": "no response after retries"}}
        if "answers" in j:
            row = {"id": cid}
            for q, a in j["answers"].items():
                row[q] = a.get("choice"); row[q + "_conf"] = a.get("confidence"); row[q + "_probs"] = a.get("probabilities")
            row["input_tokens"] = j.get("usage", {}).get("total_input_tokens")
        else:
            row = {"id": cid, "error": j.get("error")}
        out.write(json.dumps(row) + "\n"); out.flush()
print("done:", sum(1 for _ in open(out_path, encoding="utf-8")), "rows")

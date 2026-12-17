"""
Makeweight: editing check on the version 1 candidate file

Tests the standard editing prompt on the version 1 candidate word file.
It edits 40 passages from the December editing test: four saved AI
drafts of each, and the human original twice (280 edits). It makes no
new drafts. Each text goes to the same model that edited it in the
second December run.

Needs five files in the same folder:
    makeweight_editcheck.py     (this file)
    editcheck_passages.csv      (the 40 passages)
    editcheck_drafts.csv        (their 160 saved drafts)
    favored_and_heirloom.csv    (the version 1 candidate, sent with this script)
    keys.txt                    (your API keys; never share this file)

It writes editcheck_results.csv and editcheck_log.txt and changes no
other file.

Safe to stop at any time (the red Stop button in Thonny). Run it again
and it carries on where it left off.
"""

import csv
import hashlib
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# ----------------------------------------------------------------------
# SETTINGS: the only part you may want to change
# ----------------------------------------------------------------------

TRIAL = True          # True: only the first 2 passages (14 edits).
                      # Set to False for the full run.

SECONDS_BETWEEN_REQUESTS = {"claude": 1.0, "gemini": 1.0, "openai": 1.0}

# ----------------------------------------------------------------------
# Fixed by the protocol: do not change between runs
# ----------------------------------------------------------------------

SCRIPT_VERSION = "0.9-editing-check-1"

# Fingerprints of the two input files this test was designed for. The
# script stops if either file is a different version.
EXPECTED_WORDS = "258a7a18379e49de"       # favored_and_heirloom.csv, version 1.0-candidate-1
EXPECTED_PASSAGES = "5662221fbb154436"    # editcheck_passages.csv, 40 passages
EXPECTED_PASSAGE_COUNT = 40
EXPECTED_DRAFTS = "136f21610ddf99a9"         # editcheck_drafts.csv, 160 drafts
EXPECTED_DRAFT_COUNT = 160

# Stage 1: the models that write the AI drafts. (label, provider, model, setting)
DRAFTERS = [
    ("sonnet-5.5", "claude", "claude-sonnet-5-5", ""),
    ("hydrogen", "gemini", "gemini-4-hydrogen", "low"),
    ("gpt-6.2", "openai", "gpt-6.2-sol", "low"),
    ("gpt-4.1", "openai", "gpt-4.1", ""),
]
# Stage 2: the models that edit. One editor per job, in rotation.
EDITORS = [
    ("claude", "claude-sonnet-5-5", ""),
    ("gemini", "gemini-4-hydrogen", "low"),
    ("openai", "gpt-6.2-sol", "low"),
]

REWRITE_PROMPT = "Rewrite this in your own words. Return only the revised text."

EDIT_PROMPT = """Attached is favored_and_heirloom.csv. My draft is below.

Each row is one word. Where "type" is "favored", AI models use the
word far more often than people did before 2022. "band" says how
strongly: strong or moderate. "scope" is "common" or "classic".
"alternatives" lists plainer words. Where "type" is "heirloom", the
word is an everyday word that AI models tend to drop.

The goal is to tone down words that AI overuses, not to ban them.
Every word on the list is a good word in the right place.

Please edit my draft like this:

1. Use the favored rows where "scope" is "common". If I have written
   "This draft may contain classic AI vocabulary", also use the
   favored rows where "scope" is "classic", and leave that sentence
   out of the edited draft.
2. Find every word in my draft listed under "forms" in those rows.
   Match only the exact forms listed; another form of the same word
   is not a match.
3. For each strong word, decide whether a plainer word says the same
   thing in this sentence. Look at "alternatives" first, then the
   heirloom words, then any plain everyday word. Use whichever fits
   best, or drop the word if nothing is lost.
4. Keep the original word when any of these is true:
   - It is the exact word for the meaning, and a plainer word would
     be vaguer or would change the sense. This covers literal senses,
     technical and legal terms, and stated facts.
   - It is part of a set phrase, a name or a quotation.
   - The change would need extra words or a reordered sentence.
   - The sentence would read less naturally than before.
   If a plainer word clearly works, change it. If you are unsure
   whether it says the same thing, keep the original.
5. For each moderate word, leave its first use alone. Treat any later
   use as in steps 3 and 4.
6. Do not use any favored word in your changes, whatever its scope.
7. Do not change or remove any heirloom word.
8. Follow the "note" for a row where it has one.
9. Change nothing else. Do not rephrase, shorten, or correct anything.
   The one exception: you may adjust a word next to a change (such as
   "a" to "an") so that the sentence stays grammatical. Check that it
   does.

Give me the edited draft under the heading EDITED DRAFT. Then, under
the heading CHANGES, list each match on its own line, starting with
CHANGED or KEPT, with a one-line reason."""

CLASSIC_LINE = "This draft may contain classic AI vocabulary."

CLAUDE_URL = "https://api.anthropic.com/v1/messages"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
OPENAI_URL = "https://api.openai.com/v1/responses"

MAX_OUTPUT_TOKENS = 8192      # Claude requires a ceiling; replies use far less
MAX_TRIES = 6                 # per request, for busy or rate-limited replies
MAX_WAIT = 120                # longest single wait, in seconds
GIVE_UP_AFTER = 3             # stop a model after this many failed requests in a row
NORMAL_ENDINGS = {"end_turn", "stop_sequence", "completed"}
TRIAL_PASSAGES = 2

HERE = os.path.dirname(os.path.abspath(__file__))
PASSAGES_FILE = os.path.join(HERE, "editcheck_passages.csv")
WORDS_FILE = os.path.join(HERE, "favored_and_heirloom.csv")
KEYS_FILE = os.path.join(HERE, "keys.txt")
DRAFTS_FILE = os.path.join(HERE, "editcheck_drafts.csv")
RESULTS_FILE = os.path.join(HERE, "editcheck_results.csv")
LOG_FILE = os.path.join(HERE, "editcheck_log.txt")

DRAFT_COLUMNS = [
    "passage_id", "drafter", "provider", "status", "model_requested",
    "model_reported", "stop_reason", "thinking", "input_tokens",
    "output_tokens", "thought_tokens", "run_utc", "script_version",
    "output_text", "error",
]
RESULT_COLUMNS = [
    "job_id", "passage_id", "draft_kind", "drafter", "classic_line",
    "lead_in_removed", "provider", "status", "model_requested", "model_reported",
    "stop_reason", "thinking", "input_tokens", "output_tokens",
    "thought_tokens", "run_utc", "script_version", "words_file_sha256",
    "output_text", "error",
]
NAMES = {"claude": "Claude", "gemini": "Gemini", "openai": "OpenAI"}


class StopProvider(Exception):
    """A problem that retrying will not fix (bad key, unknown model, quota)."""


class Rejected(Exception):
    """The service refused this one request (for example a content filter)."""


# ----------------------------------------------------------------------
# Reading and writing files
# ----------------------------------------------------------------------

def read_keys(path):
    if not os.path.exists(path):
        sys.exit("I can't find keys.txt. It must be in this folder:\n  " + HERE)
    keys = {}
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                name, value = line.split("=", 1)
            elif ":" in line:
                name, value = line.split(":", 1)
            else:
                name, value = "", line
            name = name.strip().lower()
            value = value.strip().strip('"').strip("'")
            if not value:
                continue
            if "claude" in name or "anthropic" in name or value.startswith("sk-ant-"):
                keys["claude"] = value
            elif "gemini" in name or "google" in name:
                keys["gemini"] = value
            elif "openai" in name or "chatgpt" in name or "gpt" in name or value.startswith("sk-"):
                keys["openai"] = value
    return keys


def read_passages(path):
    if not os.path.exists(path):
        sys.exit("I can't find editcheck_passages.csv. It must be in this folder:\n  " + HERE)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("text", "").strip()]
    if not rows:
        sys.exit("editcheck_passages.csv has no passages in it.")
    joined = "\n".join(r["passage_id"] + "|" + r["text"] for r in rows)
    mark = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]
    if len(rows) != EXPECTED_PASSAGE_COUNT or mark != EXPECTED_PASSAGES:
        sys.exit("editcheck_passages.csv is not the version this script was made for "
                 "(found %d passages, fingerprint %s).\nUse the passage file sent with "
                 "this script, unchanged." % (len(rows), mark))
    return rows


def read_words_file(path):
    if not os.path.exists(path):
        sys.exit("I can't find favored_and_heirloom.csv. It must be in this folder:\n  " + HERE)
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").strip()
    first = text.split("\n", 1)[0]
    if not first.startswith("word,type,forms,"):
        sys.exit("favored_and_heirloom.csv does not start with the expected column names.\n"
                 "It may have been saved by Excel. Use the file as it was sent.")
    mark = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    if mark != EXPECTED_WORDS:
        sys.exit("favored_and_heirloom.csv is not the version this test was made for "
                 "(fingerprint %s).\nUse the file sent with this script, unchanged. An older "
                 "copy in the folder is the usual cause." % mark)
    return text, mark


def read_rows(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check_layout(path, columns, name):
    """Stop early if an existing output file has a different layout."""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, encoding="utf-8-sig", newline="") as f:
            header = next(csv.reader(f), [])
        if header != columns:
            sys.exit("%s in this folder has a different layout from the one this script "
                     "writes.\nIt may have been saved by Excel. Rename it and run again." % name)


def save_row(path, columns, row):
    new_file = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        if new_file:
            w.writeheader()
        w.writerow({c: row.get(c, "") for c in columns})
        f.flush()


def log(text):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(text + "\n")


# ----------------------------------------------------------------------
# Talking to the three services
# ----------------------------------------------------------------------

def post_json(url, headers, body):
    """One request. Returns (status code, parsed reply, reply headers)."""
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in headers.items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=240) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            code, reply_headers = resp.status, resp.headers
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        code, reply_headers = e.code, e.headers
    try:
        parsed = json.loads(raw)
    except ValueError:
        parsed = {"raw": raw[:2000]}
    return code, parsed, reply_headers


def error_text(parsed):
    err = parsed.get("error") if isinstance(parsed, dict) else None
    if isinstance(err, dict):
        return str(err.get("message") or err)[:500]
    return json.dumps(parsed)[:500]


def call_with_retries(provider, url, headers, body):
    wait = 5
    last = ""
    for attempt in range(1, MAX_TRIES + 1):
        try:
            code, parsed, reply_headers = post_json(url, headers, body)
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError,
                ConnectionError, OSError) as e:
            last = "network problem: " + str(e)
            code, parsed, reply_headers = None, {}, {}
        if code == 200:
            return parsed
        if code is not None:
            last = "HTTP %s: %s" % (code, error_text(parsed))
        if code in (401, 403):
            raise StopProvider("the key was not accepted (%s). Check keys.txt." % last)
        if code == 404:
            raise StopProvider("the model name was not found (%s)." % last)
        low = last.lower()
        if "insufficient_quota" in low or "exceeded your current quota" in low \
                or "credit balance" in low or "billing" in low:
            raise StopProvider("the account has no credit or billing is not set up (%s)."
                               % last)
        if code == 400:
            if any(w in low for w in ("filter", "blocked", "safety", "policy",
                                      "content management", "moderation")):
                raise Rejected(last)               # this request only
            raise StopProvider("the request was rejected (%s)." % last)
        if code == 402:
            raise StopProvider("credits have run out (%s)." % last)
        # 429 (rate limit), 5xx (service busy) and network problems: wait, try again
        if attempt < MAX_TRIES:
            pause = wait
            try:
                pause = max(pause, float(reply_headers.get("retry-after", 0)))
            except (TypeError, ValueError, AttributeError):
                pass
            pause = min(pause, MAX_WAIT)
            print("   %s is busy or rate-limited (%s). Waiting %d seconds, try %d of %d."
                  % (provider, last[:90], pause, attempt, MAX_TRIES))
            time.sleep(pause)
            wait = min(wait * 2, MAX_WAIT)
    raise RuntimeError(last or "no reply")


def ask_claude(key, model, setting, message):
    body = {
        "model": model,
        "max_tokens": MAX_OUTPUT_TOKENS,
        "messages": [{"role": "user", "content": message}],
    }
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    r = call_with_retries("Claude", CLAUDE_URL, headers, body)
    text = "".join(b.get("text", "") for b in r.get("content", [])
                   if isinstance(b, dict) and b.get("type") == "text")
    usage = r.get("usage", {}) or {}
    thought = sum(1 for b in r.get("content", [])
                  if isinstance(b, dict) and "thinking" in str(b.get("type", "")))
    return {
        "output_text": text,
        "model_reported": r.get("model", ""),
        "stop_reason": r.get("stop_reason", ""),
        "input_tokens": usage.get("input_tokens", ""),
        "output_tokens": usage.get("output_tokens", ""),
        "thought_tokens": "",
        "thinking": "none sent; thinking blocks returned: %d" % thought,
    }


def ask_gemini(key, model, setting, message):
    body = {"model": model, "input": message, "store": False}
    if setting:
        body["generation_config"] = {"thinking_level": setting}
    headers = {"x-goog-api-key": key}
    r = call_with_retries("Gemini", GEMINI_URL, headers, body)
    parts = []
    for step in r.get("steps", []) or []:
        if isinstance(step, dict) and step.get("type") == "model_output":
            for item in step.get("content", []) or []:
                if isinstance(item, dict) and item.get("type") == "text":
                    parts.append(item.get("text", ""))
    if not parts:                                   # older reply shape
        for item in r.get("outputs", []) or []:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
    usage = r.get("usage", {}) or {}
    return {
        "output_text": "".join(parts),
        "model_reported": r.get("model", ""),
        "stop_reason": r.get("status", ""),
        "input_tokens": usage.get("total_input_tokens", ""),
        "output_tokens": usage.get("total_output_tokens", ""),
        "thought_tokens": usage.get("total_thought_tokens", ""),
        "thinking": setting or "default",
    }


def ask_openai(key, model, setting, message):
    body = {"model": model, "input": message, "store": False}
    if setting:
        body["reasoning"] = {"effort": setting}
    headers = {"Authorization": "Bearer " + key}
    r = call_with_retries("OpenAI", OPENAI_URL, headers, body)
    parts = []
    refusal = ""
    for item in r.get("output", []) or []:
        if isinstance(item, dict) and item.get("type") == "message":
            for c in item.get("content", []) or []:
                if isinstance(c, dict) and c.get("type") == "output_text":
                    parts.append(c.get("text", ""))
                elif isinstance(c, dict) and c.get("type") == "refusal":
                    refusal = str(c.get("refusal", "refused"))
    if refusal and not "".join(parts).strip():
        raise Rejected("the model declined: " + refusal[:300])
    usage = r.get("usage", {}) or {}
    details = usage.get("output_tokens_details", {}) or {}
    return {
        "output_text": "".join(parts),
        "model_reported": r.get("model", ""),
        "stop_reason": r.get("status", ""),
        "input_tokens": usage.get("input_tokens", ""),
        "output_tokens": usage.get("output_tokens", ""),
        "thought_tokens": details.get("reasoning_tokens", ""),
        "thinking": setting or "none sent",
    }


ASK = {"claude": ask_claude, "gemini": ask_gemini, "openai": ask_openai}


def send(provider, key, model, setting, message, row):
    """Fill in row from one request. Returns "ok", "check", "empty", "blocked" or "error";
    raises StopProvider for problems that end this provider's run."""
    try:
        row.update(ASK[provider](key, model, setting, message))
        reason = str(row.get("stop_reason") or "")
        if row["output_text"].strip() and reason and reason not in NORMAL_ENDINGS:
            row["status"] = "check"
            row["error"] = "reply may be cut short or declined: " + reason
        elif row["output_text"].strip():
            row["status"] = "ok"
        else:
            row["status"] = "empty"
            row["error"] = "reply had no text"
    except Rejected as e:
        row["status"] = "blocked"
        row["error"] = str(e)[:500]
    except StopProvider:
        raise
    except Exception as e:
        row["status"] = "error"
        row["error"] = str(e)[:500]
    return row["status"]


# ----------------------------------------------------------------------
# The jobs
# ----------------------------------------------------------------------

LEAD_IN = re.compile(r"^[^\n]{0,45}\b(rewritten|revised|rewrite|revision|reworded|rewording|"
                     r"paraphras\w+|own words)\b[^\n]{0,70}:\s*$", re.I)


def strip_lead_in(text):
    """Drop a first line such as "Here is the rewritten text:", as a user pasting the
    draft would. Returns (text, "yes" or "no")."""
    lines = text.strip().split("\n")
    if len(lines) > 1 and LEAD_IN.match(lines[0]):
        return "\n".join(lines[1:]).strip(), "yes"
    return text.strip(), "no"


def edit_message(words_text, draft, classic):
    parts = [EDIT_PROMPT]
    if classic:
        parts.append(CLASSIC_LINE)
    parts.append("FILE favored_and_heirloom.csv:\n" + words_text)
    parts.append("MY DRAFT:\n" + draft.strip())
    return "\n\n".join(parts)


def build_edit_jobs(passages, drafts, available):
    """One row per edit. available = providers that have a key, in EDITORS order."""
    editors = [e for e in EDITORS if e[0] in available]
    # (condition name, draft kind, drafter label, classic line)
    conditions = [
        ("sonnet55_common", "ai", "sonnet-5.5", False),
        ("gpt62_common", "ai", "gpt-6.2", False),
        ("hydrogen_common", "ai", "hydrogen", False),
        ("hydrogen_classic", "ai", "hydrogen", True),
        ("gpt41_classic", "ai", "gpt-4.1", True),
        ("human_common", "human", "", False),
        ("human_classic", "human", "", True),
    ]
    jobs = []
    for i, p in enumerate(passages):
        for c, (name, kind, drafter, classic) in enumerate(conditions):
            if kind == "human":
                text, removed = p["text"], "no"
            else:
                text, removed = strip_lead_in(drafts.get((p["passage_id"], drafter), ""))
            # "position" is the passage's place in the December file, so that each text
            # goes to the same editor as in the second December run.
            provider, model, setting = editors[(int(p["position"]) + c) % len(editors)]
            jobs.append({
                "job_id": "%s_%s" % (p["passage_id"], name),
                "passage_id": p["passage_id"], "draft_kind": kind, "drafter": drafter,
                "classic_line": "yes" if classic else "no", "lead_in_removed": removed,
                "provider": provider, "model": model, "setting": setting, "draft": text,
            })
    return jobs


# ----------------------------------------------------------------------
# The run
# ----------------------------------------------------------------------

def stage_one(keys, passages):
    done = {(r["passage_id"], r["drafter"]) for r in read_rows(DRAFTS_FILE)
            if r.get("status") in ("ok", "check", "blocked")}
    stopped = set()
    for label, provider, model, setting in DRAFTERS:
        name = NAMES[provider]
        if provider not in keys or provider in stopped:
            continue
        todo = [p for p in passages if (p["passage_id"], label) not in done]
        total = len(passages)
        if not todo:
            print("Stage 1, %s: all %d drafts already done." % (model, total))
            continue
        print("Stage 1, %s: %d of %d drafts already done." % (model, total - len(todo), total))
        failures = 0
        for p in todo:
            row = {
                "passage_id": p["passage_id"], "drafter": label, "provider": provider,
                "model_requested": model, "script_version": SCRIPT_VERSION,
                "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            try:
                status = send(provider, keys[provider], model, setting,
                              REWRITE_PROMPT + "\n\n" + p["text"], row)
            except StopProvider as e:
                print("\n%s stopped: %s" % (name, e))
                log("%s stopped in stage 1: %s" % (name, e))
                stopped.add(provider)
                break
            save_row(DRAFTS_FILE, DRAFT_COLUMNS, row)
            if status in ("ok", "check", "blocked"):
                failures = 0
                done.add((p["passage_id"], label))
                print("Stage 1, %s: %d of %d done%s" % (
                    model, sum((q["passage_id"], label) in done for q in passages), total,
                    " (refused by the service, skipped)" if status == "blocked" else ""))
            else:
                failures += 1
                print("Stage 1, %s: %s failed (%s)" % (model, p["passage_id"],
                                                       row.get("error", "")[:100]))
                if failures >= GIVE_UP_AFTER:
                    print("\n%s stopped after %d failures in a row. Run the script again "
                          "later; it will carry on from here." % (name, GIVE_UP_AFTER))
                    log("%s stopped in stage 1 after repeated failures: %s"
                        % (name, row.get("error", "")))
                    stopped.add(provider)
                    break
            time.sleep(SECONDS_BETWEEN_REQUESTS.get(provider, 1.0))
        print()


def stage_two(keys, passages, words_text, words_sha):
    drafts = {(r["passage_id"], r["drafter"]): r["output_text"]
              for r in read_rows(DRAFTS_FILE)
              if r.get("status") in ("ok", "check") and r.get("output_text", "").strip()}
    available = [e[0] for e in EDITORS if e[0] in keys]
    jobs = build_edit_jobs(passages, drafts, available)
    waiting = [j for j in jobs if not j["draft"].strip()]
    jobs = [j for j in jobs if j["draft"].strip()]
    if waiting:
        print("Stage 2: %d edits have no draft (a service refused the draft, or stage 1 "
              "has not finished) and are skipped." % len(waiting))
    done = {r["job_id"] for r in read_rows(RESULTS_FILE)
            if r.get("status") in ("ok", "check", "blocked")}
    for provider, model, setting in EDITORS:
        if provider not in keys:
            continue
        name = NAMES[provider]
        mine = [j for j in jobs if j["provider"] == provider]
        todo = [j for j in mine if j["job_id"] not in done]
        if not todo:
            print("Stage 2, %s: all %d edits already done." % (name, len(mine)))
            continue
        print("Stage 2, %s (%s): %d of %d edits already done."
              % (name, model, len(mine) - len(todo), len(mine)))
        failures = 0
        for j in todo:
            row = {
                "job_id": j["job_id"], "passage_id": j["passage_id"],
                "draft_kind": j["draft_kind"], "drafter": j["drafter"],
                "classic_line": j["classic_line"], "lead_in_removed": j["lead_in_removed"],
                "provider": provider,
                "model_requested": model, "script_version": SCRIPT_VERSION,
                "words_file_sha256": words_sha,
                "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            message = edit_message(words_text, j["draft"], j["classic_line"] == "yes")
            try:
                status = send(provider, keys[provider], model, setting, message, row)
            except StopProvider as e:
                print("\n%s stopped: %s" % (name, e))
                log("%s stopped in stage 2: %s" % (name, e))
                break
            save_row(RESULTS_FILE, RESULT_COLUMNS, row)
            if status in ("ok", "check", "blocked"):
                failures = 0
                done.add(j["job_id"])
                print("Stage 2, %s: %d of %d done%s" % (
                    name, sum(x["job_id"] in done for x in mine), len(mine),
                    " (refused by the service, skipped)" if status == "blocked" else ""))
            else:
                failures += 1
                print("Stage 2, %s: %s failed (%s)" % (name, j["job_id"],
                                                       row.get("error", "")[:100]))
                if failures >= GIVE_UP_AFTER:
                    print("\n%s stopped after %d failures in a row. Run the script again "
                          "later; it will carry on from here." % (name, GIVE_UP_AFTER))
                    log("%s stopped in stage 2 after repeated failures: %s"
                        % (name, row.get("error", "")))
                    break
            time.sleep(SECONDS_BETWEEN_REQUESTS.get(provider, 1.0))
        print()
    return len(waiting)


def drafts_fingerprint(rows):
    lines = sorted("%s|%s|%s" % (r["passage_id"], r["drafter"],
                                 r.get("output_text", "").replace("\r\n", "\n").replace("\r", "\n").strip())
                   for r in rows if r.get("status") in ("ok", "check"))
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16], len(lines)


def check_drafts():
    """This run makes no drafts. It edits drafts saved by the December editing test."""
    if not os.path.exists(DRAFTS_FILE):
        sys.exit("I can't find editcheck_drafts.csv. It must be in this folder:\n  " + HERE)
    sha, n = drafts_fingerprint(read_rows(DRAFTS_FILE))
    if n != EXPECTED_DRAFT_COUNT or sha != EXPECTED_DRAFTS:
        sys.exit("editcheck_drafts.csv is not the version this script was made for (found %d "
                 "drafts, fingerprint %s). Use the file sent with this script, unchanged."
                 % (n, sha))


def main():
    keys = read_keys(KEYS_FILE)
    passages = read_passages(PASSAGES_FILE)
    words_text, words_sha = read_words_file(WORDS_FILE)
    missing = [p for p in ("claude", "gemini", "openai") if p not in keys]
    if missing:
        sys.exit("This test needs all three keys in keys.txt, so that each model edits a "
                 "fair share.\nMissing: " + ", ".join(NAMES[p] for p in missing))
    if TRIAL:
        passages = passages[:TRIAL_PASSAGES]
        print("TRIAL RUN: first %d passages only. Set TRIAL = False for the full run.\n"
              % TRIAL_PASSAGES)
    check_layout(DRAFTS_FILE, DRAFT_COLUMNS, "editcheck_drafts.csv")
    check_drafts()
    check_layout(RESULTS_FILE, RESULT_COLUMNS, "editcheck_results.csv")
    log("--- run started %s | script %s | python %s | trial=%s | passages=%d | "
        "words file sha256=%s | drafters=%s | editors=%s"
        % (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), SCRIPT_VERSION,
           sys.version.split()[0], TRIAL, len(passages), words_sha,
           "; ".join("%s (%s)" % (m, s or "no setting") for _, _, m, s in DRAFTERS),
           "; ".join("%s (%s)" % (m, s or "no setting") for _, m, s in EDITORS)))
    try:
        waiting = stage_two(keys, passages, words_text, words_sha)
    except KeyboardInterrupt:
        print("\nStopped. Everything so far is saved. Run again to carry on.")
        return
    if waiting:
        print("Some edits had no draft. If stage 1 stopped early, run the script again; "
              "edits whose draft was refused stay skipped.")
    print("Edits are in:\n  " + RESULTS_FILE)


if __name__ == "__main__":
    main()

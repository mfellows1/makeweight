"""
Makeweight: noise check for the top-up run

Rewrites the 50 repeated December passages in topup_passages.csv two
more times on each of the four models, with the same prompt and
settings as the top-up run. Comparing these fresh rewrites with each
other shows how much a model varies from one run to the next, which is
the yardstick for judging whether it has changed since December.

400 requests in all. Writes topup_noise_results.csv and
topup_noise_log.txt, and leaves topup_results.csv untouched.

Needs three files in the same folder:
    makeweight_noise.py    (this file)
    topup_passages.csv     (the same file as the top-up run)
    keys.txt               (your API keys; never share this file)

Safe to stop at any time. Run it again and it carries on.
"""

import csv
import hashlib
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# ----------------------------------------------------------------------
# SETTINGS: the only part you may want to change
# ----------------------------------------------------------------------

TRIAL = False         # False: all 50 repeated passages, twice per model (400 requests).
                      # Set to False for the full run.

# The four runs, in order: (company, model, thinking or reasoning setting).
# An empty setting means none is sent.
RUNS = [
    ("openai", "gpt-4.1", ""),
    ("claude", "claude-sonnet-5-5", ""),
    ("openai", "gpt-6.2-sol", "low"),
    ("gemini", "gemini-4-hydrogen", "low"),
]

SECONDS_BETWEEN_REQUESTS = {"claude": 1.0, "gemini": 1.0, "openai": 1.0}

# ----------------------------------------------------------------------
# Fixed by the protocol: do not change between runs
# ----------------------------------------------------------------------

SCRIPT_VERSION = "0.8-noise-1"

# Fingerprint of the passage file this run was designed for. The script
# stops if the file is a different version.
EXPECTED_PASSAGES = "85e0cec03726807d"
EXPECTED_PASSAGE_COUNT = 882

# Set for each run in turn from RUNS above.
CLAUDE_MODEL = GEMINI_MODEL = OPENAI_MODEL = ""
OPENAI_REASONING = GEMINI_THINKING = ""
SCOPE = {"claude": "all", "gemini": "all", "openai": "all"}

PROMPTS = [
    ("own_words_only_r2", "Rewrite this in your own words. Return only the revised text."),
    ("own_words_only_r3", "Rewrite this in your own words. Return only the revised text."),
]

CLAUDE_URL = "https://api.anthropic.com/v1/messages"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
OPENAI_URL = "https://api.openai.com/v1/responses"

MAX_OUTPUT_TOKENS = 2048      # Claude requires a ceiling; rewrites use far less
MAX_TRIES = 6                 # per request, for busy or rate-limited replies
MAX_WAIT = 120                # longest single wait, in seconds
GIVE_UP_AFTER = 3             # stop a model after this many failed requests in a row
NORMAL_ENDINGS = {"end_turn", "stop_sequence", "completed"}

HERE = os.path.dirname(os.path.abspath(__file__))
PASSAGES_FILE = os.path.join(HERE, "topup_passages.csv")
KEYS_FILE = os.path.join(HERE, "keys.txt")
RESULTS_FILE = os.path.join(HERE, "topup_noise_results.csv")
LOG_FILE = os.path.join(HERE, "topup_noise_log.txt")

RESULT_COLUMNS = [
    "passage_id", "provider", "prompt_id", "prompt", "status",
    "model_requested", "model_reported", "stop_reason",
    "thinking", "input_tokens", "output_tokens", "thought_tokens",
    "run_utc", "script_version", "output_text", "error",
]


class StopProvider(Exception):
    """A problem that retrying will not fix (bad key, unknown model, quota)."""


class Rejected(Exception):
    """The service refused this one request (for example a content filter)."""


# ----------------------------------------------------------------------
# Reading the input files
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
        sys.exit("I can't find topup_passages.csv. It must be in this folder:\n  " + HERE)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("text", "").strip()]
    if not rows:
        sys.exit("topup_passages.csv has no passages in it.")
    text = "\n".join(r["passage_id"] + "|" + r["text"].replace("\r\n", "\n").strip() for r in rows)
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    if len(rows) != EXPECTED_PASSAGE_COUNT or sha != EXPECTED_PASSAGES:
        sys.exit("topup_passages.csv is not the version this script was made for (found %d "
                 "passages, fingerprint %s). Use the file sent with this script."
                 % (len(rows), sha))
    return rows


def read_done(path):
    """Requests that already have a good answer, so a rerun skips them."""
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("status") in ("ok", "check", "blocked"):
                    done.add((r["passage_id"], r["provider"], r["prompt_id"],
                              r.get("model_requested", "")))
    return done


def check_results_file(path):
    """Stop early if an existing topup_noise_results.csv has a different layout."""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, encoding="utf-8-sig", newline="") as f:
            header = next(csv.reader(f), [])
        if header != RESULT_COLUMNS:
            sys.exit("topup_noise_results.csv in this folder has a different layout from the one "
                     "this script writes.\nIt may have been saved by Excel. Rename it and run "
                     "again.")


def save_row(row):
    new_file = not os.path.exists(RESULTS_FILE) or os.path.getsize(RESULTS_FILE) == 0
    with open(RESULTS_FILE, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=RESULT_COLUMNS)
        if new_file:
            w.writeheader()
        w.writerow({c: row.get(c, "") for c in RESULT_COLUMNS})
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
        with urllib.request.urlopen(req, timeout=180) as resp:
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
            raise StopProvider("the model name was not found (%s). Check the model "
                               "name in SETTINGS." % last)
        low = last.lower()
        if "insufficient_quota" in low or "exceeded your current quota" in low \
                or "credit balance" in low or "billing" in low:
            raise StopProvider("the account has no credit or billing is not set up (%s)."
                               % last)
        if code == 400:
            if any(w in low for w in ("filter", "blocked", "safety", "policy",
                                      "content management", "moderation")):
                raise Rejected(last)               # this passage only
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


def ask_claude(key, message):
    body = {
        "model": CLAUDE_MODEL,
        "max_tokens": MAX_OUTPUT_TOKENS,
        "messages": [{"role": "user", "content": message}],
    }
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    r = call_with_retries("Claude", CLAUDE_URL, headers, body)
    text = "".join(b.get("text", "") for b in r.get("content", [])
                   if isinstance(b, dict) and b.get("type") == "text")
    usage = r.get("usage", {}) or {}
    # No thinking setting is sent. On Sonnet 4.6 that means thinking is off;
    # on Sonnet 5 and later it means the model may think. Record what came back.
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


def ask_gemini(key, message):
    body = {"model": GEMINI_MODEL, "input": message, "store": False}
    if GEMINI_THINKING:
        body["generation_config"] = {"thinking_level": GEMINI_THINKING}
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
        "thinking": GEMINI_THINKING or "default",
    }


def ask_openai(key, message):
    body = {"model": OPENAI_MODEL, "input": message, "store": False}
    if OPENAI_REASONING:
        body["reasoning"] = {"effort": OPENAI_REASONING}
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
        "thinking": OPENAI_REASONING or "none sent",
    }


ASK = {"claude": ask_claude, "gemini": ask_gemini, "openai": ask_openai}
MODEL = {"claude": lambda: CLAUDE_MODEL, "gemini": lambda: GEMINI_MODEL,
         "openai": lambda: OPENAI_MODEL}
NAMES = {"claude": "Claude", "gemini": "Gemini", "openai": "OpenAI"}


# ----------------------------------------------------------------------
# The run
# ----------------------------------------------------------------------

def run_provider(provider, key, passages, done):
    jobs = [(p, pid, ptext) for p in passages for pid, ptext in PROMPTS
            if SCOPE.get(provider, "subset") == "all" or p.get("subset") == "1"]
    total = len(jobs)
    model = MODEL[provider]()
    finished = sum((p["passage_id"], provider, pid, model) in done for p, pid, _ in jobs)
    name = "%s %s" % (NAMES.get(provider, provider), model)
    if finished == total:
        print("%s: all %d already done." % (name, total))
        return
    print("%s: %d of %d already done." % (name, finished, total))
    failures_in_a_row = 0
    for passage, pid, ptext in jobs:
        job = (passage["passage_id"], provider, pid, model)
        if job in done:
            continue
        row = {
            "passage_id": passage["passage_id"], "provider": provider,
            "prompt_id": pid, "prompt": ptext,
            "model_requested": MODEL[provider](),
            "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "script_version": SCRIPT_VERSION,
        }
        message = ptext + "\n\n" + passage["text"]
        try:
            row.update(ASK[provider](key, message))
            reason = str(row.get("stop_reason") or "")
            if row["output_text"].strip() and reason and reason not in NORMAL_ENDINGS:
                row["status"] = "check"              # kept, but flagged for review
                row["error"] = "reply may be cut short or declined: " + reason
            elif row["output_text"].strip():
                row["status"] = "ok"
            else:
                row["status"] = "empty"
                row["error"] = "reply had no text"
        except Rejected as e:                        # this passage only; move on
            row["status"] = "blocked"
            row["error"] = str(e)[:500]
        except StopProvider as e:
            print("\n%s stopped: %s" % (name, e))
            log("%s stopped: %s" % (name, e))
            return
        except Exception as e:                       # keep going past one bad request
            row["status"] = "error"
            row["error"] = str(e)[:500]
        save_row(row)
        if row["status"] in ("ok", "check"):
            failures_in_a_row = 0
            finished += 1
            done.add(job)
            print("%s: %d of %d done" % (name, finished, total))
        else:
            failures_in_a_row += 1
            if row["status"] == "blocked":
                finished += 1
                done.add(job)
                print("%s: %s was refused by the service and is skipped (%d of %d done)"
                      % (name, job[0], finished, total))
            else:
                print("%s: %s %s failed (%s)" % (name, job[0], pid, row["error"][:100]))
            if failures_in_a_row >= GIVE_UP_AFTER:
                print("\n%s stopped after %d failures in a row. This is usually a daily "
                      "limit, or every request being refused. Run the script again later; "
                      "it will carry on from here." % (name, GIVE_UP_AFTER))
                log("%s stopped after repeated failures: %s" % (name, row["error"]))
                return
        time.sleep(SECONDS_BETWEEN_REQUESTS.get(provider, 1.0))
    print("%s: finished, %d of %d done." % (name, finished, total))


def main():
    global CLAUDE_MODEL, GEMINI_MODEL, OPENAI_MODEL, OPENAI_REASONING, GEMINI_THINKING
    keys = read_keys(KEYS_FILE)
    passages = [p for p in read_passages(PASSAGES_FILE) if p.get("subset") == "repeat"]
    if len(passages) != 50:
        sys.exit("Expected 50 repeated passages in topup_passages.csv, found %d." % len(passages))
    if TRIAL:
        passages = passages[:3]
        print("TRIAL RUN: first 3 passages only. Set TRIAL = False for the full run.\n")
    missing = [p for p in ("claude", "gemini", "openai") if p not in keys]
    if missing:
        sys.exit("This run needs all three keys in keys.txt.\nMissing: "
                 + ", ".join(NAMES[p] for p in missing))
    log("--- run started %s | script %s | python %s | trial=%s | passages=%d | "
        "passages fingerprint=%s | runs=%s"
        % (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), SCRIPT_VERSION,
           sys.version.split()[0], TRIAL, len(passages), EXPECTED_PASSAGES,
           "; ".join("%s (%s)" % (m, st or "no setting") for _, m, st in RUNS)))
    check_results_file(RESULTS_FILE)
    done = read_done(RESULTS_FILE)
    try:
        for provider, model, setting in RUNS:
            if provider == "claude":
                CLAUDE_MODEL = model
            elif provider == "gemini":
                GEMINI_MODEL, GEMINI_THINKING = model, setting
            else:
                OPENAI_MODEL, OPENAI_REASONING = model, setting
            run_provider(provider, keys[provider], passages, done)
            print()
    except KeyboardInterrupt:
        print("\nStopped. Everything so far is saved. Run again to carry on.")
        return
    if os.path.exists(RESULTS_FILE):
        print("Results are in:\n  " + RESULTS_FILE)


if __name__ == "__main__":
    main()

"""
Makeweight: test rewrites (method test)

Sends each passage in passages.csv to Claude and to Gemini three times,
once per prompt, and saves every reply in results.csv. Sixty of the
passages are also sent with a second, shorter set of prompts.

Needs three files in the same folder:
    makeweight_rewrites.py   (this file)
    passages.csv             (the passages)
    keys.txt                 (your API keys; never share this file)

keys.txt holds one key per line, like this:
    claude = sk-ant-...
    gemini = ...

Safe to stop at any time (the red Stop button in Thonny). Run it again
and it carries on where it left off.
"""

import csv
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

TRIAL = True          # True: only the first 2 passages (6 requests per model).
                      # Set to False for the full run.

CLAUDE_MODEL = "claude-sonnet-5-5"
GEMINI_MODEL = "gemini-4-hydrogen"
GEMINI_THINKING = "low"      # minimal, low, medium, high or xhigh; "" leaves Google's default

SECONDS_BETWEEN_REQUESTS = {"claude": 1.0, "gemini": 4.0}

# ----------------------------------------------------------------------
# Fixed by the protocol: do not change between runs
# ----------------------------------------------------------------------

SCRIPT_VERSION = "0.5-method-test-4"

ONLY = " Return only the revised text."

# Standard prompts: every passage gets these three.
PROMPTS = [
    ("light_only", "Give this a light edit." + ONLY),
    ("improve_only", "Improve this." + ONLY),
    ("own_words_only", "Rewrite this in your own words." + ONLY),
]

# Bare prompts: only the comparison passages get these, to measure whether
# the extra sentence changes the rewrites.
BARE_PROMPTS = [
    ("light", "Give this a light edit."),
    ("improve", "Improve this."),
    ("own_words", "Rewrite this in your own words."),
]

# 60 passages, 12 per category, one per document, drawn with seed 20261212.
BARE_PASSAGES = set("""
p0003 p0012 p0016 p0020 p0024 p0026 p0034 p0040 p0047 p0050 p0052 p0055
p0062 p0065 p0067 p0070 p0077 p0083 p0086 p0088 p0094 p0098 p0108 p0111
p0122 p0124 p0126 p0136 p0138 p0142 p0143 p0147 p0155 p0160 p0162 p0169
p0174 p0178 p0184 p0189 p0193 p0194 p0197 p0203 p0206 p0208 p0209 p0223
p0235 p0237 p0240 p0246 p0257 p0258 p0261 p0262 p0271 p0277 p0280 p0288
""".split())

CLAUDE_URL = "https://api.anthropic.com/v1/messages"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"

MAX_OUTPUT_TOKENS = 2048      # Claude requires a ceiling; rewrites use far less
MAX_TRIES = 6                 # per request, for busy or rate-limited replies
MAX_WAIT = 120                # longest single wait, in seconds
GIVE_UP_AFTER = 3             # stop a model after this many failed requests in a row
NORMAL_ENDINGS = {"end_turn", "stop_sequence", "completed"}

HERE = os.path.dirname(os.path.abspath(__file__))
PASSAGES_FILE = os.path.join(HERE, "passages.csv")
KEYS_FILE = os.path.join(HERE, "keys.txt")
RESULTS_FILE = os.path.join(HERE, "results.csv")
LOG_FILE = os.path.join(HERE, "run_log.txt")

RESULT_COLUMNS = [
    "passage_id", "provider", "prompt_id", "prompt", "status",
    "model_requested", "model_reported", "stop_reason",
    "thinking", "input_tokens", "output_tokens", "thought_tokens",
    "run_utc", "script_version", "output_text", "error",
]


class StopProvider(Exception):
    """A problem that retrying will not fix (bad key, unknown model, quota)."""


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
    return keys


def read_passages(path):
    if not os.path.exists(path):
        sys.exit("I can't find passages.csv. It must be in this folder:\n  " + HERE)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("text", "").strip()]
    if not rows:
        sys.exit("passages.csv has no passages in it.")
    return rows


def read_done(path):
    """Requests that already have a good answer, so a rerun skips them."""
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("status") in ("ok", "check"):
                    done.add((r["passage_id"], r["provider"], r["prompt_id"]))
    return done


def check_results_file(path):
    """Stop early if an existing results.csv has a different layout."""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, encoding="utf-8-sig", newline="") as f:
            header = next(csv.reader(f), [])
        if header != RESULT_COLUMNS:
            sys.exit("results.csv in this folder has a different layout from the one "
                     "this script writes.\nIt may have been saved by Excel or made by an "
                     "older script. Rename it (for example results_old.csv) and run again.")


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
# Talking to the two services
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
        if code == 400:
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
    return {
        "output_text": text,
        "model_reported": r.get("model", ""),
        "stop_reason": r.get("stop_reason", ""),
        "input_tokens": usage.get("input_tokens", ""),
        "output_tokens": usage.get("output_tokens", ""),
        "thought_tokens": "",
        "thinking": "off",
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


ASK = {"claude": ask_claude, "gemini": ask_gemini}
MODEL = {"claude": lambda: CLAUDE_MODEL, "gemini": lambda: GEMINI_MODEL}


# ----------------------------------------------------------------------
# The run
# ----------------------------------------------------------------------

def run_provider(provider, key, passages, done):
    jobs = [(p, pid, ptext) for p in passages for pid, ptext in PROMPTS]
    if not TRIAL:
        jobs += [(p, pid, ptext) for p in passages if p["passage_id"] in BARE_PASSAGES
                 for pid, ptext in BARE_PROMPTS]
    total = len(jobs)
    finished = sum((p["passage_id"], provider, pid) in done for p, pid, _ in jobs)
    name = provider.capitalize()
    if finished == total:
        print("%s: all %d already done." % (name, total))
        return
    print("%s (%s): %d of %d already done." % (name, MODEL[provider](), finished, total))
    failures_in_a_row = 0
    for passage, pid, ptext in jobs:
        job = (passage["passage_id"], provider, pid)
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
            print("%s: %s %s failed (%s)" % (name, job[0], pid, row["error"][:100]))
            if failures_in_a_row >= GIVE_UP_AFTER:
                print("\n%s stopped after %d failures in a row. This is usually a daily "
                      "limit. Run the script again later; it will carry on from here."
                      % (name, GIVE_UP_AFTER))
                log("%s stopped after repeated failures: %s" % (name, row["error"]))
                return
        time.sleep(SECONDS_BETWEEN_REQUESTS.get(provider, 1.0))
    print("%s: finished, %d of %d done." % (name, finished, total))


def main():
    keys = read_keys(KEYS_FILE)
    passages = read_passages(PASSAGES_FILE)
    if TRIAL:
        passages = passages[:2]
        print("TRIAL RUN: first 2 passages only. Set TRIAL = False for the full run.\n")
    providers = [p for p in ("claude", "gemini") if p in keys]
    if not providers:
        sys.exit("keys.txt has no keys I recognise. It needs lines like:\n"
                 "  claude = sk-ant-...\n  gemini = ...")
    for p in ("claude", "gemini"):
        if p not in keys:
            print("No %s key in keys.txt, so %s is skipped.\n" % (p, p.capitalize()))
    log("--- run started %s | script %s | python %s | trial=%s | claude=%s | gemini=%s (thinking: %s) | "
        "passages=%d"
        % (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), SCRIPT_VERSION,
           sys.version.split()[0], TRIAL, CLAUDE_MODEL, GEMINI_MODEL, GEMINI_THINKING or "default", len(passages)))
    check_results_file(RESULTS_FILE)
    done = read_done(RESULTS_FILE)
    try:
        for provider in providers:
            run_provider(provider, keys[provider], passages, done)
            print()
    except KeyboardInterrupt:
        print("\nStopped. Everything so far is saved. Run again to carry on.")
        return
    if os.path.exists(RESULTS_FILE):
        print("Results are in:\n  " + RESULTS_FILE)


if __name__ == "__main__":
    main()

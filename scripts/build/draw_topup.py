"""
Makeweight: draw the top-up passages for the version 1 corpus.

Seeded and repeatable. Reads the extracted source texts, draws passages of
150 to 250 words that end at a sentence end, screens them, leaves out the
editing-test documents and anything that repeats text already held, assigns
documents to two halves, and writes topup_passages.csv.
"""
import csv, glob, json, os, random, re, sys, collections

SEED = 20261220
CA = os.environ.get('MAKEWEIGHT_WORK', 'work') + '/'   # private working folder (passages, rewrites, caches)
RES = os.environ.get('MAKEWEIGHT_RESULTS', 'results') + '/'   # run results and output files
TARGET_WORDS = {"journalism": 59000, "correspondence": 24000, "elife": 29000, "openstax": 29000}
PER_YEAR_CAP = 25          # journalism and correspondence: spread the draw across years
N_REPEAT = 50              # December passages repeated to check the models have not changed

csv.field_size_limit(10**9)
WORD = re.compile(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*")
wc = lambda t: len(WORD.findall(t))
SENT_END = re.compile(r'(?<=[.!?])["”’)]*\s+(?=["“‘(]?[A-Z])')


def sentences(par):
    return [s.strip() for s in SENT_END.split(par) if s.strip()]


def build(paras, start, rng):
    """Whole paragraphs from `start` until at least 150 words; trim by sentence to at most 250."""
    out, n, i = [], 0, start
    while i < len(paras) and n < 150:
        out.append(paras[i]); n += wc(paras[i]); i += 1
    if n < 150:
        return None, i
    if n > 250:
        sents = [s for p in out for s in sentences(p) + ["\n"]]
        keep, m = [], 0
        for s in sents:
            if s == "\n":
                keep.append(s); continue
            if m + wc(s) > 250:
                break
            keep.append(s); m += wc(s)
        if m < 150:
            return None, i
        text = " ".join(keep).replace(" \n ", "\n").replace(" \n", "\n").replace("\n ", "\n").strip()
    else:
        text = "\n".join(out)
    return text, i


BAD_ANY = re.compile(r"\{\{|\}\}|\[\[|\]\]|<[a-zA-Z/]|https?://|www\.|\||\\|_{2,}|={2,}|\*{2,}|#|\t|[\x00-\x08\x0b-\x1f]|�")
LISTY = re.compile(r"(?m)^\s*(?:[-*•]|\d+[.)])\s")
BAD = {
    "StackExchange": re.compile(r"(?i)\b(edit|update|eta|ps|p\.s\.)\s*[:\-]|\b(the |this |my |your |other |above |accepted )(answer|answers|question|comment|comments|post|thread)\b|\bOP\b|@\w+|\bas (others|someone) (have |has )?(said|mentioned|noted)|\bupvot|\bdownvot"),
    "Wikinews": re.compile(r"(?i)wikinews|\bthis article\b|\bcategory:|\bfile:|\bimage:"),
    "eLife": re.compile(r"(?i)\bfig(ure|s)?\b\.?|\btable\b|\bsupplement|\bet al\b|\bvideo \d|\bappendix\b|[=±×µ°]|\bp\s*[<>]"),
    "OpenStax": re.compile(r"(?i)\bfig(ure)?\b\.?|\btable\b|\bchapter\b|\bsection\b|\blearning objectives?\b|\blink to learning\b|\bopenstax\b|\bas (shown|you|we) (in|learned|saw)|[=±×]"),
    "Gutenberg": re.compile(r"(?i)project gutenberg|\bchapter\b|\bcopyright\b|\bebook\b|\bisbn\b|^[A-Z0-9 ,.'\-]{12,}$"),
}


def screen(text, coll):
    if not (150 <= wc(text) <= 250): return "length"
    if BAD_ANY.search(text) or LISTY.search(text): return "markup or list"
    if BAD[coll].search(text): return "source-specific"
    if not re.search(r'[.!?]["”’)]*$', text.strip()): return "does not end at a sentence end"
    if not re.match(r'["“‘(]?[A-Z]', text.strip()): return "does not start a sentence"
    if text.count('"') % 2 or text.count("“") != text.count("”") or text.count("(") != text.count(")") or text.count("[") != text.count("]"): return "unbalanced quotes or brackets"
    letters = sum(c.isalpha() for c in text)
    if sum(c.isdigit() for c in text) > 0.04 * max(letters, 1): return "too many digits"
    if sum(ord(c) > 0x2100 for c in text) > 0: return "symbols"
    if re.search(r"\(\s*\)|\[\s*\]|,\s*,|\s[,.;:]\s[,.;:]", text): return "holes"
    if max((len(w) for w in text.split()), default=0) > 34: return "run-together text"
    # added in the audit of 16 December 2026
    if re.search(r"\n[a-z]", text): return "line break inside a sentence"
    for line in text.split("\n"):
        if not re.search(r'[.!?…]["”’\')]*$', line.strip()): return "heading-like line or line without an end"
    if coll in ("eLife", "OpenStax"):
        # holes left where a citation, link or figure reference was removed
        if re.search(r"  |[,;]\s*[;,]|\(\s*[,;]|[,;]\s*\)|\(\s|\s\)", text): return "hole left by a removed reference"
        if re.search(r"\b(?:in|by|see|from|of|and|e\.g\.|i\.e\.)\s*[,;)]|\b(?:in|by|see|from|of)\s*\.|\((?:of|and|or)\s|\be\.g\.,\s*\)|\bsee\s+(?:for|and)\b", text): return "hole left by a removed reference"
        if re.search(r"(?i)\baccording to\s*[,.;)]|\b(?:shown|described|reported|proposed|suggested|demonstrated|found|observed|reviewed|developed|introduced)\s+(?:by|in)\s*[,.;)]|\b(?:by|of|from)\s+and\s+(?:colleagues|co-workers)", text): return "hole left by a removed reference"
    return ""


def shingles(text, k=10):
    w = [x.lower() for x in WORD.findall(text)]
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}


def main(out_path):
    rng = random.Random(SEED)
    held = list(csv.DictReader(open(RES + "time_passages.csv", encoding="utf-8")))
    edit = list(csv.DictReader(open(RES + "edit_passages.csv", encoding="utf-8")))
    edit_docs = {r["doc"] for r in edit}
    seen = set()
    for r in held + edit:
        seen |= shingles(r["text"])
    rejected = collections.Counter(); rows = []

    def take(coll, category, genre, doc_id, date, paras, how_many, lo=0.0, hi=1.0):
        got = []; n = len(paras)
        starts = list(range(int(n * lo), max(int(n * lo) + 1, int(n * hi))))
        rng.shuffle(starts); used = set()
        for s in starts:
            if len(got) >= how_many: break
            if s in used: continue
            text, end = build(paras, s, rng)
            if text is None: rejected[coll + ": too little text from this start"] += 0; continue
            why = screen(text, coll)
            if why: rejected[f"{coll}: {why}"] += 1; continue
            if any(i in used for i in range(s, end)): continue
            sh = shingles(text)
            if sh & seen: rejected[coll + ": repeats text already held"] += 1; continue
            seen.update(sh); used.update(range(s, end))
            got.append(dict(category=category, collection=coll, genre=genre, doc_id=doc_id, date=date, words=wc(text), text=text))
        return got

    def spread(cands, target, per_doc, coll, category, genre_of, cap_author=None):
        order = sorted(cands, key=lambda d: d["doc"]); rng.shuffle(order)
        total = 0; per_year = collections.Counter(); per_auth = collections.Counter(); later = []; out = []
        for round_ in (1, 2):
            for d in (order if round_ == 1 else later):
                if total >= target: break
                y = d["date"][:4]
                if round_ == 1 and per_year[y] >= PER_YEAR_CAP: later.append(d); continue
                if cap_author and per_auth[d.get("author")] >= cap_author: continue
                got = take(coll, category, genre_of(d), d["doc"], d["date"], d["paras"], per_doc)
                for g in got:
                    out.append(g); total += g["words"]; per_year[y] += 1; per_auth[d.get("author")] += 1
        return out

    para_split = lambda t: [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n|\n", t) if p.strip()]
    wn = [dict(d, paras=para_split(d["text"])) for d in json.load(open(CA + "edit_test/cand_wikinews_strict.json")) if d["doc"] not in edit_docs and "1990-01-01" <= d["date"] <= "2022-11-30"]
    rows += spread(wn, TARGET_WORDS["journalism"], 1, "Wikinews", "journalism", lambda d: "news")
    se = [dict(d, paras=para_split(d["text"])) for d in json.load(open(CA + "edit_test/cand_se.json")) if d["doc"] not in edit_docs and "1990-01-01" <= d["date"] <= "2022-11-30"]
    rows += spread(se, TARGET_WORDS["correspondence"], 1, "StackExchange", "correspondence", lambda d: d["source"].split(": ")[1], cap_author=2)
    ac = json.load(open(CA + "corpus_v1/academic_docs.json"))
    rows += spread([d for d in ac if d["source"] == "eLife"], TARGET_WORDS["elife"], 2, "eLife", "academic", lambda d: "research paper")
    rows += spread([d for d in ac if d["source"] != "eLife"], TARGET_WORDS["openstax"], 1, "OpenStax", "academic", lambda d: d["source"].split(": ")[1])
    fman = [m for m in json.load(open(CA + "corpus_v1/fiction_manifest.json")) if m["ok"]]
    for m in sorted(fman, key=lambda m: m["id"]):
        t = open(CA + f"corpus_v1/fiction/pg{m['id']}.txt", encoding="utf-8").read().replace("\r\n", "\n")
        paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", t) if p.strip()]
        paras = [p.replace("_", "") for p in paras if not re.fullmatch(r"[^a-z]{1,80}", p)]
        rows += take("Gutenberg", "fiction", "short work" if m.get("short_work") else "novel or collection", f"pg{m['id']}", str(m["copyright_year"]), paras, 2 if m.get("short_work") else 4, 0.10, 0.90)

    # a second, stricter pass for repeated text among the new passages (letters only, 10-word runs)
    plain = lambda t: {" ".join(w[i:i + 10]) for w in [[x.lower() for x in re.findall(r"[A-Za-z]+", t)]] for i in range(len(w) - 9)}
    seen2, kept = set(), []
    for r in rows:
        s = plain(r["text"])
        if s & seen2: rejected[r["collection"] + ": repeats another new passage"] += 1; continue
        seen2 |= s; kept.append(r)
    rows = kept

    # halves: alternate documents within each collection, in a seeded order
    by_coll = collections.defaultdict(list)
    for r in rows:
        if r["doc_id"] not in by_coll[r["collection"]]: by_coll[r["collection"]].append(r["doc_id"])
    half = {}
    for coll, ds in sorted(by_coll.items()):
        ds = sorted(ds); rng.shuffle(ds)
        for i, d in enumerate(ds): half[d] = "AB"[i % 2]
    rng.shuffle(rows)
    panel = sorted([r for r in held if r["subset"] == "1"], key=lambda r: r["passage_id"])
    rep = rng.sample(panel, N_REPEAT)
    cols = ["passage_id", "category", "collection", "genre", "doc_id", "half", "tier", "words", "text", "subset", "date"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in rep:
            w.writerow(dict({k: r.get(k, "") for k in cols}, subset="repeat"))
        for i, r in enumerate(rows, 1):
            w.writerow(dict(r, passage_id=f"t{i:04d}", half=half[r["doc_id"]], tier="not published", subset="new"))
    return rows, rep, rejected


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else RES + "topup_passages.csv")

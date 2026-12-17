import os
"""Makeweight version 1: stage A. Assemble the corpus and count words.

Reads the passage files and every model's "own words" rewrites, groups word
forms exactly as the December pipeline did (plus the exceptions list fixed on
16 December 2026), and saves one record per model and passage.

Counted runs
  gpt-4.1            time test (earlier passages) + top-up
  gpt-6.2-sol        own-words run + top-up
  gemini-4-hydrogen  own-words run and method test + top-up
  claude-sonnet-5-5  16 December rerun (earlier passages) + top-up
Kept as a second reading, never pooled
  claude-sonnet-5-5@dec   the 12 and 14 December rewrites of the earlier passages
The 50 repeated passages in the top-up file duplicate earlier passages and are
left out.
"""
import csv, re, collections, pickle, difflib, sys
import simplemma
from wordfreq import zipf_frequency

csv.field_size_limit(10**9)
C = os.environ.get('MAKEWEIGHT_WORK', 'work') + '/'   # private working folder (passages, rewrites, caches)
R = os.environ.get('MAKEWEIGHT_RESULTS', 'results') + '/'   # run results and output files
EXCLUDED = {'s0733', 's0754', 'p0107'}
EXCEPTIONS = {'span': 'span', 'bare': 'bare', 'opera': 'opera', 'lay': 'lay', 'yours': 'yours'}
SONNET, SONNET_DEC = 'claude-sonnet-5-5', 'claude-sonnet-5-5@dec'


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


LEAD = re.compile(r"^[^\n]{0,45}\b(rewritten|revised|rewrite|revision|reworded|rewording|paraphras\w+|own words)\b[^\n]{0,70}:\s*$", re.I)


def clean(t):
    lines = t.strip().split('\n')
    if lines and LEAD.match(lines[0]) and len(lines) > 1:
        lines.pop(0)
    return '\n'.join(lines).strip()


CONTR = [(r"\bcan't\b", "can not"), (r"\bwon't\b", "will not"), (r"\bshan't\b", "shall not"), (r"n't\b", " not"),
         (r"'re\b", " are"), (r"'ve\b", " have"), (r"'ll\b", " will"), (r"'m\b", " am"), (r"'d\b", " would"),
         (r"\b(it|that|there|here|what|who|he|she|let)'s\b", r"\1 is"), (r"'s\b", "")]
TOK = re.compile(r"[a-z]+(?:-[a-z]+)*")


def toks(t):
    t = t.lower().replace("’", "'").replace("‘", "'").replace("\u00ad", "")
    t = re.sub(r"[*_`#>]+", " ", t)
    for p, r in CONTR:
        t = re.sub(p, r, t)
    return TOK.findall(t)


_l = {}


def lem(w):
    if w not in _l:
        if w in EXCEPTIONS:
            _l[w] = EXCEPTIONS[w]
        else:
            l = simplemma.lemmatize(w, lang="en").lower()
            if l == w and w.endswith("s") and len(w) > 4 and zipf_frequency(w[:-1], "en") > zipf_frequency(w, "en"):
                l = w[:-1]
            _l[w] = l
    return _l[w]


def load():
    old = [r for r in rd(R + 'time_passages.csv') if r['passage_id'] not in EXCLUDED]
    new = [r for r in rd(R + 'topup_passages.csv') if r['subset'] == 'new']
    for r in old: r['stage'] = 'earlier'
    for r in new: r['stage'] = 'topup'
    P = {r['passage_id']: r for r in old + new}
    assert len(P) == len(old) + len(new)
    oldids = {r['passage_id'] for r in old}; newids = {r['passage_id'] for r in new}

    out = {}  # (model, passage) -> text

    def add(rows, model_from, model_to, ids, prompt='own_words_only'):
        n = 0
        for r in rows:
            if r['model_requested'] != model_from or r['prompt_id'] != prompt or r['status'] != 'ok':
                continue
            if r['passage_id'] not in ids or (model_to, r['passage_id']) in out:
                continue
            out[(model_to, r['passage_id'])] = r['output_text']; n += 1
        return n

    T = rd(C + 'time_results_1.csv'); OW = rd(C + 'ownwords_results_full.csv'); RF = rd(C + 'results_full.csv')
    TU = rd(C + 'topup_results_1.csv'); RR = rd(C + 'sonnet_rerun_results_1.csv')
    log = collections.OrderedDict()
    log['gpt-4.1 earlier'] = add(T, 'gpt-4.1', 'gpt-4.1', oldids)
    log['gpt-6.2-sol earlier'] = add(OW, 'gpt-6.2-sol', 'gpt-6.2-sol', oldids)
    log['hydrogen earlier'] = add(OW, 'gemini-4-hydrogen', 'gemini-4-hydrogen', oldids) + add(RF, 'gemini-4-hydrogen', 'gemini-4-hydrogen', oldids)
    log['sonnet earlier (16 Dec rerun)'] = add(RR, SONNET, SONNET, oldids)
    log['sonnet earlier (December)'] = add(OW, SONNET, SONNET_DEC, oldids) + add(RF, SONNET, SONNET_DEC, oldids)
    for m in ['gpt-4.1', 'gpt-6.2-sol', 'gemini-4-hydrogen', SONNET]:
        log[m + ' topup'] = add(TU, m, m, newids)
    return P, out, log


def main():
    P, out, log = load()
    for k, v in log.items(): print('%-34s %d' % (k, v))

    Oseq = {}; forms = collections.defaultdict(collections.Counter)
    recs = []; swaps = {}
    for (model, pid), text in out.items():
        p = P[pid]
        if pid not in Oseq:
            tk = toks(p['text']); Oseq[pid] = [lem(w) for w in tk]
            for w in tk: forms[lem(w)][w] += 1
        o = Oseq[pid]; tk = toks(clean(text)); a = [lem(w) for w in tk]
        if model != SONNET_DEC:
            for w in tk: forms[lem(w)][w] += 1
        recs.append(dict(model=model, passage_id=pid, doc_id=p['doc_id'], half=p['half'], category=p['category'],
                         collection=p['collection'], stage=p['stage'], nO=len(o), nA=len(a),
                         O=collections.Counter(o), A=collections.Counter(a)))
        if model != SONNET_DEC:
            sw = swaps.setdefault(model, collections.defaultdict(collections.Counter))
            sm = difflib.SequenceMatcher(None, o, a, autojunk=False)
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == 'replace' and i2 - i1 == 1 and j2 - j1 == 1 and o[i1] != a[j1]:
                    sw[a[j1]][o[i1]] += 1
    swaps = {m: {k: dict(v) for k, v in d.items()} for m, d in swaps.items()}
    pickle.dump(dict(recs=recs, swaps=swaps, forms={k: dict(v) for k, v in forms.items()},
                     passages={k: {x: v[x] for x in ('category', 'collection', 'doc_id', 'half', 'stage')} for k, v in P.items()}),
                open(C + 'v1_base_1.pkl', 'wb'))
    print('records', len(recs), dict(collections.Counter(r['model'] for r in recs)))
    print('passages', len(P), 'original words', sum(len(v) for v in Oseq.values()))


if __name__ == '__main__':
    main()

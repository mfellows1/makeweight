import os
"""Makeweight version 1: stage C. Word forms, part of speech, figures on listed forms.

Follows the December forms rebuild (0.8-provisional-2), on the full corpus:
  * every text is tagged for part of speech;
  * a favored row lists the regular forms of the word class in which the
    current models raise the word; a form with at least 10 uses in the
    originals that does not rise is left out;
  * a heirloom row lists the word and those forms of its word class, with at
    least 10 uses, that fall;
  * figures are recounted on the listed forms only, per model, by half and by
    category, and the combined intensity weights each category by its target
    share.
Candidates are the words that passed the word-level tests in at least one
model (stage B). Scope and band are then set from the listed-form figures.
"""
import pickle, collections, re, sys, time, importlib.util
import pandas as pd
from wordfreq import zipf_frequency, word_frequency
from lemminflect import getAllInflections, getAllInflectionsOOV

C = os.environ.get('MAKEWEIGHT_WORK', 'work') + '/'   # private working folder (passages, rewrites, caches)
spec = importlib.util.spec_from_file_location('bc', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_v1_counts.py')); bc = importlib.util.module_from_spec(spec); spec.loader.exec_module(bc)
spec = importlib.util.spec_from_file_location('bl', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_v1_lists.py')); bl = importlib.util.module_from_spec(spec); spec.loader.exec_module(bl)
lem, clean = bc.lem, bc.clean
SON, HYD, G62, G41 = bl.SON, bl.HYD, bl.G62, bl.G41
FULL, CUR, CATS = bl.FULL, bl.CUR, bl.CATS

import nltk
nltk.data.path.insert(0, C + 'thesaurus/nltk_data')
from nltk.tag import PerceptronTagger
from nltk.corpus import wordnet as wn

WT = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*|n't|'[a-z]+|[^\sA-Za-z]")


def tag_text(tagger, t):
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("­", "")
    t = re.sub(r"[*_`#>]+", " ", t); t = re.sub(r"(\w)n't\b", r"\1 n't", t)
    out = []
    for sent in re.split(r'(?<=[.!?])\s+|\n+', t):
        tk = WT.findall(sent)
        if tk: out += tagger.tag(tk)
    return out


def coarse(t):
    if t.startswith('NN'): return 'noun'
    if t.startswith('VB'): return 'verb'
    if t.startswith('JJ'): return 'adjective'
    if t.startswith('RB') or t == 'WRB': return 'adverb'
    return {'IN': 'preposition', 'DT': 'determiner', 'PDT': 'determiner', 'CC': 'conjunction', 'CD': 'number', 'PRP': 'pronoun',
            'UH': 'interjection', 'EX': 'adverb', 'RP': 'adverb', 'TO': 'preposition'}.get(t, 'other')


WNP = {'n': 'noun', 'v': 'verb', 'a': 'adjective', 's': 'adjective', 'r': 'adverb'}
# Word classes fixed by hand in December where the tagger or WordNet misleads; carried over unchanged.
MAN = {'alongside': ['preposition', 'adverb'], 'beneath': ['preposition'], 'whenever': ['conjunction'], 'while': ['conjunction'], 'meanwhile': ['adverb'], 'accord': ['preposition'],
       'all': ['determiner'], 'there': ['adverb'], 'not': ['adverb'], 'but': ['conjunction'], 'one': ['number'], 'about': ['preposition', 'adverb'], 'some': ['determiner'], 'many': ['determiner'],
       'then': ['adverb'], 'anything': ['pronoun'], 'yes': ['interjection'], 'very': ['adverb'], 'perhaps': ['adverb'], 'probably': ['adverb'], 'almost': ['adverb'], 'again': ['adverb'],
       'able': ['adjective'], 'ongoing': ['adjective'], 'acting': ['verb'], 'drawing': ['verb'], 'premier': ['adjective'], 'everyday': ['adjective'], 'extra': ['adjective'], 'multiple': ['adjective'],
       # added 16 December 2026 for new rows
       'nobody': ['pronoun'], 'unlike': ['preposition']}
# Forms fixed by hand, with the reason. 'headings' is the plural noun, not a form of the rising verb use.
FORMS_MAN = {'heading': ['heading'], 'nobody': ['nobody'],
             # heirloom forms removed in the review of 16 December 2026: 'persons' is legal-sounding;
             # 'worst', 'best' and 'better' work as separate words and barely fall
             'person': ['person'], 'bad': ['bad'], 'good': ['good']}
UP = {'noun': 'NOUN', 'verb': 'VERB', 'adjective': 'ADJ', 'adverb': 'ADV'}


def tag_all(target):
    P, out, _ = bc.load()
    tagger = PerceptronTagger(lang='eng'); t0 = time.time()
    texts = bc.rd(bc.R + 'time_passages.csv') + [r for r in bc.rd(bc.R + 'topup_passages.csv') if r['subset'] == 'new']
    before = collections.defaultdict(collections.Counter); after = collections.defaultdict(collections.Counter)
    for r in texts:
        if r['passage_id'] not in P: continue
        for tok, tg in tag_text(tagger, r['text']):
            lw = tok.lower()
            if lw.isalpha() or '-' in lw:
                L = lem(lw)
                if L in target: before[L][(lw, tg, r['passage_id'])] += 1
    print('originals tagged', round(time.time() - t0), 's', flush=True)
    for (model, pid), text in out.items():
        for tok, tg in tag_text(tagger, clean(text)):
            lw = tok.lower()
            if lw.isalpha() or '-' in lw:
                L = lem(lw)
                if L in target: after[L][(lw, tg, model, pid)] += 1
    print('rewrites tagged', len(out), round(time.time() - t0), 's', flush=True)
    cov = collections.defaultdict(set)
    for (model, pid) in out: cov[model].add(pid)
    pickle.dump(dict(before=dict(before), after=dict(after), cov=dict(cov), passages=P and {k: {x: v[x] for x in ('category', 'half')} for k, v in P.items()}, target=sorted(target)),
                open(C + 'v1_forms_tags_1.pkl', 'wb'))


def main():
    X = pickle.load(open(C + 'v1_lists_1.pkl', 'rb')); F, H, K = X['F'], X['H'], X['K']
    fav = set(F.word); hei = set(H.word[H.listed]); target = fav | hei
    try:
        T = pickle.load(open(C + 'v1_forms_tags_1.pkl', 'rb')); assert set(T['target']) == target
    except Exception:
        tag_all(target); T = pickle.load(open(C + 'v1_forms_tags_1.pkl', 'rb'))
    before, after, cov, PS = T['before'], T['after'], T['cov'], T['passages']
    half = {k: v['half'] for k, v in PS.items()}; cat = {k: v['category'] for k, v in PS.items()}
    res = {}
    for w in sorted(target):
        isfav = w in fav
        allowed = MAN.get(w) or sorted({WNP[s.pos()] for s in wn.synsets(w)}) or None
        bf = collections.Counter(); af = collections.Counter(); tg = collections.defaultdict(collections.Counter)
        for (f, t, pid), n in before.get(w, {}).items(): bf[(f, coarse(t))] += n; tg[f][coarse(t)] += n
        for (f, t, m, pid), n in after.get(w, {}).items():
            if m in CUR: af[(f, coarse(t))] += n / 3
        net = collections.Counter()
        for k in set(bf) | set(af):
            if allowed is None or k[1] in allowed: net[k[1]] += (af[k] - bf[k]) if isfav else (bf[k] - af[k])
        posn = {p: v for p, v in net.items() if v > 0 and p != 'other'}; tot = sum(posn.values())
        if w in MAN: poss = MAN[w] if len(MAN[w]) == 1 else [p for p in MAN[w]]
        elif tot > 0: poss = [p for p, v in sorted(posn.items(), key=lambda kv: -kv[1]) if v / tot >= 0.30]
        else: poss = allowed[:1] if allowed else ['']
        fb = collections.Counter(); fa = collections.Counter()
        for (f, p), n in bf.items(): fb[f] += n
        for (f, p), n in af.items(): fa[f] += n
        excl = []
        if isfav:
            par = set()
            for p in poss:
                if p in UP:
                    infl = getAllInflections(w, upos=UP[p]) or getAllInflectionsOOV(w, upos=UP[p])
                    for _, fl in infl.items():
                        for f in fl:
                            f = f.lower()
                            if f.isalpha() and lem(f) == w and (zipf_frequency(f, 'en') >= 2.5 or fb[f] + fa[f] > 0): par.add(f)
            par.add(w); kept = []
            for f in sorted(par):
                if f != w and fb[f] >= 10 and fa[f] < fb[f]: excl.append((f, 'not rising', round(fb[f], 1), round(fa[f], 1)))
                else: kept.append(f)
            for f in sorted(set(fb) | set(fa)):
                if f not in par: excl.append((f, 'other word class', round(fb[f], 1), round(fa[f], 1)))
        else:
            cls = set(poss)
            kept = sorted({f for f in fb if f != w and fb[f] >= 10 and fa[f] < fb[f] and lem(f) == w and tg[f].most_common(1)[0][0] in cls} | {w})
        if w in FORMS_MAN: kept = list(FORMS_MAN[w])
        kept = sorted(kept, key=lambda f: (f != w, f)); ks = set(kept)
        I = {}
        for m in FULL:
            b = collections.Counter(); a = collections.Counter()
            for (f, t, pid), n in before.get(w, {}).items():
                if f in ks and pid in cov[m]: b[half[pid]] += n; b[cat[pid]] += n
            for (f, t, mm, pid), n in after.get(w, {}).items():
                if f in ks and mm == m: a[half[pid]] += n; a[cat[pid]] += n
            bw = sum(K[m][c] * b[c] for c in CATS); aw = sum(K[m][c] * a[c] for c in CATS); lo = 0.5 if isfav else 1
            I[m] = dict(before=b['A'] + b['B'], after=a['A'] + a['B'], bA=b['A'], bB=b['B'], aA=a['A'], aB=a['B'], i=aw / max(bw, lo),
                        iA=a['A'] / max(b['A'], 0.5), iB=a['B'] / max(b['B'], 0.5), cats={c: (b[c], a[c]) for c in CATS})
        res[w] = dict(type='favored' if isfav else 'heirloom', pos=poss, kept=kept, excl=excl, I=I)
    rows = []
    for w, r in res.items():
        I = r['I']; row = dict(word=w, type=r['type'], forms=' '.join(r['kept']), part_of_speech='; '.join(r['pos']), per_million=round(word_frequency(w, 'en') * 1e6, 1))
        if r['type'] == 'favored':
            use = [m for m in CUR if I[m]['i'] >= 2] or CUR; best = max(use, key=lambda m: I[m]['i']); bb = I[best]; inten = round(bb['i'], 1)
            scope = 'common' if all(I[m]['i'] >= 2 for m in CUR) else ('classic' if I[HYD]['i'] >= 2 and I[G41]['i'] >= 2 else 'unassigned')
            band = 'strong' if (inten >= 4 and min(bb['iA'], bb['iB']) >= 3) else 'moderate'
            row.update(intensity=inten, band=band, scope=scope, best=best, before=bb['before'], after=bb['after'], word_scope=F.at[w, 'scope'], word_intensity=F.at[w, 'intensity'],
                       passed_in=F.at[w, 'passed_in'], left_out='; '.join('%s (%s, %s>%s)' % e for e in r['excl'] if e[2] + e[3] >= 5))
        else:
            row.update(intensity=round(min(I[m]['i'] for m in CUR), 2), max_i=round(max(I[m]['i'] for m in FULL), 2), before=I[G62]['before'], dropped_in=H.at[w, 'dropped_in'])
        for m in FULL: row['i_' + m] = round(I[m]['i'], 2)
        rows.append(row)
    O = pd.DataFrame(rows).set_index('word', drop=False)
    pickle.dump(dict(res=res, table=O), open(C + 'v1_forms_1.pkl', 'wb')); O.to_csv(C + 'v1_forms_1.csv', index=False)
    Fv = O[O.type == 'favored']; pub = Fv[Fv.scope != 'unassigned']
    print('favored candidates', len(Fv), '| listed after the forms count', len(pub))
    print(pub.groupby(['scope', 'band']).size().unstack(fill_value=0).to_string())
    print('heirloom', (O.type == 'heirloom').sum())


if __name__ == '__main__':
    main()

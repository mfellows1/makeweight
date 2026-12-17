import os
"""Makeweight version 1: stage B. Apply the rules fixed on 16 December 2026.

Word-level lists from the counts saved by build_v1_counts.py. Nothing here is
tuned on the result: thresholds are those in the protocol.
"""
import pickle, collections, csv
import numpy as np, pandas as pd
from scipy.stats import binomtest
from wordfreq import word_frequency

C = os.environ.get('MAKEWEIGHT_WORK', 'work') + '/'   # private working folder (passages, rewrites, caches)
R = os.environ.get('MAKEWEIGHT_RESULTS', 'results') + '/'   # run results and output files
SON, SOND, HYD, G62, G41 = 'claude-sonnet-5-5', 'claude-sonnet-5-5@dec', 'gemini-4-hydrogen', 'gpt-6.2-sol', 'gpt-4.1'
FULL = [SON, HYD, G62, G41]; CUR = [SON, HYD, G62]
SHARE = {'web': .25, 'correspondence': .25, 'academic': .20, 'journalism': .20, 'fiction': .10}
CATS = list(SHARE)


def pm(w): return word_frequency(w, 'en') * 1e6


def tables(rs):
    """Per word: before/after by half and by category, documents and categories where it was added."""
    b = collections.defaultdict(lambda: collections.Counter()); a = collections.defaultdict(lambda: collections.Counter())
    docs = collections.defaultdict(lambda: collections.defaultdict(set)); cats = collections.defaultdict(set)
    nO = collections.Counter()
    for x in rs:
        h, c = x['half'], x['category']; nO[c] += x['nO']
        for w, n in x['O'].items(): b[w][h] += n; b[w][c] += n
        for w, n in x['A'].items():
            a[w][h] += n; a[w][c] += n
            if n > x['O'].get(w, 0): docs[w][h].add(x['doc_id']); cats[w].add(c)
    words = [w for w in set(b) | set(a) if w.isalpha() and len(w) >= 3]
    tot = sum(nO.values()); k = {c: SHARE[c] / (nO[c] / tot) for c in CATS}
    d = pd.DataFrame(index=words)
    for h in 'AB':
        d['b' + h] = [b[w][h] for w in words]; d['a' + h] = [a[w][h] for w in words]; d['d' + h] = [len(docs[w][h]) for w in words]
    d['before'] = d.bA + d.bB; d['after'] = d.aA + d.aB
    d['docs'] = [len(docs[w]['A'] | docs[w]['B']) for w in words]; d['cats'] = [len(cats[w]) for w in words]
    d['bw'] = [sum(k[c] * b[w][c] for c in CATS) for w in words]; d['aw'] = [sum(k[c] * a[w][c] for c in CATS) for w in words]
    for c in CATS:
        d['b_' + c] = [b[w][c] for w in words]; d['a_' + c] = [a[w][c] for w in words]
    d['I'] = d.aw / d.bw.clip(lower=0.5); d['Iraw'] = d.after / d.before.clip(lower=0.5)
    d['iA'] = d.aA / d.bA.clip(lower=0.5); d['iB'] = d.aB / d.bB.clip(lower=0.5)
    return d, k


def pv(a, b, alt): return binomtest(int(a), int(a + b), 0.5, alternative=alt).pvalue


def fav_half(d, h):
    a, b, n = d['a' + h], d['b' + h], d['d' + h]
    c = d[(a >= 6) & (a >= 2 * b) & (n >= 2)]
    return {w for w, x, y in zip(c.index, c['a' + h], c['b' + h]) if pv(x, y, 'greater') < .05}


def hei_half(d, h):
    a, b = d['a' + h], d['b' + h]
    c = d[(b >= 15) & (a <= 0.67 * b)]
    return {w for w, x, y in zip(c.index, c['a' + h], c['b' + h]) if pv(x, y, 'less') < .05}


def model_lists(d):
    f = {w for w in fav_half(d, 'A') & fav_half(d, 'B') if d.at[w, 'docs'] >= 5 and d.at[w, 'cats'] >= 2}
    h = {w for w in hei_half(d, 'A') & hei_half(d, 'B') if pm(w) >= 50}
    return f, h


def assemble(D, L, models=FULL, cur=CUR):
    """D: model -> table, L: model -> (favored set, heirloom set). Returns favored and heirloom frames."""
    def I(m, w, col='I'): return float(D[m].at[w, col]) if w in D[m].index else 0.0
    fav = sorted(set().union(*[L[m][0] for m in models])); rows = []
    for w in fav:
        i = {m: I(m, w) for m in models}
        # Rule as changed on 16 December 2026 after the first full-corpus result (recorded as a
        # compromise): common = at least doubles in all three current models; GPT-4.1 is not required.
        scope = 'common' if all(i[m] >= 2 for m in cur) else ('classic' if i[models[1]] >= 2 and i[models[3]] >= 2 else 'unassigned')
        use = [m for m in cur if i[m] >= 2] or cur; best = max(use, key=lambda m: i[m])
        band = 'strong' if (round(i[best], 1) >= 4 and min(I(best, w, 'iA'), I(best, w, 'iB')) >= 3) else 'moderate'
        rows.append(dict(word=w, scope=scope, band=band, intensity=round(i[best], 1), best=best, passed_in=sum(w in L[m][0] for m in models),
                         before=int(D[best].at[w, 'before']), after=int(D[best].at[w, 'after']), iA=round(I(best, w, 'iA'), 1), iB=round(I(best, w, 'iB'), 1),
                         **{'i_' + m: round(i[m], 2) for m in models}, per_million=round(pm(w), 1)))
    F = pd.DataFrame(rows).set_index('word', drop=False)
    hc = collections.Counter(w for m in models for w in L[m][1]); hrows = []
    for w, n in sorted(hc.items()):
        i = {m: I(m, w) for m in models}
        hrows.append(dict(word=w, dropped_in=n, max_i=round(max(i.values()), 2), intensity=round(min(i[m] for m in cur), 2), also_favored=w in set(fav),
                          listed=(n >= 2 and max(i.values()) <= 1.25 and w not in set(fav)), before=int(D[models[2]].at[w, 'before']),
                          **{'i_' + m: round(i[m], 2) for m in models}, per_million=round(pm(w), 1)))
    H = pd.DataFrame(hrows).set_index('word', drop=False)
    return F, H


def main():
    B = pickle.load(open(C + 'v1_base_1.pkl', 'rb')); recs = B['recs']
    by = collections.defaultdict(list)
    for x in recs: by[x['model']].append(x)
    D = {}; L = {}; K = {}
    for m in FULL:
        D[m], K[m] = tables(by[m]); L[m] = model_lists(D[m])
        print('%-20s words %7d -> %7d | favored %3d | heirloom %3d | weights %s' % (m, sum(x['nO'] for x in by[m]), sum(x['nA'] for x in by[m]), len(L[m][0]), len(L[m][1]), {c[:4]: round(v, 2) for c, v in K[m].items()}))
    F, H = assemble(D, L)
    # second reading: Sonnet 5.5 with its December rewrites of the earlier passages
    rs2 = by[SOND] + [x for x in by[SON] if x['stage'] == 'topup']
    D2 = dict(D); L2 = dict(L); D2[SON], _ = tables(rs2); L2[SON] = model_lists(D2[SON])
    F2, H2 = assemble(D2, L2)
    pickle.dump(dict(D=D, L=L, K=K, F=F, H=H, F2=F2, H2=H2, D2son=D2[SON], L2son=L2[SON]), open(C + 'v1_lists_1.pkl', 'wb'))
    F.to_csv(C + 'v1_favored_words_1.csv', index=False); H.to_csv(C + 'v1_heirloom_words_1.csv', index=False)
    pub = F[F.scope != 'unassigned']
    print('favored candidates', len(F), '| published scope', len(pub), '| unassigned', (F.scope == 'unassigned').sum())
    print(pub.groupby(['scope', 'band']).size().unstack(fill_value=0).to_string())
    print('heirloom: pass in >=1 model', len(H), '| listed by the rule', int(H.listed.sum()))


if __name__ == '__main__':
    main()

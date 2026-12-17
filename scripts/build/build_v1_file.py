import os
"""Makeweight version 1: stage D. Apply the review of 16 December 2026 and write the candidate file.

Input: the pre-review rows (stage C plus the removals approved before the review sheet)
and the decisions Mark made in the sheet "Makeweight version 1 review of new and changed rows".
Output: favored_and_heirloom_v1_candidate.csv / .json in the results folder.
"""
import pickle, json, csv, collections, hashlib

C = os.environ.get('MAKEWEIGHT_WORK', 'work') + '/'   # private working folder (passages, rewrites, caches)
R = os.environ.get('MAKEWEIGHT_RESULTS', 'results') + '/'   # run results and output files
# Decisions read from the review sheet at its revision 6.
REMOVE = {'participant': 'topic word: 41% of added uses from one document',
          'attempt': 'stiff word, not to be restored', 'basis': 'stiff word, not to be restored',
          'highly': 'stiff word, not to be restored', 'provide': 'stiff word, not to be restored'}
ALTS = {'backing': ['support'], 'renowned': ['famous'], 'assert': ['claim'], 'journey': ['trip'], 'comparable': ['similar'],
        'pledge': ['promise'], 'plenty': ['lot'], 'seize': ['take'], 'heading': ['go'], 'toward': ['to'],
        'handle': [], 'steer': [], 'across': [], 'afterward': [], 'aim': ['hope', 'try'], 'objective': ['goal'],
        # after the editing check of 16 December: "provide" is a stiff word and misfired there
        'offer': ['have', 'be', 'give']}


def main():
    P = pickle.load(open(C + 'v1_rows_prereview_1.pkl', 'rb')); rows = P['rows']
    old = {x['word']: x for x in json.load(open(R + 'favored_and_heirloom.json'))['words']}
    out = []; removed = dict(P['REM_F']); removed.update(P['REM_H']); removed.update(REMOVE)
    T = pickle.load(open(C + 'v1_forms_1.pkl', 'rb'))['table']   # figures as last counted on the listed forms
    for r in rows:
        if r['word'] in REMOVE: continue
        k = 'accord' if r['word'] == 'according' else r['word']; t = T.loc[k]
        moved = [x for x in ('forms', 'intensity', 'band', 'scope') if r['type'] == 'favored' or x in ('forms', 'intensity') if str(r[x]) != str(t[x]) and not (x == 'intensity' and abs(float(r[x]) - float(t[x])) < 1e-9)]
        if moved: print('refreshed from the forms count:', r['word'], {x: (r[x], t[x]) for x in moved})
        r = dict(r, forms=t['forms'], intensity=t['intensity'], **({'band': t['band'], 'scope': t['scope']} if r['type'] == 'favored' else {}))
        w = dict(word=r['word'], type=r['type'], forms=r['forms'].split(), part_of_speech=r['part_of_speech'], per_million=float(r['per_million']), intensity=float(r['intensity']))
        if r['type'] == 'favored':
            have = {a['word']: a for a in r['_alts']}
            if r['word'] in ALTS:
                alts = []
                for a in ALTS[r['word']]:
                    assert a in have, (r['word'], a)
                    alts.append(have[a])
            else:
                alts = list(r['_alts'])
            w.update(band=r['band'], scope=r['scope'], alternatives=alts, note='As in "according to".' if r['word'] == 'according' else '')
        else:
            w.update(note='')
        out.append(w)
    fav = [w for w in out if w['type'] == 'favored']; hei = [w for w in out if w['type'] == 'heirloom']
    # checks
    forms = collections.Counter(f for w in out for f in w['forms']); assert not [f for f, n in forms.items() if n > 1]
    favf = {f for w in fav for f in w['forms']}; heif = {f for w in hei for f in w['forms']}; alts = {a['word'] for w in fav for a in w['alternatives']}
    assert not favf & heif and not favf & alts, (favf & heif, favf & alts)
    assert all(w['word'] in w['forms'] for w in out) and len({w['word'] for w in out}) == len(out)
    assert all(w['intensity'] >= 2 for w in fav) and all(w['intensity'] <= 0.75 for w in hei)
    assert all(w['band'] in ('strong', 'moderate') and w['scope'] in ('common', 'classic') for w in fav)
    out.sort(key=lambda w: (w['type'] != 'favored', w.get('scope', '') != 'common', w.get('band', '') != 'strong', -w['intensity'] if w['type'] == 'favored' else w['intensity'], w['word']))
    # The "about" block and the row keys follow the Data model tab of the protocol.
    about = collections.OrderedDict([
        ('name', 'Makeweight favored and heirloom words'), ('version', '1.0'), ('date', '2026-12-16'),
        ('language', 'American and general internet English, 1990 to 2022'),
        ('measured_with', 'Rewrite this in your own words. Return only the revised text.'),
        ('models_current', ['claude-sonnet-5-5', 'gemini-4-hydrogen', 'gpt-6.2-sol']), ('models_older', ['gpt-4.1']),
        ('heirloom_floor_per_million', 50), ('license', 'CC BY 4.0'), ('url', 'https://github.com/mfellows1/makeweight')])
    for w in out:
        if w['type'] == 'heirloom':
            note = w.pop('note'); w.update(band='', scope='', alternatives=[], note=note)
    json.dump({'about': about, 'words': out}, open(R + 'favored_and_heirloom_v1_candidate.json', 'w'), indent=2, ensure_ascii=False)
    with open(R + 'favored_and_heirloom_v1_candidate.csv', 'w', newline='', encoding='utf-8') as f:
        wr = csv.writer(f); wr.writerow(['word', 'type', 'forms', 'part_of_speech', 'per_million', 'intensity', 'band', 'scope', 'alternatives', 'note'])
        for w in out:
            wr.writerow([w['word'], w['type'], ' '.join(w['forms']), w['part_of_speech'], w['per_million'], w['intensity'], w.get('band', ''), w.get('scope', ''), ' '.join(a['word'] for a in w.get('alternatives', [])), w['note']])
    norm = '\n'.join('|'.join([w['word'], w['type'], ' '.join(w['forms']), w.get('band', ''), w.get('scope', ''), ' '.join(a['word'] for a in w.get('alternatives', []))]) for w in out)
    pickle.dump(dict(words=out, removed=removed), open(C + 'v1_candidate_1.pkl', 'wb'))
    print('favored', len(fav), dict(collections.Counter((w['scope'], w['band']) for w in fav)), '| heirloom', len(hei), '| forms', sum(len(w['forms']) for w in out))
    print('alternatives', sum(len(w['alternatives']) for w in fav), 'on', sum(1 for w in fav if w['alternatives']), 'words', dict(collections.Counter(a.get('basis', '?') for w in fav for a in w['alternatives'])))
    print('fingerprint', hashlib.sha256(norm.encode()).hexdigest()[:16])
    print('vs provisional: favored kept', len({w['word'] for w in fav} & {k for k, v in old.items() if v['type'] == 'favored'}), '| heirloom kept', len({w['word'] for w in hei} & {k for k, v in old.items() if v['type'] == 'heirloom'}))


if __name__ == '__main__':
    main()

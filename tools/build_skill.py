"""Build the Makeweight skill from the published prompt and word file.

The skill holds the same content, in the same order, as the message used in the
editing tests: the standard prompt, then the word list, cut to the six columns
that the prompt names. Nothing is typed by hand
into SKILL.md; run this again whenever the prompt or the file changes.

    python tools/build_skill.py
"""
import csv, io, json, os, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT = os.path.join(HERE, 'prompt', 'standard_prompt.txt')
WORDS_CSV = os.path.join(HERE, 'favored_and_heirloom.csv')
WORDS_JSON = os.path.join(HERE, 'favored_and_heirloom.json')
OUT_DIR = os.path.join(HERE, 'skills', 'makeweight')
NAME = 'makeweight'
SKILL_COLUMNS = ['type', 'forms', 'band', 'scope', 'alternatives', 'note']


def main():
    prompt = open(PROMPT, encoding='utf-8').read().strip()
    words = open(WORDS_CSV, encoding='utf-8-sig').read().replace('\r\n', '\n').strip()
    about = json.load(open(WORDS_JSON, encoding='utf-8'))['about']
    rows = list(csv.DictReader(io.StringIO(words)))
    # The skill carries only the columns the prompt names. The four it leaves out (word, part_of_speech,
    # per_million, intensity) are never read by the editor; the published CSV and JSON keep them.
    buf = io.StringIO(); wr = csv.writer(buf, lineterminator='\n'); wr.writerow(SKILL_COLUMNS)
    for r in rows: wr.writerow([r[c] for c in SKILL_COLUMNS])
    words = buf.getvalue().strip()
    named = set(re.findall(r'"([a-z_]+)"', open(PROMPT, encoding='utf-8').read())) & set(rows[0].keys())
    assert named <= set(SKILL_COLUMNS), named - set(SKILL_COLUMNS)   # every column the prompt names is kept
    assert all(r['forms'].split()[0] == r['word'] for r in rows)        # so dropping "word" loses nothing
    nf = sum(r['type'] == 'favored' for r in rows); nh = sum(r['type'] == 'heirloom' for r in rows)
    version, date = about['version'], about['date']
    # Claude's help pages cap a custom skill's description at 200 characters and warn about unusual
    # characters, so this is short and plain. The version and date are stated in the body.
    description = ("Tones down words that AI writing tools over-use in a draft, using the Makeweight measured word list. "
                   "Use when asked to tone down or replace overused AI vocabulary, or when Makeweight is named.")
    assert len(description) <= 200 and not re.search(r'["\':#]', description) and re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', NAME) and len(NAME) <= 64
    body = '''# Makeweight

This skill edits a draft so that it leans less on words AI tools over-use. The word list was measured by
testing: %d favored words and %d heirloom words, version %s, dated %s. Source: %s. License: %s.

## How to use this skill

1. The user's request and draft take the place of the note below. In that note, "I", "my" and "me" mean the user,
   and "the attached file" is the word list at the end of this skill. The list holds the six columns the note
   uses; the full file, with each word's figures, is at the source given above.
2. If the user has not given a draft, ask for it and do nothing else.
3. Carry out the note exactly as written. Do not add steps of your own, and do not rewrite the draft beyond it.
4. The classic rows are used only if the user's message contains the sentence
   "This draft may contain classic AI vocabulary". Do not ask about it and do not assume it.
5. After the CHANGES list, add one last line: "Word list: Makeweight version %s, %s."
6. This skill cannot show who wrote a text. If asked whether a text was written by AI, say that it cannot tell.

## The note to carry out

%s

## The word list

FILE favored_and_heirloom.csv:

```csv
%s
```
''' % (nf, nh, version, date, about['url'], about['license'], version, date, prompt, words)
    # Frontmatter is kept to the two fields every app requires.
    front = '---\nname: %s\ndescription: %s\n---\n\n' % (NAME, description)
    text = front + body
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, 'SKILL.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    # checks: the tested content is inside, unchanged
    assert prompt in text and words in text and os.path.basename(OUT_DIR) == NAME
    print('SKILL.md: %d lines, %d characters, description %d characters' % (text.count('\n'), len(text), len(description)))


if __name__ == '__main__':
    main()

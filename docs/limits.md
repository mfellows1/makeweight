# Limits and compromises

This page lists what version 1.0 does not show, and where a choice fell short of the ideal. It is meant to be read before you rely on the list.

## What the list cannot do

- **It cannot show who wrote a text.** People used every listed word before AI tools existed. A text full of favored words may be entirely human, and an AI text may contain none.
- **It is a reading on one date.** The rewrites were made from December 12 to 16, 2026. Favorite words changed between model versions in our tests of older models, so the list will age.
- **It covers single words only.** Phrases such as "serves as", sentence rhythm, punctuation and paragraph shape are not measured.
- **It covers one kind of English:** American and general internet English, 1990 to 2022.
- **It measures rewriting, not drafting.** We assume a model drafting from scratch favors the same words as one rewriting. That assumption has not been tested.
- **It measures one instruction.** In an early test, a light-edit instruction and the "own words" instruction agreed only weakly on which words grew.

## What the figures depend on

- **The mix of writing.** A word's intensity is an average over five kinds of text. Models barely raise words such as "according", "currently" and "specific" in news and academic writing, where people already use them often. Those words were in an earlier, web-heavy draft of the list and left when the corpus was balanced.
- **Moderate words are soft.** When the corpus grew from about 350,000 to 500,000 words, 76 of 90 strong words stayed on the list, but only 38 of 68 moderate ones. Treat a moderate row as a lean, not a finding.
- **Rare words rest on few uses.** A word needs only 6 uses after rewriting in each half to qualify. The evidence file shows the counts behind each row.
- **Heirloom words below the frequency floor are not tested.** A plain word's absence from the list does not mean the tools keep it.

## Compromises

- **One rule was changed after results were seen.** "Common" first required a word to double in all four models. That left out 14 words that every current model at least doubles, because the older GPT-4.1 fell just short ("roughly" at 1.97). The rule now requires the three current models only. Those 14 rows rest on a choice made with the data in view.
- **The classic rule names a retiring model.** GPT-4.1 is withdrawn on January 14, 2027. Version 1.0 stands as a dated reading, and a later version must restate the rule.
- **Journalism leans on one source.** Wikinews supplies 341 of 598 journalism passages.
- **One collection supplies a third of the corpus.** MASC provides 1,004 of 3,008 passages, with up to 15 passages from one document, so there are fewer distinct writers than the passage count suggests.
- **Fiction is under target,** at 8.6% against 10%.
- **Academic passages are cleaned text,** with citations removed, not verbatim.
- **A few rows are set by hand.** Word class or forms were fixed by a person where the automatic tagging misled, and some rows were removed in review as topic words or as too stiff to restore. Each is recorded.
- **Not every figure was fixed in advance.** Thresholds were set before the full corpus was run, but they were informed by earlier, smaller runs on part of the same text.

## Limits of the editing prompt

- **Tested on news and advice writing only,** one edit per draft, with three editing models. Fiction, academic writing and long documents are untested.
- **Tested at one strength.** There is no tested light or heavy version.
- **Not perfect.** In the last check, three of 115 replacements were questionable: one read clumsily, one changed a stated fact, and one dropped a word that carried meaning. Read the change list.
- **It can touch human writing.** With the classic sentence added, 8 of 40 human originals had at least one word changed.
- **One instruction is barely tested.** The sentence telling the editor to match only the exact forms listed had a single test case.
- **The skill was tested less than the prompt.** See [Install the skill](skill.md).

## Mistakes found and corrected

- **A false alarm about model drift.** A check on 50 passages suggested Claude Sonnet 5.5 had shifted during December. A full rerun of 2,179 passages showed it had not (11.77 against 11.71 listed words per 1,000). A 50-passage check is too small for this purpose.
- **Three heirloom figures were recounted** after a final audit found they had been counted with forms that the review had removed.
- **An early restoration design was dropped.** The first aim was to pair each favored word with the word it displaced. Tests showed that could not be measured reliably, so the list records intensity alone.

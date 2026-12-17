# Method

This page says how version 1.0 was made, in enough detail to repeat it. The scripts are in [`scripts/`](../scripts/). What fell short of the ideal is in [Limits and compromises](limits.md).

## In brief

1. Collect passages written by people before AI writing tools were in wide use.
2. Ask each model to rewrite every passage in its own words.
3. Count each word before and after.
4. Keep a word only if the pattern repeats in two separate halves of the documents.
5. Have a person read the rows.
6. Test the editing prompt on text it has not seen.

## The text

- **Scope:** American and general internet English, written from 1990 to November 30, 2022.
- **Size:** 3,008 passages of 150 to 250 words, 501,964 words in all, from 1,326 documents.
- **Five categories,** with target shares chosen to favor everyday writing:

| Category | Target | Actual | Passages |
| --- | --- | --- | --- |
| Web | 25% | 26.4% | 820 |
| Correspondence | 25% | 25.1% | 775 |
| Academic | 20% | 19.9% | 558 |
| Journalism | 20% | 20.0% | 598 |
| Fiction | 10% | 8.6% | 257 |

- **Halves:** every document is assigned to half A or half B. No document is split between them.
- **Nothing from the corpus is published.** The sources are named in [Sources](sources.md).

## The rewriting

Each passage was sent on its own, with no system prompt and no description of the project, under one instruction:

> Rewrite this in your own words. Return only the revised text.

| Model | Setting | Role |
| --- | --- | --- |
| Claude Sonnet 5.5 | default (no thinking setting sent) | current |
| Gemini 4 Hydrogen | thinking level low | current |
| GPT-6.2 Sol | reasoning effort low | current |
| GPT-4.1 (snapshot of April 14, 2025) | default | older |

The rewrites were made through each company's API between December 12 and 16, 2026. Claude Sonnet 5.5 was run twice on the earlier passages; only the December 16 run is counted, and the two runs agree (see [Limits](limits.md)).

## The counting

Text is lower-cased, contractions are expanded, and each spelling is grouped under a base word with the `simplemma` library. Five spellings that the library files under the wrong word are counted as their own words: span, bare, opera, lay and yours.

For each model, each word has a count before (in the originals) and after (in that model's rewrites).

## The tests

**Favored.** A word passes for a model if, in each half separately:

- it appears at least 6 times after rewriting,
- it appears at least twice as often after as before,
- it is added in at least 2 documents, and
- the rise is beyond chance (one-sided binomial test, p below 0.05),

and, over both halves, it is added in at least 5 documents and at least 2 categories. A word is a candidate if it passes for at least one of the four models.

**Heirloom.** A word passes for a model if, in each half separately, it appears at least 15 times before, no more than 0.67 times as often after, and the fall is beyond chance (p below 0.05), and it is at least as common as 50 uses per million words in general English. A word is listed if it passes for at least two of the four models, and no model raises it above 1.25 times.

## Forms, word class and figures

Every text is tagged for part of speech. A favored row lists the regular forms of the word class in which the current models raise the word. A form with at least 10 uses in the originals that does not rise is left out. An heirloom row lists the word and those forms, with at least 10 uses, that fall. A few rows have their word class or forms set by hand; the list is in `build_v1_forms.py`.

All published figures are then recounted on the listed forms only. The intensity weights each category by its target share.

## Scope and band

- **Common:** the word at least doubles in all three current models.
- **Classic:** it at least doubles in Gemini 4 Hydrogen and GPT-4.1, and is not common.
- A candidate that fits neither is not published.
- **Strong:** intensity of 4 or more in the current model where the rise is strongest, and at least 3 in each half. **Moderate:** otherwise.

## Alternatives

Where a model put a favored word in the same position as a single original word, that original word is recorded. It is offered as an alternative if it was seen at least 5 times, is an everyday word, shares a word class with the favored word, and is not itself a favored candidate. A person approved each one and added a few.

## Review by a person

Mark Fellows read the rows. He removed words that reflected a topic or one narrow kind of document, removed heirloom words too stiff to be worth restoring, and approved or removed each alternative. Every removal is recorded with its reason.

## The editing test

The prompt was tested on 120 passages held out of the corpus, from news and advice writing. Each was drafted by four models, and the drafts and the human originals were edited by three models.

- **Two full runs on a provisional file** (840 edits each). The first prompt changed 95% of strong words and produced clumsy sentences. It was revised so the editor may keep a word that is the exact one needed, and the second run changed 65%.
- **A check on the version 1.0 candidate** (280 edits of 40 passages). Of 145 strong words in AI drafts, 99 were changed (68%). Edited drafts held 0.47 to 2.17 strong words per 1,000, against 0.45 in the human originals counted on the common rows and 1.79 counted with the classic rows as well. No change fell outside a listed word, no favored word was put in, and no heirloom word was changed. Three of 115 replacements were questionable.

## Checks

- The pipeline was rebuilt for the full corpus and reproduces the earlier list exactly on the earlier data.
- A second word-grouping method found no listed form filed under the wrong word.
- The evidence file reproduces every intensity, band and scope in the word list.

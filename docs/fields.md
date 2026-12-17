# Fields

The word list is published as `favored_and_heirloom.csv` and `favored_and_heirloom.json`. Both hold the same 210 rows in the same order. Every row has the same fields.

## The word list

| Field | Meaning |
| --- | --- |
| `word` | The base form of the word. |
| `type` | `favored`: models use the word far more than the original writers did. `heirloom`: an everyday word that models tend to drop. |
| `forms` | The exact spellings this row covers. In the CSV they are separated by spaces; in the JSON they are a list. A spelling that is not listed is not covered. |
| `part_of_speech` | The word class in which the pattern shows, set from tagged usage. Two classes are separated by a semicolon. |
| `per_million` | How common the word is in general English, in uses per million words, from the `wordfreq` library. It is context, not a measurement of ours. |
| `intensity` | For a favored word: uses after rewriting divided by uses before, in the current model where the rise is strongest. 4.0 means four times as often. For an heirloom word: the same ratio in the current model that drops it most. 0.40 means 40% as often. |
| `band` | Favored rows only. `strong`: intensity of 4 or more overall and at least 3 in each half of the documents. `moderate`: otherwise. |
| `scope` | Favored rows only. `common`: the word at least doubles in all three current models. `classic`: it at least doubles in Gemini 4 Hydrogen and GPT-4.1 and is not common. |
| `alternatives` | Favored rows only. Plainer words that can stand in. In the JSON each has a `basis`: `observed` means original writers used it where a model put the favored word, with `times_seen` giving how often; `reviewer` means a person added it. Many rows have none. |
| `note` | A usage note for the row. Empty in version 1.0. |

In an heirloom row, `band` and `scope` are empty and `alternatives` is an empty list.

## The JSON header

| Field | Meaning |
| --- | --- |
| `name`, `version`, `date` | What this file is and when the reading was taken. |
| `language` | The kind of English measured. |
| `measured_with` | The exact instruction given to each model. |
| `models_current` | The three current models. They set the `common` scope and the published intensity. |
| `models_older` | GPT-4.1, which with Gemini 4 Hydrogen sets the `classic` scope. |
| `heirloom_floor_per_million` | Heirloom words must be at least this common in general English. |
| `license`, `url` | Terms of use and where the file lives. |

## The evidence file

`evidence/favored_and_heirloom_evidence.csv` has four rows for each listed word, one per model. It holds counts only.

| Field | Meaning |
| --- | --- |
| `word`, `type` | As in the word list. |
| `model` | The model whose rewrites were counted. |
| `before`, `after` | Uses of the row's listed forms in the original passages and in that model's rewrites of them. |
| `intensity_weighted` | `after` divided by `before`, with each category of writing weighted by its target share. A `before` of zero is treated as 0.5 for a favored word and 1 for an heirloom word. |
| `before_half_A`, `after_half_A`, `before_half_B`, `after_half_B` | The same counts in each half of the documents. |
| `before_web` ... `after_fiction` | The same counts in each of the five categories. |

Every intensity, band and scope in the word list can be recomputed from this file.

## Rules for tools that use the list

1. **Match exact forms.** A row covers only the spellings in `forms`. Some forms are left out on purpose, because they do not rise.
2. **A listed word is not a banned word.** Each is a good word in the right place. Offer a change; do not force one.
3. **Never offer a favored word as a replacement.**
4. **Do not score a text.** The list cannot show who wrote something, and it must not be used as a detector.
5. **State the version and date** of the list you used.

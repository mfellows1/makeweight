# Makeweight

AI writing tools have favorite words. When they write or rewrite, they reach for some words far more often than people do, such as "alongside", "meanwhile" and "roughly", and they quietly drop plain ones people use every day, like "very", "a lot" and "perhaps".

Makeweight measures this by testing what the tools actually do. The result is one dated list: the words AI over-uses, with a score for how strongly, and the everyday words it pushes aside. After an AI tool has helped with something you wrote, you can run one more quick step that tones down its favorites and gives plainer words a fair chance.

**Version 1.0, measured December 12 to 16, 2026.** 165 favored words and 45 heirloom words.

## Two ways to use it

- **Attach and paste.** Attach the word list to a chat, paste the editing prompt and add your draft. This works in any AI chat app that takes a file, and needs no setup. The three steps are below.
- **Install the skill.** Claude and Gemini can load Makeweight as a skill, so it is there whenever you ask for it. See [Install the skill](docs/skill.md).

Both use the same word list and the same instructions, and give the same kind of result.

## Attach and paste: three steps

Use these steps in any AI chat app that lets you attach a file.

1. **Download the word list:** [`favored_and_heirloom.csv`](favored_and_heirloom.csv).
2. **Start a new chat** in your AI app and attach that file.
3. **Paste the editing prompt** from [`prompt/standard_prompt.txt`](prompt/standard_prompt.txt), then paste your draft underneath it, and send.

You get back two things:

- **EDITED DRAFT:** your text with some over-used words swapped for plainer ones.
- **CHANGES:** a list of every listed word it found, marked CHANGED or KEPT, with a one-line reason.

Nothing else in your draft should change. If something else did, the change list will not account for it, and you can ask the app to undo it.

### If your draft came from Gemini or an older AI tool

Add this sentence on its own line above your draft:

> This draft may contain classic AI vocabulary.

It switches on a second set of words that Gemini and older tools favor, such as "additionally", "ultimately" and "vibrant". Current Claude and ChatGPT models use these less, so they are off unless you ask.

## An example

This example was written by hand for this page to show the idea. It is not output from a model.

**Before**

> The new schedule is genuinely straightforward. Roughly half the team will work alongside the night crew for the first week.

**After**

> The new schedule is really simple. About half the team will work with the night crew for the first week.

**Changes**

> CHANGED genuinely to really: says the same thing more plainly.
> CHANGED straightforward to simple: the listed alternative fits.
> CHANGED Roughly to About: the listed alternative fits.
> CHANGED alongside to with: the listed alternative fits.

## What is in the list

Each row is one word.

| Kind of row | What it means | Examples |
| --- | --- | --- |
| Favored, common | Every current tool we tested at least doubles it | reshape, intricate, genuinely, alongside, roughly |
| Favored, classic | Gemini and older tools at least double it | famously, prioritize, vibrant, navigate, additionally |
| Heirloom | An everyday word the tools tend to drop | very, perhaps, stuff, a lot, pretty |

Favored words are marked **strong** or **moderate**. The prompt swaps a strong word where a plainer one says the same thing, and leaves a moderate word alone the first time it appears.

Every word on the list is a good word in the right place. The aim is to tone down over-use, not to ban anything. In our tests the editors kept about a third of the strong words they found, because those words were the exact ones needed.

## What it is not

- **It is not an AI detector.** These lists cannot show who wrote a given text. People used every one of these words before AI tools existed.
- **It does not score your writing.** There is no number for how "AI" a text is.
- **It is not permanent.** The tools' favorites change when new versions come out. This list is a reading taken on a stated date.

More in [Limits and compromises](docs/limits.md).

## How it was made

We gave four AI models about 3,000 passages written by people between 1990 and November 2022, before these tools were in wide use, and asked each model to rewrite every passage in its own words. Then we counted which words became more common and which faded. A word made the list only if the pattern showed up twice, in two separate halves of the documents. A person then read the rows and removed words that reflected a topic more than a habit.

The editing prompt was tested the same way, on drafts it had never seen and on human writing no AI had touched. Edited AI drafts came out at or near the rate at which people use these words.

The full account is in [Method](docs/method.md).

## For developers

| File | What it holds |
| --- | --- |
| [`favored_and_heirloom.json`](favored_and_heirloom.json) | The list with a header and structured alternatives |
| [`favored_and_heirloom.csv`](favored_and_heirloom.csv) | The same rows as a table |
| [`evidence/favored_and_heirloom_evidence.csv`](evidence/favored_and_heirloom_evidence.csv) | Each word's counts for each model, by half and by category |
| [`prompt/standard_prompt.txt`](prompt/standard_prompt.txt) | The tested editing prompt |
| [`skills/makeweight/SKILL.md`](skills/makeweight/SKILL.md) | The skill, generated from the prompt and the list |
| [`scripts/`](scripts/) | Every script used to run the models and build the list |

Start with [Fields](docs/fields.md) for what each column means, then [Method](docs/method.md) and [Sources](docs/sources.md). Changes between versions are in the [changelog](CHANGELOG.md).

Two rules if you build on the list: match the exact forms listed, and treat a listed word as a candidate to reconsider, never as a banned word.

## Author and how AI was used

Makeweight is by Mark Fellows.

Mark designed and directed the project. He set its scope and rules, made every decision recorded in the method and limits pages, and reviewed the word rows before publication.

Claude, an AI model made by Anthropic, was used throughout as a working assistant. It wrote the scripts, ran the analysis, drafted the documents in this repository, including this page, and audited the files. Gemini was used for early surveys of possible text sources. The measurements themselves are rewrites produced by four AI models, which is the subject of the study.

Mistakes found along the way, and choices that fell short of the ideal, are recorded in [Limits and compromises](docs/limits.md).

## License and citation

The word lists and documents are licensed under [CC BY 4.0](LICENSE): you may use and adapt them, including commercially, if you give credit. The scripts in `scripts/` and `tools/` are under the [MIT license](scripts/LICENSE).

To cite: Mark Fellows, *Makeweight: favored and heirloom words*, version 1.0, December 16, 2026, https://github.com/mfellows1/makeweight. A machine-readable citation is in [`CITATION.cff`](CITATION.cff).

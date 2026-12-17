# Install the skill

A skill is a small file of instructions that a chat app loads when you ask for it. The Makeweight skill holds the editing prompt and the word list together, so you do not have to attach or paste anything. You give it a draft and it does the same edit as the [three steps on the front page](../README.md).

The skill works in Claude and in Gemini. Both were tested as installed (see [How it was tested](#how-it-was-tested)).

## Install it

The steps are the same in Claude and in Gemini.

1. Download [`SKILL.md`](../skills/makeweight/SKILL.md). On its GitHub page, use the download button at the top right of the file.
2. Start a new chat and attach the file.
3. Write: "Install the attached skill at the account level." Then send.

The app saves the skill, and Makeweight is then available in your later chats. This is how the skill was installed for the test described below.

**If that does not work.** Both apps also let you add a skill by hand from their settings. Those menus change often, so this page does not list them. Search the app's own help pages for "upload a skill". In Claude, skills also need the setting "Code execution and file creation" turned on.

## Use it

Start a new chat and write:

> Please edit this draft with the Makeweight skill.

Then paste your draft below that line and send.

To also tone down the words that older AI models favored, add this sentence to your message:

> This draft may contain classic AI vocabulary.

## What you get back

- **Your draft, edited.** Only listed words are touched. A strongly favored word is swapped for a plainer one, or kept if it is the exact word for the meaning. A mildly favored word is left alone the first time it appears.
- **A list of changes.** Each line names a word that was changed or kept, and says why.
- **A last line with the list's version and date:** "Word list: Makeweight version 1.0, 2026-12-16."

The skill cannot tell you who wrote a text, and it will say so if asked.

## Updating

An installed skill does not update itself. The last line of every reply shows which list your copy holds. When a newer version is published here, remove the old skill in your app and install the new file.

## How it was tested

On December 17, 2026, the skill was installed in each app and given the same ten texts: six AI drafts, two more AI drafts with the classic sentence added, and two texts written by people. Each reply was compared by script with its source text and with the word list. The bar was set before the test.

| Check | Claude (Sonnet 5.5, Medium) | Gemini (Hydrogen, Medium) |
|---|---|---|
| Every change is on a listed strong word in scope | 10 of 10 | 10 of 10 |
| No favored word put in | 10 of 10 | 10 of 10 |
| No heirloom word changed | 10 of 10 | 10 of 10 |
| Mildly favored words left alone on first use | 10 of 10 | 10 of 10 |
| Classic sentence kept out of the edited draft | 2 of 2 | 2 of 2 |
| Classic rows used only when the sentence is present | 10 of 10 | 10 of 10 |
| Closing line with version and date | 10 of 10 | 10 of 10 |
| Change list matches the actual changes | 10 of 10 | 10 of 10 |
| Strong words changed, of 21 in the texts | 13 | 17 |
| Texts written by people (2) | both unchanged | one unchanged; one strong word changed in the other |

Both apps passed. Gemini changed more words than Claude did. Claude more often kept a strong word as the exact word for the meaning. Both are within what the prompt allows.

**This is a small test.** It is ten texts, 21 strong words, one model in each app and one account. It shows that the installed skill behaves as the prompt does. It does not measure a rate, and it says nothing about other models in those apps. The prompt itself was tested more widely, on 280 edits (see [Method](method.md)).

One difference from the prompt test: the skill carries a shorter copy of the word list, with only the six columns the instructions use (type, forms, band, scope, alternatives, note). The rows are the same. The full file, with each word's figures, is [`favored_and_heirloom.csv`](../favored_and_heirloom.csv).

## For developers

`SKILL.md` is generated from [`prompt/standard_prompt.txt`](../prompt/standard_prompt.txt) and the CSV by [`tools/build_skill.py`](../tools/build_skill.py), so the skill and the prompt cannot drift apart. It follows the open skill format: a folder named `makeweight` holding one `SKILL.md`, with a name and a description in its header and no scripts.

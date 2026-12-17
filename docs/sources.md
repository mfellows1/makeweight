# Sources

The corpus is 3,008 passages of human writing, 501,964 words, from the collections below. **No passage and no model rewrite is published here.** Some of the text is under copyright or under licenses that do not allow redistribution, and the project's rule is simpler than sorting it case by case: nothing from the corpus is published, and every source is named.

Counting words in a text records facts about the text. It does not reproduce the writing.

## Collections

| Collection | What it is | Passages | Words |
| --- | --- | --- | --- |
| MASC | The Manually Annotated Sub-Corpus of the Open American National Corpus: blogs, essays, newspaper text, letters, email, travel guides, fiction and more | 1,004 | 159,677 |
| EWT | The English Web Treebank: weblogs, question-and-answer posts, newsgroups, email and reviews | 741 | 118,459 |
| GUM | The Georgetown University Multilayer corpus: interviews, biographies, academic and textbook writing, essays, news, travel writing, fiction and letters | 431 | 69,103 |
| Wikinews | News articles from the Wikimedia news site | 341 | 59,191 |
| OpenStax | Sections of 12 open textbooks | 149 | 29,136 |
| eLife | 70 open-access research papers | 140 | 29,113 |
| Stack Exchange | Answers from question-and-answer sites, one passage per answer | 136 | 24,611 |
| Project Gutenberg | 19 modern works of fiction donated by their authors, first published 1991 to 2011 | 66 | 12,674 |

## By category

| Category | Collections | Passages | Words |
| --- | --- | --- | --- |
| Web | MASC, EWT, GUM | 820 | 132,320 |
| Correspondence | EWT, MASC, Stack Exchange, GUM | 775 | 126,040 |
| Academic | OpenStax, eLife, MASC, GUM | 558 | 100,105 |
| Journalism | Wikinews, MASC, GUM | 598 | 100,376 |
| Fiction | MASC, Project Gutenberg, GUM | 257 | 43,123 |

## How the text was gathered

- **Free sources only,** obtained from each project's own downloads or public archives.
- **Site terms respected.** Sources whose terms or robots file forbid automated collection were left out. One open-access book site was dropped after it refused scripted downloads.
- **Dates checked.** Every passage was written between 1990 and November 30, 2022.
- **Drawn by a seeded script,** so the same draw can be repeated: `scripts/build/draw_topup.py` for the passages added in December 2026.
- **Academic passages are lightly cleaned.** Citations and cross-references are removed from eLife and OpenStax text, and a passage with a hole left by a removed reference is not drawn.

## The editing-test passages

The editing prompt was tested on 120 further passages from Wikinews and from Stack Exchange answers on cooking, parenting and interpersonal questions. None shares a document, or a run of ten words, with the corpus.

## To repeat the work

The passage files are not distributed. To rebuild the corpus, obtain the collections above from their own sites and run the scripts. If you are a researcher and need the passage identifiers or the openly licensed pairs, open an issue.

# Kamus Ulun

A small **Banjarese (Banjar, Kuala dialect) dictionary and sentence explainer** that only answers from words a native Kuala speaker has verified, and says "I don't know" instead of guessing.

**Live demo:** https://saidrahadi98-sudo.github.io/kamus-ulun/ &nbsp;|&nbsp; Discord bot: `/arti` and `/terjemah`

![Discord bot: word lookup and sentence breakdown](docs/img/bot-demo.png)
![Website: word lookup](docs/img/website-cari-1.png)
![Website: sentence breakdown](docs/img/website-kalimat.png)
![Website: word list](docs/img/website-daftar.png)

<!-- screenshots: add docs/img/bot-arti.png, docs/img/bot-terjemah.png, docs/img/website.png (crop out your Discord display name) -->

## Why this exists

Banjarese has several dialects and very little written data. General-purpose language models tend to answer confidently anyway, mixing dialects (Hulu vs. Kuala) or inventing meanings. This project takes the opposite approach: a small dictionary where every meaning was checked by a real speaker of one dialect, and a bot that refuses to guess outside it.

## What it does

| | |
|---|---|
| `/arti kata` | Looks up one word. Shows the meaning, a usage note and an example, or explains why it can't answer. |
| `/terjemah kalimat` | Breaks a sentence into words using only verified meanings. If every word is known, an AI model (Gemini) writes one natural Indonesian sentence from those meanings; if any word is unknown, no AI is called and no translation is made. |
| Website | Static site with word lookup, sentence breakdown and the full word list. No AI and no API key in the browser. |

Example behaviour:

- `handak` returns "mau (Kuala, terverifikasi)".
- `gasan` (not yet in the dictionary) returns "belum ada di kamus ... saya tidak menebak" instead of a guess.
- `malam` returns "kata bahasa Indonesia, bukan kata khas Banjar (menurut penutur Kuala)".

## How it works

```
Mendeley Hulu corpus (CC BY 4.0)
        |  frequency-ranked candidate words (not assumed to be Kuala)
        v
speaker checks each word  ->  kamus.csv (verified yes/no, dialect, notes)
        |
        +--> lookup.py   exact match, known spelling variants, close-spelling suggestions
        +--> explain.py  word-by-word breakdown
        +--> translate.py  AI wording only if every word is verified, plus a guard
        +--> discord_bot.py (/arti, /terjemah)   export_web.py -> docs/ (website)
```

Design rules:

1. **Verified only.** A word is shown only if the Kuala speaker confirmed it. Draft meanings for unverified words are never displayed or exported to the website.
2. **Dialects are never mixed.** The seed data is Hulu dialect. Nothing counts as Kuala until the speaker confirms it. Indonesian words used in Kuala speech are labelled as such.
3. **Spelling suggestions are labelled as guesses** and show the meaning of the suggested word so a wrong guess is easy to spot.
4. **AI guard.** The model only receives verified meanings. Its answer is rejected if it contains more than one word that cannot be traced to those meanings, and the plain word-by-word result is shown instead.
5. **No leakage.** The test words and sentences were written separately and are never added to `kamus.csv`.

## Results

Test set: 30 words and 50 sentences written by the Kuala speaker, kept separate from the dictionary. Each row is one measured run (`eval/results/`).

| Run | Entries (verified) | Test words answered | Spelling guesses (right / wrong) | Words known in the 50 test sentences | Sentences fully known |
|---|---|---|---|---|---|
| baseline | 54 (54) | 4 / 30 | 0 / 7 | 37% | 0 / 50 |
| same words, old suggestions | 80 (78) | 4 / 30 | 0 / 7 | 42% | 1 / 50 |
| stricter suggestions | 80 (78) | 4 / 30 | 0 / 2 | 42% | 1 / 50 |
| more words | 102 (98) | n/a | n/a | 47% | 1 / 50 |
| more words | 129 (120) | 4 / 30 | 1 / 3 | 55% | 1 / 50 |


What the numbers say:

- **Coverage grows steadily with the dictionary**, roughly 5 points of known words per 25 added words.
- **Known words are accurate.** In the latest run, 111 of 124 known words have their meaning show up in the speaker's own Indonesian meaning. The check is rough (a synonym counts as a miss); on manual review nearly all misses were synonyms. One was a real error the evaluation exposed: `nyaman` was recorded as "enak" but also means "comfortable".
- **The honesty rule held.** The AI was never called for a sentence containing an unknown word.
- **Making suggestions stricter removed wrong guesses** (7 wrong to 2) without losing any correct answer.
- **The 30 test words did not improve** (4 / 30 in every run). They are rarer words than the frequency-ranked ones added, so reaching them needs a much larger dictionary.
- **Prefix and suffix handling was tested and skipped.** Rules for `ba-`, `ma-` and `-nya` would have recognised only 2 of the 120 unknown words in the test sentences, so adding more words was the better investment.

## Limitations

- **One speaker.** Every meaning was verified by one native Kuala speaker, who is also the author. There is no independent second check.
- **Small.** 129 entries, 120 verified. Only 1 of 50 test sentences is fully covered, because a single unknown word is enough to block a full explanation.
- **Self-written test set.** The same person built the dictionary and the test set. The no-leakage rule limits this, but it is not an independent benchmark.
- **AI wording is not scored.** Too few sentences are fully known to measure it, so the README makes no quality claim for it.
- **The Discord bot is online only while the program runs.**

## Run it yourself

Requirements: Python 3.10 or newer (developed on 3.14).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (it is git-ignored; never commit it):

```
DISCORD_TOKEN=...
GEMINI_API_KEY=...
GEMINI_MODEL=...
```

Then:

```powershell
python src\lookup.py          # word lookup in the terminal
python src\explain.py         # sentence breakdown (no AI)
python src\translate.py       # breakdown + AI wording
python discord_bot.py         # Discord bot (/arti, /terjemah)
python eval\testset_eval.py my_label      # word-level evaluation
python eval\sentence_eval.py my_label     # sentence-level evaluation
python src\export_web.py      # regenerate docs/kamus.json for the website
```

`data/kamus.csv` is committed, so everything above runs without the raw corpora or the speaker's sheets. Rebuilding it with `src\build_kamus.py` needs the speaker's answer sheets (`speaker/`), which are not published.

## Project layout

```
data/kamus.csv        verified dictionary (generated by src/build_kamus.py)
data/test_*.csv       speaker-written test words and sentences (never added to kamus.csv)
data/SOURCES.md       data sources and credits
src/                  lookup, explain, translate, build and export scripts
eval/                 evaluation scripts and measured results
docs/                 static website (GitHub Pages)
discord_bot.py        Discord bot
```

## Data and credits

Seed words come from the Hulu-Indonesian parallel corpus on Mendeley Data (CC BY 4.0). The `alkzzz/palui` dataset (CC BY 4.0) was used only to look for extra examples. Authors, links and licences are listed in [`data/SOURCES.md`](data/SOURCES.md). The raw corpora are not redistributed in this repository.

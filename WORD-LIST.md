# ₿lock Letters house dictionary

The game only reads docs/Block-Letters-Words.txt, with one uppercase entry per line. Keep both license notices with the data.

## What counts

This independent English list accepts 2–15 ASCII letters. It starts with 168,551 board-length entries from public-domain [ENABLE1](https://github.com/dolph/dictionary), then adds 181 distinct house entries and 15,265 screened additions from [SCOWL](https://github.com/en-wl/wordlist). The latter include 9,603 core spellings and 5,662 rarer entries cross-checked by word or base form against [Princeton WordNet 3.0](https://wordnet.princeton.edu/). A base-form match does not verify every inflection. The house list can include sensitive terms, variants, abbreviations or other words outside tournament rules.

The resulting 183,997 entries are independent of NWL2023. The review queue holds 56,648 additional spellings. The separately retained review artifacts document automatic additions and exclusions; house-edits.dat records editorial choices. Run make_review.py to regenerate the review CSVs. Review the intended common meaning, regional spelling, capitalization and precise inflection before adding a candidate. Record a source in a comment. Avoid names that always require capitals, standalone affixes and abbreviations. Check each plural separately.

## Check gaps

Run with Python 3.10 or later from the extracted directory.

    python3 compare_words.py --inspect QI ZA BITCOIN
    python3 compare_words.py /private/NWL2023.txt --inspect QI ZA BITCOIN

The first command compares counts by length against the [published profile](https://en.wikipedia.org/wiki/NASPA_Word_List#Word_count). The second requires a privately held NWL2023 reference authorized for this use. It reports the exact intersection, reference-only entries, house-only entries and how many reference-only entries are already queued. Use --inspect for individual candidates. Keep the reference outside public directories and version control. Length and count checks cannot certify authenticity. The comparison does not change the game or export the reference.

## Rebuild from source

Download [SCOWL rel-2026.02.25](https://codeload.github.com/en-wl/wordlist/tar.gz/refs/tags/rel-2026.02.25) and run make in the unpacked source directory per its README. Unzip [WordNet](https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip). Use the directory containing data.noun and its companion files. The builder downloads ENABLE1 and checks its SHA-256. For offline use pass --enable /path/to/enable1.txt.

Append uppercase spellings to house-edits.dat, separated by spaces. Prefix a spelling with a minus sign to exclude it. A hash starts a comment. Then run the following and restart the game server after deploying the updated docs directory.

    python3 build_words.py --db /path/to/scowl.db --wordnet /path/to/wordnet
    python3 compare_words.py > lengths.csv
    python3 make_review.py

The automated filter selects lowercase US, Canadian and region-neutral forms with limited variants and usage flags. Three-letter candidates require manual review. Eligible SCOWL entries through level 70 except 65 are included. Higher levels through 85 need WordNet evidence. See build_words.py for the full query. Ranked tournament mode uses this independent list. NWL2023 is not bundled; only licensed unranked usage is supported.

## Data notices and SHA-256

See [SCOWL license](docs/SCOWL-LICENSE) and [WordNet license](docs/WORDNET-LICENSE).

    SCOWL archive  74e7cc3e9e03e609c1c74bb7e8862fcd988cdd64768dcbee4611581b7e633852
    WordNet ZIP    cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59
    House list     1fde421e63f807b93f5c27de13884792538129c98478b50949de2ca3957db48c

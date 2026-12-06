# TSD Corpus

## Overview

The TSD Corpus is a benchmark evaluation dataset for Turkish–Syrian Arabic dialogue translation with speaker metadata.

It was developed to evaluate large language models (LLMs) under different prompting strategies for gender-aware and dialect-aware translation. The public subset released in this repository is the 1,000-segment evaluation set used in all experiments of our study and is intended to support reproducible research on low-resource Arabic machine translation.

---

## Languages

- Turkish
- Modern Standard Arabic (MSA)
- Syrian Arabic

---

## Dataset

This repository contains the **public subset** of the TSD Corpus: **1,000** human-produced dialogue segments with the following fields:

| Column | Description |
|--------|-------------|
| ID | Sentence identifier |
| Character | Speaker name |
| Gender | Speaker gender |
| Turkish | Source sentence |
| MSA | Human Modern Standard Arabic translation |
| Syrian_Arabic | Human Syrian Arabic dubbing translation |

The remaining 9,000 segments of the corpus are not included in this repository; they are available through controlled access (see [Controlled Access](#controlled-access-to-the-remaining-corpus)).

---

## Statistics

- Total evaluation sentence pairs (public subset): **1,000**
- Languages: Turkish, Modern Standard Arabic, Syrian Arabic
- Parallel dialogue corpus
- Human-produced translations
- Speaker metadata available for every sentence

---

## Repository Contents

```
TSD-Corpus/
│
├── TSD-Corpus.csv
├── statistics.md
├── gender_lexicon_syrian_arabic.csv
├── gender_lexicon_msa.csv
├── MATCHING_RULES.md
├── evaluation/        (consensus gold labels, raw model outputs, scripts, results; see evaluation/README.md)
├── LICENSE
└── README.md
```

---

## Gender-Marker Lexicons and Matching Rules

The following files contain the complete gender-marker lexicons and the exact matching rules used to compute all results reported in the accompanying paper:

| File | Description |
|------|-------------|
| `gender_lexicon_syrian_arabic.csv` | Syrian Arabic gender-marker lexicon (44 forms: 25 feminine, 19 masculine) |
| `gender_lexicon_msa.csv` | MSA gender-marker lexicon (16 forms: 8 feminine, 8 masculine) |
| `MATCHING_RULES.md` | Matching rules for the Syrian Arabic and MSA tracks |

Each lexicon file lists, for every form, its gender, track, category, and an English gloss. Matching is diacritic-sensitive. See `MATCHING_RULES.md` for the full specification.

---

## Usage

The public subset is intended for non-commercial research and educational purposes, including benchmarking and reproducibility studies on Turkish–Arabic machine translation, gender-aware translation, and Arabic dialect processing.

If you use this benchmark in your research, please cite the accompanying paper.

---

## Citation

```
Hasan Alkhder et al.

Gender Ambiguity in Turkish–Syrian Arabic Dubbing:
A Corpus and Addressee-Based Evaluation of Large Language Models

(IEEE Access, under review)
```

BibTeX will be added after publication.

---

## License

The public subset (1,000 segments) is released under the Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0) License, with the written authorization of NIS Dubbing Company, which supplied the source materials. Commercial use is not permitted.

You are free to:

- Share the public subset.
- Adapt and build upon the public subset.
- Use it for non-commercial purposes.

Under the following conditions:

- Appropriate credit must be given to the authors and to NIS Dubbing Company.
- A link to the license must be provided.
- Commercial use is not permitted.

For details, see:

https://creativecommons.org/licenses/by-nc/4.0/

---

## Controlled Access to the Remaining Corpus

The remaining 9,000 segments of the TSD Corpus are available to researchers for non-commercial scientific purposes upon request, through a data use agreement that prohibits redistribution and commercial use.

To request access, please email hasan.alkhder2@ogr.sakarya.edu.tr with your name, affiliation, and a short description of the intended non-commercial research use.

---

## Contact

For questions regarding the benchmark, please contact:

**Hasan Alkhder**

GitHub: https://github.com/HasanAlkheder

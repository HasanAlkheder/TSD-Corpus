# Evaluation of LLM translation under addressee-based gold labels

Companion material for the paper *Gender Ambiguity in Turkish–Syrian Arabic Dubbing: A Corpus and Addressee-Based Evaluation of Large Language Models*.
This folder sits next to the public 1,000-segment subset (`../TSD-Corpus.csv`), the two lexicons (`../gender_lexicon_*.csv`) and the scoring rules (`../MATCHING_RULES.md`).

## What is here
| Folder | Content |
|---|---|
| `gold/` | Consensus addressee labels (`ID,referent`) for the evaluated sentences: `gold_original_234.csv` (all 234 lexicon-flagged references; only `addressee_F`/`addressee_M` rows are scored), `gold_extension_85.csv`, `gold_confirmation_89.csv`, `gold_267.csv` (original + extension, used by the repeat and isolation analyses). |
| `lexicon/` | `gender_lexicon_syrian_additions.csv`: the 26 manually verified forms added to the released Syrian lexicon for the scorer sensitivity analysis (`sens_scorer.py`). The released scorer itself uses only the two lexicons in the repository root. |
| `outputs.zip` | Raw model outputs with UTC timestamps, one JSONL per model and condition, for the main run (`main_syr`, `extension_syr`, stage 1 of the two-stage condition in `inference_stage1_*`, MSA track in `main_msa`), the confirmation sample, the repeat runs and the isolation experiment. `run_manifest.json` records the model identifiers, endpoints and decoding parameters actually used. Unpack it in this folder (`unzip outputs.zip`) so that `outputs/` sits next to `scripts/`; the scripts read from there. |
| `protocols/` | The analysis specification and the protocol files of the confirmation sample and the isolation experiment. None of them carries an independent timestamp (see the paper). |
| `scripts/` | Prompts, runner scripts, the scorer (`tsdlib.py`) and the analysis scripts. |
| `results/` | Tables produced by the scripts (identical to those used in the paper). |

All sentences in `gold/` and `outputs.zip` belong to the public 1,000-segment subset (IDs 1–1000). Nothing from the non-public part of the corpus is included.

## Reproducing the tables (no API access needed)
```
pip install -r requirements.txt
unzip outputs.zip                       # creates outputs/
cd scripts
python3 pooled_table.py                 # four-model pooled main table
python3 ext_analysis.py ../outputs/main_syr ../outputs/extension_syr   # per-model scores -> ext_scores.csv
python3 ext_stats.py                    # frozen family of 140 paired tests, Holm -> ext_mcnemar_holm.csv
python3 cluster_stats.py block10        # also: block20, character
python3 sens_scorer.py; python3 sens_unamb.py; python3 mixture.py; python3 mixed_check.py
python3 repeats_tab.py                  # repeat runs and minimal-prompt control
python3 direction_split.py              # copy rate by direction (speaker male / speaker female) -> direction_split.csv
python3 stage1_baselines.py             # stage-1 accuracy and two baselines without a model -> stage1_baselines.csv
python3 chrf_gold.py                    # chrF++ on the 267 gold sentences -> chrf_gold.csv
python3 analyze_isolate.py              # isolation experiment
python3 analyze_confirm.py --repo ../.. --gold ../gold/gold_confirmation_89.csv --res ../outputs/confirmation/syr \
    --ref-gold ../gold/gold_original_234.csv ../gold/gold_extension_85.csv --ref-res ../outputs/main_syr ../outputs/extension_syr --out confirm_out
```
Scripts write their tables into the current directory; the copies in `results/` are the ones used in the paper.

## Notes on the raw outputs
- The outputs are machine-generated, not human-authored, and are not endorsed by the model providers. They remain subject to the terms of the respective providers (OpenAI, Google, Moonshot AI, DeepSeek, Groq/ALLaM, accessed directly or through OpenRouter, as recorded in `run_manifest.json`). They are provided for research inspection and reproducibility, for non-commercial use consistent with the license of the corpus subset (CC BY-NC 4.0).
- Each row records the model name, the output and a UTC timestamp (`ts`). Most rows also record the model identifier returned by the provider (`model_returned`) and the finish reason (`finish`); the 7,318 rows of the two-stage method (those with an `inferred` field) do not. Provider aliases may point to different snapshots over time; see the paper (run history) for the runs that were replaced or withdrawn.
- Kimi K2 has no row for a few sentences (no usable output was obtained): on the Syrian track 2 sentences under S, 1 under SM and 1 under SMA; on the MSA track 3 under S, 1 under SM and 5 under SMA. All scripts use the outputs that exist, so rates for these cells are computed over fewer than 182 sentences.

## Re-running the models
`run_experiments.py` and `run_twostage.py` call the models through OpenAI-compatible endpoints. API keys are read from environment variables (names in `run_manifest.json`); no key is stored in this repository. Providers withdraw and change model snapshots: Kimi K2 was no longer served when the confirmation sample was run, and Gemini 2.5 Flash was no longer served when the isolation experiment was run (Gemini 2.5 Flash-Lite was used there and is reported under its own name), so re-running will not reproduce the released outputs exactly. The released outputs are the data on which the paper's numbers are computed.

## What is not included
The non-public part of the TSD Corpus, and the files of the human annotation and evaluation procedures other than the consensus labels in `gold/` (individual annotator records, human-evaluation sheets, link-check files and the annotation of the MSA references).

The scripts here reproduce the automated analyses and the model-result tables of the paper. The numbers that come from the human procedures (agreement coefficients, the blind human check, the marker-link checks, the annotation of the MSA references) are reported in the paper but cannot be recomputed from this folder.

`gold_original_234.csv` keeps all consensus referent categories, including those excluded from the addressee evaluation (`speaker`, `third_person`, `unclear`), so that the construction of the 182-sentence original gold set is transparent.

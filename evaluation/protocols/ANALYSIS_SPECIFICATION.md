# Analysis specification (frozen, not pre-registered)

Status: frozen for the later analyses. The contrasts were chosen after the original set was analysed; this file was written on 2 Dec 2026, after the extension outputs (27 Nov 2026, 23:21-23:31 UTC), and carries no independent timestamp.
The contrasts were chosen after the original 182-sentence set had been analysed, so this is a
*frozen* specification, not a pre-registration. The paper says so.

Data: Syrian track, extended addressee-gold set (n = 267: 132 hard, 135 easy).
Models: GPT-4o, Gemini 2.5 Flash, Kimi K2, DeepSeek Flash (primary, pooled with equal weights); ALLaM 2 7B (shown separately; excluded from the pooled primary analysis post hoc).

Contrasts (7): S->SM, SM->SMN, SM->SMCN, SMN->SMCN, SMCN->SMI, SMN->SMI, SMI->SMA.
Outcomes (4): copy rate on hard sentences; right on hard; right on easy; right on all.
Tests: exact two-sided paired McNemar per model/contrast/outcome; family = 7 x 5 x 4 = 140; Holm correction over the whole family.
Pooled (secondary): four-model mean difference, sign-flip permutation test, 20,000 draws.

Scorer: whitespace tokens, punctuation stripped, exact match against the released lexicons (44 Syrian / 16 MSA forms), first match wins.
Definitions: coverage = outputs with a detected marker; match = right / (right + wrong) among detected; wrong = detected marker differs from addressee (on hard sentences wrong = copy of speaker gender).

Choices made AFTER inspecting results (all disclosed in the paper):
1. Exclusion of ALLaM 2 7B from the pooled primary analysis.
2. Wrong-marker rate on easy sentences (over-correction) and its pooled test - exploratory.
3. Coverage-matched comparison for RQ4.
4. Match among detected as the primary agreement measure (shown beside coverage).

Earlier family (240 tests on the original sentences, more contrasts, no SMI) gives the same principal effects (S->SM, SM->SMN on hard copy, significant for the four non-ALLaM models).

## Post hoc robustness analyses added in the final revision (29 Nov 2026)
Run after the main results were known; reported as robustness, not as part of the frozen family.
1. Cluster-robust re-test of all 140 tests (scripts/cluster_stats.py): sign-flip over clusters (100,000 flips, seed 20261129), blocks of 10 or 20 consecutive IDs, or speaker; Holm over 140. 35/41 (blocks of 10), 33/41 (blocks of 20) and 19/41 (speaker; median 27 clusters, underpowered under Holm) remain; none gained.
2. Scorer sensitivity (scripts/sens_scorer.py): released lexicon vs released + 26 verified forms with diacritic/alef normalisation; hard sentences where both conditions have a detected marker.
3. Corpus-level mixture (scripts/mixture.py): share of hard sentences from the random audit (37/85, Wilson interval); break-even shares.
4. Confirmation sample (1 Dec 2026): 180 new random sentences from the 616 not in the original 234 or the audit; three annotators; same gold rule as the extension set (89 gold sentences: 38 hard, 51 easy); frozen specification unchanged, three models (Kimi K2 no longer served), family 7 x 3 x 4 = 84 (scripts/analyze_confirm.py). Criterion: direction of the pooled hard-sentence copy-rate differences; significance reported, not required.
5. Repeat runs and MM control (1 Dec 2026; three models, 267 gold sentences; scripts/repeats_tab.py): SD across the three runs <= 2.7 points (hard), 45/45 model-runs reproduce the sign of the five key contrasts; MM copy rate 14.4-18.9% against SM 37.1-46.2% (Gemini MM outputs are multi-option answers; scored on the first translation, full-text scoring gives 16.7% copy).
6. Isolation experiment (2 Dec 2026; first request 23:42 UTC on 1 Dec, protocol file without independent timestamp; scripts/analyze_isolate.py): S, SO (speaker only), LO (list only), SM on the 267 gold sentences; copy rate on hard sentences; four contrasts (SO vs S, LO vs S, SM vs SO, SM vs LO) per model, exact McNemar, Holm over 12 tests. Readings fixed in advance (see ISOLATION_PROTOCOL.md). Deviation: Gemini 2.5 Flash returned 404; Gemini 2.5 Flash-Lite used and reported under its own name (S and SM run in the same batch). Result: S 17.2, LO 17.7, SO 21.0, SM 36.6 (three-model mean copy, hard).
